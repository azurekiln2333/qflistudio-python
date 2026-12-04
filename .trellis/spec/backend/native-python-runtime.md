# Native Python Runtime

## 1. Scope / Trigger

Apply this contract to changes in `native/`, both `QfliPyNative.ets` copies,
and `lib/python_runner.dart`. The engine is upstream MicroPython 1.24.1
(`ecfdd5d`); port code adapts I/O and lifetime. Parsing and execution remain
in the upstream C compiler and VM.

## 2. Signatures

```c
QfliPyRunResult qfli_py_run(const char *source, const char *stdin_text,
    int heap_kb, const char *project_dir, const char *entry_file,
    int compile_only);
void qfli_py_result_free(QfliPyRunResult *result);
QfliPyRunResult qfli_py_execute_options(const QfliPyExecutionOptions *options);
```

`qfli_py_execute_options` is the additive byte-oriented C entry point declared in
`native/src/qfli_py_bridge.h`. Keep the legacy function signatures, debugger ABI
and `QfliPyRunResult` layout unchanged. Android links the struct-return entry;
the desktop-only `qfli_py_ffi.c` supplies the `_into` wrappers.

NAPI exports asynchronous `run(source, stdin, heapKb, projectPath, entryFile,
compileOnly, token, artifactOutput, bytecodeFile)` plus `version()`,
`createCancel()`, `cancel(token)` and `freeCancel(token)`. MethodChannel
`qfli_py/native` handles `available`, `prepareRun`, `cancel`, `run`,
`checkSyntax` and `compile`. Syntax checking and compilation use compile-only
execution; only compilation supplies an artifact output path.

The legacy C ABI remains available. Controlled callers use
`qfli_py_execute[_into](..., compile_only, token, artifact_output, bytecode_file)`.
Create/request/free cancellation tokens through `qfli_py_cancel_*`. The caller
retains its token until queued or executing work has completed. Native VM state
is touched only by the worker under the runtime lock; stop only sets an atomic
flag. A pending or executing stop returns 130 with KeyboardInterrupt. Exception
printing clears the active token before writing diagnostics. Long sleeps check
the signal every 20 ms; arbitrary blocking native I/O is not interruptible.

Desktop `PythonFfiBackend.start` returns its execution handle before dispatching
the isolate worker. Queue dispatch in a Dart microtask so cancellation in the
caller's same synchronous turn sets the token before any source side effect.
Keep the token alive until the worker future settles, including launch errors.
Cancellation after completed execution is a no-op; never relabel a successful
completed result as exit 130. The real lifecycle test must retain both exit 130
and the absence of the sentinel file for immediate pre-start cancellation.

Android probe includes `runControl: true` and `bytecode: true`. `prepareRun`
registers a token and returns an opaque string ID before `run` is submitted.
`run` accepts `runId`; `cancel(runId)` signals it directly on the platform
thread. Registry lookup, signaling, removal and token freeing share one lock.
Completion removes the ID, making late cancellation harmless.

OHOS detects cancellation exports before advertising `runControl`/`bytecode`.
Its ArkTS registry maps opaque string run IDs to native cancellation tokens.
A claimed token stays alive until its asynchronous native Promise settles;
success, rejection and malformed native outcomes release it exactly once.
Duplicate submission cannot claim an active ID; late cancellation is a no-op.
NAPI queues VM execution on async work, keeping ArkTS available for stop calls.
The C runtime mutex serializes concurrent workers. `runNative` normalizes
legacy synchronous outcomes and converts synchronous native throws to Promise
rejection; a channel handler must always complete its result.

All NAPI string arguments reject NUL. Supplied optional arguments must match
their declared types. Heap sizes are finite integral values in `[0, INT32_MAX]`;
native token values are nonnegative safe integers owned by the trusted registry.
Numeric shape validation is not a security boundary for arbitrary addresses.

Platform adapters are HarmonyOS ArkTS/NAPI and Android Kotlin/JNI. Android
calls the same C API on one executor with a 1 MiB stack and returns results
on the main thread. JNI exchanges standard UTF-8 byte arrays and rejects
embedded NUL in arguments; never pass ordinary UTF-8 to JNI modified-UTF-8 APIs.

Inspect the actual HAP library entries after packaging. A selected Flutter ABI
needs matching `libapp`, `libflutter` and the current `libqfli_py`; a leftover
library in ignored `ohos/entry/libs/<abi>` can be packaged even when that ABI
was not rebuilt. Preserve stale generated libraries outside the packaging tree
before a single-ABI release build. Do not advertise an ABI with only an old
backend SO and no matching Flutter runtime. Rebuild that ABI before testing it.

## 3. Contracts

The following text request/response contract applies to legacy app adapters.

| Field | Type | Meaning |
| --- | --- | --- |
| `source` | string | Entry source; C strings are UTF-8 and NUL terminated |
| `stdin` | string | Complete input buffer; Dart reads project `input.txt` |
| `heapKb` | integer | Default 8192; allocation is reused after the first run |
| `projectPath` | string | Absolute root; relative `open` paths resolve here |
| `entryFile` | string | Absolute entry; traceback, `__file__`, `sys.argv[0]` |

Response: `{exitCode: number, output: string, error: string|null,
truncated: boolean}`. Probe: `{available: boolean, version: string,
detail: string}`. The C caller frees result buffers with `qfli_py_result_free`.
Legacy HAL stdout/stderr arrays have capacities of 256 KiB and 64 KiB
respectively. The legacy C result is NUL-terminated text, not an arbitrary
binary output channel.

### Byte-oriented execution options

The options entry consumes `source_size` and `stdin_size` byte lengths; it never
uses `strlen` for those buffers. Empty source uses a non-NULL pointer and size
zero. NULL source is valid only with size zero and one bytecode input. Reject
source plus bytecode, or bytecode path plus FD. NULL stdin requires size zero.
`argv_count`/`argv` contain program arguments appended after `entry_file` as
`sys.argv[0]`; callers validate UTF-8 and argument budgets before invoking C.

Initialize `artifact_fd` and `bytecode_fd` to **-1**. Both are borrowed until the
synchronous call returns. An artifact FD requires compile-only mode. The runtime
writes at its current offset, enforces `artifact_byte_limit` before each write,
and never seeks, truncates, closes or tracks it as a Python file. Zero budget
permits no bytes. The caller creates a fresh regular output and removes partial
output after failure. This separate output destination never broadens Python's
project file-access root.

For a prevalidated bytecode FD, call `mp_reader_new_file_from_fd(..., false)` and
`mp_raw_code_load` inside the existing NLR scope. Reader cleanup releases reader
state on success and exception without closing or reopening the caller's FD.
Reading advances its offset and can read ahead; no exact final offset is promised.
Keep the legacy pathname-loading behavior confined to legacy/path callers.

`output_callback(sink, bytes, length, opaque)` receives raw bytes synchronously
under the VM lock, including NUL and invalid UTF-8. Sink 1 is stdout and sink 2
is stderr. Callback mode bypasses legacy capture. Once the VM starts, returned
output is empty and error is NULL even for a Python exception; use the exit code
and callback diagnostics. Pre-VM validation/cancellation errors still return an
error string. Without a callback the legacy capture remains available. Callbacks
must not re-enter the VM, throw C++ exceptions or longjmp. A callback may request
token cancellation. Clear borrowed HAL pointers before unlocking the runtime.

A nonempty `leased_module_root` replaces the legacy project-local bundled root,
following the entry directory, project and project `lib`. The owner adapter
validates this directory within its pinned inventoried lease. VM reset removes
the leased path between invocations. This interface grants neither sandboxing
nor package installation. The caller retains the cancel token until return.

The action driver selects the canonical no-follow `assetsRoot/stdlib` from its
request; inherited `QFLI_PYFLOW_ASSETS_ROOT` neither overrides nor gates it.
Only the ordinary CLI selects its lease root through that required variable.
Keep these selection paths separate while sharing layout validation. Android
requests require a JSON boolean `stdinPresent`; false requires zero pipe bytes.
Python run uses request-only input, so neither false nor explicitly empty true
falls back to project `input.txt`. Analyze/compile accept empty pipes with either
boolean and reject nonempty bytes before creating artifacts or starting the VM.

### Android request parsing

`parse_json` preserves each valid JSON number as `Json::Kind::number` with its
exact `number_lexeme`. It does not convert to double or impose integer-field
ranges during parsing. `validate_envelope` checks the closed top-level key set
and required protocol/session/lease before the driver emits accepted.
`validate_request` then checks required semantic fields and action options.
Missing semantic fields must not prevent correlation of an otherwise trusted
envelope. Reject duplicate decoded object keys at every depth before correlation.

Lease packageName follows amendment 5 after JSON decoding: fullmatch
`[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z][A-Za-z0-9_]*)+` at 3..223 ASCII bytes.
No case folding, trimming, keyword blacklist or per-segment limit. Malformed,
missing or wrong-type values reject before accepted. A valid different package
passes syntax validation and is echoed exactly. Next owns catalog and installed
identity checks; the host/Core compares the echoed lease with its expected lease.
Do not restore a fixed Python-package equality check inside the driver.

Integer-only semantic fields require integer lexical grammar and exact signed
int64 conversion, then their field range. JSON `-0`, `1000.0`, `1e3` and integers
outside int64 remain syntactically valid; timeout validation rejects them after
accepted. Lease `longVersionCode` remains a string matching `[1-9][0-9]{0,18}`
with value at most `9223372036854775807`. Zero and leading zeroes are invalid.
The lease ABI must equal the actual compiled driver ABI; the other supported
ABI still fails before accepted. Valid JSON escaped NUL in entry or argv must
reach semantic validation and fail after accepted. Correlation/lease strings
with NUL fail before accepted. Keep the capability-document NUL ban separate.
Entry paths have a 240 UTF-8 byte limit and reject absolute/drive prefixes,
colon, backslash, U+0000..U+001F, U+007F, empty/dot/dotdot segments and links.
The compiler interns the full canonical entry path as its source name. Set
`MICROPY_QSTR_BYTES_IN_LEN=2` in both the maintained and tracked embedding port
headers: the project root plus a valid 240-byte entry exceeds the upstream
one-byte length limit. Preserve absolute argv0, __file__ and traceback names.
The generated QDEF tables store numeric lengths, and persistent-code qstr
lengths use variable-length integers; widening the in-memory length type does
not change the .mpy version or C bridge ABI. Rebuild the common app runtime;
drivers continue importing its exact final APK bytes.

Next owns the complete private project snapshot, including unsaved source and
relative dependencies, and its 32 MiB/4096-file/64-component ceilings. The driver
consumes the existing projectRoot and entry fields. Do not add snapshot-limit
wire fields or count separately inventoried SDK assets in those host limits.
Next retains snapshot/assets leases until owned process and stream cleanup.
Cooperating snapshot immutability does not isolate malicious same-UID writes.

`input()`, `sys.stdin` and `sys.stdin.buffer` share the finite HAL cursor.
`input()` returns `CHAR_CTRL_D` on exhausted input so upstream raises EOFError;
stream reads return zero bytes at EOF. `src/qfli_py_stdio.c` replaces the
upstream MCU stdio implementation in all three builders. Explicit stdout and
stderr writes use `qfli_py_hal_write` without altering exception capture's sink.
Both streams are unbuffered; flush and close are no-ops as in the upstream port.

Each invocation holds the C mutex, resets HAL input/output, calls
`gc_init/mp_init`, establishes stack control, starts file tracking, executes,
captures the result, closes tracked files, and calls `mp_deinit`.
Globals and imported modules cannot persist between runs.

`sys.path` starts with the entry directory followed by the project root.
Use upstream POSIX reading for `.py` imports and never change process cwd.
`checkSyntax` compiles the selected source without executing it or resolving
its imports. `mp_compile` uses `is_repl=false` for scripts.

`compile` accepts `artifactOutput`, invokes upstream `mp_compile_to_raw_code`
and `mp_raw_code_save`, and writes bytecode-only .mpy data through the existing
project file resolver/tracker. Compile errors do not touch a previous artifact;
I/O failures are reported and may leave partial output. `run` can accept
`bytecodeFile` and uses upstream `mp_raw_code_load_file`. Imported .mpy modules
use the same upstream importer; source files are unnecessary after compilation.
File format/version and integer-width compatibility are enforced by upstream.
Keep both port configs and generated qstr headers synchronized; do not edit
upstream serializer or invent a different bytecode format.

The PIE adapter emits a reusable `micropython-bytecode` descriptor only after
checking the complete four-byte header: `M`, format version 6, feature/native
architecture byte 0, and small-int width 63. Both supported Android ABIs use
64-bit pointer-width integers and upstream object representation A. Read all
four bytes with short-read/EINTR handling before declaring `abi:none`; the
suffix or magic/version alone does not establish this contract. Hash and size
the completed borrowed output object, then prove source-free rerun on a hosted
runner. Revisit this check when the pinned runtime or object layout changes.

The tools page discovers .py/.mpy and exposes compile/stop commands. Compilation
saves a sibling .mpy and refreshes the file list. Source-only commands are
disabled for bytecode. Retain the run callback while working, cancel on page
disposal, and also cancel a run handle arriving after disposal. Outputs are
buffered until native completion; preserve stdout/stderr and actual exit codes.

`open(file, mode='r')` / `io.open` support `r/w/a/x`, optional `+`, `b/t`,
upstream stream methods, iteration, and context managers. Project paths use
`realpath`; new files require an existing parent inside the project.
Descriptors stay tracked until run cleanup even when the Python object is
collected. The upstream module reader is outside this path check; this is
not an isolation mechanism for untrusted Python code.

### Native debugger overlays and ordinary-run cost

Maintain debugger changes through `native/tools/debug_overlay.py` and the
matching tracked `micropython_embed/py` sources; leave the pinned vendor tree
unchanged. `build_embed.py` consumes this overlay. A source-only handoff must
keep its generated blocks synchronized without representing that as executed
regeneration or a successful build.

Keep both raw-code common layouts identical. With SETTRACE enabled,
`line_of_definition` follows the four flag/header bytes, before pointer fields;
the first two proto-function indicator bytes stay at offset zero. Preserve the
prelude, GC-owned locals-metadata pointer, persistent fields and explicit
upstream bytecode serializer. This internal C layout requires a consistent
rebuild of all translation units; it does not change the exported debugger ABI.

Ordinary entry re-enters the profiler when the global callback is set **or**
the code state still holds a frame, and it tests that pair before the recursion
flag:

```c
if ((MP_STATE_THREAD(prof_trace_callback) || code_state->frame) && !mp_prof_is_executing) {
    mp_prof_frame_enter(code_state);
}
```

A resumed generator still holds its previous frame. Testing only the global
callback skips the upstream re-entry that replaces that frame and resets its
per-frame callback. The stale callback then stays live, and the live tick keeps
delivering events after `sys.settrace(None)`. A fresh ordinary call has no frame
and no global callback, so it still skips frame allocation; keep both operands to
retain that win.

Frame update and live tick check `code_state->frame` first, retaining recursion
and per-frame callback conditions, for example:

```c
if (code_state->frame && !mp_prof_is_executing && code_state->frame->callback) {
    mp_prof_instr_tick(code_state, is_exception);
}
```

Keep the frame-chain setup/restoration. A global callback is distinct from an
existing frame callback; do not cache it across user `sys.settrace` calls or
replace the live tick condition with native-session presence. The live tick uses
the frame callback, as upstream does, so the frame that is currently executing
keeps ticking until it returns; only resume-time frame re-entry resets the
callback. Compiler locals payload is created only during a debug session, but
trace fields and branches
still affect ordinary runs. Do not claim zero overhead from absent per-call
frame allocation.

Regressions for this contract: an ordinary run must raise no generator line or
return event after `sys.settrace(None)` followed by a resume, and a debug session
with a breakpoint inside a suspended generator must not pause on that resume while
still reporting `traceDisabled`.

The October 24 A+B source changes are unbuilt and untested at their source-only
handoff. The frozen Windows DLL with SHA256 `52e7400f…` and its prior 28-case
reports describe the earlier captured source. Predicted 64-bit raw-code sizes
of 104 → 96 C bytes / 128 → 96 GC bytes are source calculations, not measured
results. D1 remains open pending layout/overlay checks, real debugger/ordinary
regressions and balanced representative cost measurements in a granted host
window. Task evidence must identify the actual source and artifact tested.

## 4. Validation & Error Matrix

| Condition | Result |
| --- | --- |
| Successful script / syntax check | Exit 0; error may contain explicit stderr |
| Compilation / uncaught runtime exception | Exit 1, traceback in error |
| `sys.exit(n)` | Exit n, no traceback |
| `sys.exit('reason')` | Exit 1, reason in error |
| `sys.exit()` integer conversion overflows | Exit 1, OverflowError; next run works |
| `input()` at EOF | Exit 1, EOFError |
| Standard stdin at EOF | Empty string / empty bytes |
| `sys.stderr.write()` | Captured in error, independent of exit status |
| Missing file / unavailable project root | `OSError: ENOENT` |
| Resolved `open` target / parent outside project | `OSError: EACCES` |
| Existing target with mode `x` | `OSError: EEXIST` |
| Read/write after close | `OSError: EBADF` |
| Invalid mode | `ValueError` |
| Directory passed to `open` | `OSError: EISDIR` |
| Native module missing | Probe unavailable / `QFLI_PY_MODULE_MISSING` |
| Invalid options or ambiguous source/bytecode inputs | Exit 1 before VM launch; returned diagnostic |
| Callback-mode runtime exception | Nonzero exit; exception bytes through stderr callback |
| Borrowed artifact exceeds byte limit | Exit 1; caller retains FD and discards partial output |
| Borrowed bytecode pathname replaced after open | Load the original FD object; never reopen pathname |
| Options pre-start cancellation | Exit 130; returned diagnostic, no source side effect |
| Invalid JSON/Unicode, duplicate decoded keys, unknown envelope/lease keys | Empty stdout, fixed stderr diagnostic at most 4096 bytes including LF, exit 2 |
| Missing/wrong-type protocol/session/lease or invalid lease value | Same fixed preaccept rejection, no action side effect |
| Trusted envelope with missing/wrong-type semantic field | Accepted with exact lease, then correlated bad_request |
| Valid fractional/exponent/overflow timeout token | Accepted then bad_request, no numeric coercion |
| Otherwise supported ABI differs from compiled driver | Fixed preaccept rejection, exit 2 |
| Escaped NUL in entry/argv | Accepted then bad_request, no VM or artifact side effect |

## 5. Good / Base / Bad Cases

- Good: an entry in `src/` imports a sibling and a package and writes
  `notes.txt` in the project root.
- Base: `print(42)` returns `42\n`; a bare `42` returns no output.
- Bad: `open('../outside.txt', 'w')` fails; syntax checking
  `open('new.txt', 'w')` must not create the file.
- Good: options compile into a fresh caller-owned FD outside the project;
  Python `open` remains confined to its existing project boundary.
- Bad: using zero-initialized unused FDs or decoding callback bytes with strlen
  confuses stdin ownership and loses binary output after NUL.
- Good: timeout token `1000` passes semantic validation; `1000.0` and `1e3`
  parse successfully but receive accepted then bad_request.
- Bad: malformed `01` fails before accepted; lease string `"0"` also fails
  before accepted. Lease string `"9223372036854775807"` is in range.
- Unsupported: CPython extension modules, pip, `os`, networking,
  `encoding/errors/newline` arguments and interactive stdin.

## 6. Tests Required

- `sh native/tests/run_host.sh`: compile the real C bridge and MicroPython;
  assert imports refresh, file modes/stream methods work, path errors propagate,
  compile-only has no side effects, and `/proc/self/fd` counts stay stable
  after both successful and exceptional runs.
- Include finite stdio EOF, shared input/text/binary cursor, stderr routing,
  integer-exit overflow and subsequent successful execution.
- Queued debugger cancellation tests must establish ordinary-VM lock ownership
  with an in-VM ready/release handshake. A fixed sleep and the debugger's
  `running` admission event do not prove the holder is still executing. Request
  stop while the holder remains live, release it before joining the queued
  worker, and assert ordinary exit 0, debug exit 130, one stopped terminal and
  no entry side effect. Failure cleanup must release and join both workers.
- `native/tests/toolchain_runtime.c` runs after smoke with the same real runtime
  source list on hosted Linux. Assert raw NUL/invalid-UTF-8/CRLF I/O, explicit
  source length, callback output beyond legacy capacity, program argv, import
  priority/reset, nonexecuting compile and independent output roots. Verify
  zero/bounded artifact writes, original-bytecode-FD execution after pathname
  replacement, caller FD retention on malformed bytecode, cancellation and
  repeated legacy descriptor cleanup. Never run this suite locally.
- Android: build APK, inspect all ABI libraries and 16 KiB ELF/ZIP alignment,
  install on emulator, verify all debug JNI self-checks and an editor project
  that imports a helper, consumes `input.txt` and writes a project file.
- `native/toolchain/tests/protocol_test.py` checks the real PIE/runtime pair on
  hosted Linux. The owned-group stop case retains driver/worker pidfds, proves
  inherited session/group identity, pipe EOF and worker reaping, then restores
  subreaper state. This is component evidence; it does not satisfy the separate
  Next-UID foreign-directory, signer-set, API 29 or actual 16 KiB device gates.
- For Unicode argv transport, print the individual string and assert its exact
  UTF-8 value. MicroPython list/string repr escapes non-ASCII code points; list
  repr checks cover structure and argument positions, not raw text rendering.
- Primitive tests compare exact number lexemes, including huge integers and
  exponent spellings. Protocol tests independently assert empty stdout/fixed
  stderr/exit 2 for structural failures and accepted plus one correlated error
  for semantic failures, with no sentinel or artifact. Cover missing/type
  matrices, nested escaped duplicate keys, lease range endpoints and UTF-8 entry
  byte limits. Preserve the existing real VM, CLI, bytecode and cleanup corpus.
- Explicitly test the other supported ABI, not only an unsupported ABI. Cover
  escaped NUL in entry and argv with accepted/error correlation, plus NUL in a
  correlation field with the fixed preaccept diagnostic.
- Traverse absolute and relative directory components with
  `O_PATH|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC`. Android private paths have ancestors
  that permit search without directory reads. Keep regular-file I/O flags and
  final ownership/mode checks separate from directory traversal. The hosted
  regression must run as nonroot, prove `O_RDONLY` fails with `EACCES` on `0111`
  ancestors, then exercise real run, compile and CLI plus link rejection.
  Restore fixture permissions before cleanup. A root-only pass is not evidence.
- Keep JNI result/native classes and constructor with `@Keep`; verify an
  installed release APK after shrinking. Supply the self-check class for all
  three Android variants; only debug executes it.
- `flutter test`: assert source and project/entry paths cross the channel;
  this does not prove C execution.
- `flutter analyze`, `native/build.ps1`, and signed HAP packaging must pass.
- Compare SHA256 of both ArkTS copies. Install the final signed HAP and inspect
  `QfliPyNative` hilog for the current complete case count.
- Keep `-static-libstdc++` and `check_so_deps.py` checks. Allowed current
  dynamic dependencies are `libace_napi.z.so`, `libhilog_ndk.z.so`, and `libc.so`.
- Keep semantic generated port/qstr changes; remove incidental line-ending
  and build-date changes before staging.
- `node native/tests/ohos_channel_test.cjs`: execute the real ArkTS handler
  with native/platform doubles to verify capabilities, sync/async failure
  cleanup, cancellation ownership and artifact argument routing. Compiler
  discovery accepts `QFLI_ARKTS_TYPESCRIPT`; no dependency download occurs.
  This is channel behavior evidence, separate from actual NAPI/device execution.
- The Flutter OHOS bridge test checks byte parity of both source copies;
  do not replace behavior coverage with source-string presence assertions.
- `test/python_lifecycle_test.dart`: real loop/sleep interruption, pre-start
  and queued stop, token isolation, recovery, early runner result, upstream
  artifacts without entry/imported source and rejected bytecode/path escapes.
- Android's ordinary debug entry must pass the expanded 46-case JNI self-check;
  additionally operate the normal tools page to stop a loop and compile/run an
  artifact after removing its source from the selectable file set.

## 7. Wrong vs Correct

Wrong: reject all fractions in the JSON decoder or round `1e3` into timeout
1000. Correct: preserve the token, establish envelope correlation, then reject
noninteger lexical forms at semantic validation. Capability canonicalization
has its own no-floats rule and must not define the request JSON grammar.

```c
// Wrong: script expressions are echoed as REPL results.
module_fun = mp_compile(&parse_tree, source_name, true);
// Correct: script compilation; only explicit output is captured.
module_fun = mp_compile(&parse_tree, source_name, false);
if (!compile_only) mp_call_function_0(module_fun);
```

Closing only files explicitly closed in Python leaks descriptors between
VM invocations. Always call `qfli_py_file_end()` before `mp_deinit()` on
normal and exceptional completion.

Wrong: pass an already-open `.mpy` back through `realpath` or `/proc/self/fd`
and claim pinned identity. Correct: use the borrowed FD reader directly, with
`close_fd=false`, then let the caller close it after synchronous completion.

Wrong: use upstream MCU stdio unchanged with finite stdin; it returns requested
read size even after `mp_hal_stdin_rx_chr()` returns -1. Correct: return the
actual count and zero at EOF. Wrong: convert a `SystemExit` integer after the
exception guard unwinds without a new guard. Correct: catch conversion errors
and finish the same cleanup path.


## 8. Windows OHOS build shell and delivery evidence

The maintained `native/build.ps1` is UTF-8 without a BOM. Run it with
PowerShell7 (`pwsh.exe -NoProfile -File native/build.ps1 ...`) on this Windows
host. Windows PowerShell5 can decode this script with a legacy code page and
fail during parsing before any compiler starts. Such an exit is a script-entry
failure, not native compilation evidence. Keep the source encoding and existing
signing identity intact when selecting a working installed shell.

Before a new real build, parse the script with PowerShell7's
`System.Management.Automation.Language.Parser.ParseFile`; require an empty
error list. This source check starts no SDK/compiler and does not prove a build.
For bounded builds, retain the existing owned-process helper's exact original
root/creation/Job evidence. A terminal nonzero entry plus Job0 and closed handles
releases resources but cannot become a successful build.

Build current ARM64 native source and verify its provenance before staging the
SO for a physical-device HAP. Invoke the normal app target with
`flutter build hap --release --no-pub --target-platform ohos-arm64`. Check the
new output identity and actual packaged native library before delivery. A stale
same-name HAP is not a successful new build. Verify the signature independently
when claiming a signed artifact.

Use HDC for OHOS transfer to the user-designated target. Keep transfer evidence
separate from installation, launch and runtime acceptance. ADB is the Android
transport and must not be substituted for an OHOS delivery request.

Good: PowerShell7 parses the script, current native provenance verifies, a fresh
HAP contains the verified native library, and exact-target HDC reports transfer
success. Bad: retry the same Windows PowerShell5 parser failure as if the
compiler ran, or deliver the previous HAP because its filename matches.

Observed failure reference: Python native claim937, original exec691bcf, report
`build/python-ohos-delivery-20261026/native/process.json`; exit1 before compiler,
root terminal/Job0/closed. Its release949/951 does not authorize a retry.
