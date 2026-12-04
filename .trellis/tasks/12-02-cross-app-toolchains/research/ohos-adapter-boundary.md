# OHOS Python adapter boundary

## Current contract status

The source findings below retain their original frozen-contract line references.
For implementation, use Next amendment 5 at
`67b384e0be946af43796852ceb920f15ee0b5c42`, design blob
`40c81bc0e2da3c9339ecaab8c0069627d92c637a`. Amendment 3 at
`2ceb001003b4185b01544242116bb7fb0d07e1e4`, design blob
`8117175f49c174d190b340e29d4851a4bc8dba34`, is historical only.
Amendment 5 preserves amendment 1's OHOS
rules from `a22773e89f6a04bfcb3006342c10da84fd1217cb`: native Want boolean
`stdinPresent`, exact generation/version/capability-digest scalars, authenticated
busy admission and 900000 ms expiry-only output grants. Revision 1 has no grant
renew/release request. Grant retention does not retain the runtime/package lease
or delay stop confirmation. These rules supersede changed original references.

Historical observation (December 2, 2026): Core S3 then had no implementation
branch, PR, reviewed source candidate, exported adapter API or green run.
This delivery gap is superseded by Core receipt
`0fff0893c8faee2d2a6f72d5c703d5d9acdbe74a`, which accepts implementation
`97cad7ed134f6f9f3f1dae00a1a4a51586b4a524`; see
[Core source delivery](core-source-delivery-receipt.md). Core source/API are now
available with green hosted component evidence. Python's
`core_implementation_sha` remains null; the existing dependency pin and empty
OHOS capability profile remain unchanged. Python source sync/provenance,
runtime/Ability integration, hosted integration and device gates remain open.
The source findings and pending-delivery instructions below remain historical
research, not a claim that Core source is still unavailable.

## Conclusion and evidence scope

Python needs an **app-local runtime adapter to Core's delivered receiver**, not
an OHOS executable or a second receiver implementation. Keep OHOS unavailable
until Core supplies its reviewed green receiver SHA/API and the integrated
receiver passes its gates. Python has no preview action.

- Historical inspected app HEAD: `80dd5c2fafb8717d7e569f4f839acf4a521151d5`.
  Task status is `in_progress`; the adjacent `task.json:19-26` records the frozen
  contract and a null `core_implementation_sha`.
- Historical contract used for this source research: Next commit
  `8be1e97651bd7a3ebd64e1ef2018bd5328b8ee5c`,
  `.trellis/tasks/12-02-cross-app-toolchains/design.md`, blob
  `b7383a70080e4b1b68de7a11bd3cecfbb5801691`. Read with `git show` at that
  revision, not Next's amended working copy. Below, **Contract Lx-Ly** refers
  only to that historical blob. Current implementation follows the amendment 5
  pin recorded above.
- This is source research, not runtime acceptance. No local dynamic validation,
  Git mutation, CI dispatch or private-history access was performed. No new run
  ID, package artifact or signing result is claimed.
- The concurrent, unpublished C options ABI is identified below as **candidate**.
  It is not an already shipped NAPI interface or a green runtime revision.

## 1. Existing app-owned seams

| Owner / exact source | Current behavior and integration boundary |
| --- | --- |
| `ohos/AppScope/app.json5:3-6`; `ohos/build-profile.json5:3-10` | Bundle remains `com.azurekiln.qfli.pyflow`; minimum API is 18; signingConfigs is empty. Do not create an Android-style OHOS extension identity. |
| `ohos/entry/src/main/module.json5:14-34` | Exported `EntryAbility` has the home skill only. No interop skill/receiver is declared. Add only the target/action wiring delivered by Core's catalog. |
| `ohos/entry/src/main/ets/entryability/EntryAbility.ets:25-48` | Owns window/Flutter setup and registers the local native channel. The class has no `onCreate`, `onNewWant` or `onDestroy` override, no pending-Want receiver and no cross-app session cleanup. Preserve Flutter superclass/plugin setup when adding lifecycle forwarding. |
| `ohos/entry/src/main/ets/plugins/QfliPyNative.ets:55-64,132-137,196-231` | Calls NAPI `run(source, stdin, heapKb, projectPath, entryFile, compileOnly, token, artifactOutput, bytecodeFile)`. It normalizes sync/async returns, detects cancellation exports and rejects malformed exit results. No argv/module-root/output-root option exists here. |
| `ohos/entry/src/main/ets/plugins/QfliPyNative.ets:247-294,543-617` | Registry creates an opaque run ID, claims its native token once, signals on cancel, and frees/removes on Promise success/rejection. `cancel` returning true means a signal was requested, not completion. |
| `native/src/qfli_py_napi.cpp:169-241,333-389,459-472` | NAPI owns copied inputs and async work; a worker calls legacy `qfli_py_execute`; completion constructs the result, frees C buffers and deletes work. Only run/createCancel/cancel/freeCancel/version are exported. |
| `native/src/qfli_py_bridge.c:490-560`; `native/src/qfli_py_file.c:28-47`; `native/src/qfli_py_platform.c:396-410` | C owns the serialized VM, atomic cancellation and tracked project descriptors. Cleanup closes tracked files, deinitializes VM, clears HAL and unlocks before returning. Cancellation must never free a live worker's token. |

Both local channel copies currently have SHA-256
`63c33ff8cb784bf68e5f398f73722344786449a22485d1a7d568353de2ad4e8b`:
`native/ohos/QfliPyNative.ets` and
`ohos/entry/src/main/ets/plugins/QfliPyNative.ets`. Keep their byte parity.
This existing mirror rule is separate from Core receiver-source provenance.

**One runtime, not two gates:** `lib/python_runtime_activity.dart:5-43` gates
only the app's Dart isolate. The ArkTS registry permits separate queued IDs;
the C mutex serializes rather than rejects them. Also, native registration
starts an unawaited self-check
(`ohos/entry/src/main/ets/plugins/QfliPyNative.ets:317-435,517-518`). The receiver
must coordinate readiness/busy ownership with local run/compile/analyze/debug
and startup work. A receiver-only busy map plus the native mutex cannot prove
app-wide single-session admission. Do not queue a cross-app run behind unrelated
UI work or reuse self-check tokens/cache as a receiver session.

## 2. Native calls versus the standalone runner

The OHOS route is Want -> shared Core receiver -> Python adapter -> asynchronous
NAPI worker -> common C VM. Do not execute the Android PIE driver on OHOS or
route cross-app requests through the displayed `python ...` label.
`native/CMakeLists.txt:201-210,267-271` builds an in-process SHARED NAPI library.

### Preserve the local path; add the missing adapter seam

- Legacy NAPI rejects NUL in all string arguments and reads a fixed nine-argument
  signature (`native/src/qfli_py_napi.cpp:43-69,250-306,335-337`). It calls the
  C-string API and returns strings with `NAPI_AUTO_LENGTH` (`:153-162,193-202`).
  It cannot transport arbitrary binary stdin/output or program argv.
- The candidate `QfliPyExecutionOptions` / `qfli_py_execute_options` in
  `native/src/qfli_py_bridge.h:95-144` supplies explicit source/stdin byte
  lengths, program argv, module root, borrowed output/bytecode FDs and raw output
  callback. Both unused FDs must be **-1**, not zero. This C API is not exposed
  by the current NAPI worker. Agree an additive NAPI operation with the native
  owner, retaining legacy `run` and its existing consumers; do not invent a Core
  exported method name.
- OHOS revision 1 still restricts stdin to **4 KiB UTF-8 without NUL**. Candidate
  native support for embedded NUL does not enlarge that transport. Use finite
  request input, including explicit empty input/EOF; do not inherit terminal
  stdin. If argv is enabled, preserve argument order and empty/UTF-8 arguments:
  at most 64, 16 KiB aggregate, 4096 bytes each, no NUL or shell string
  (Contract L1099-L1104). `entryFile` is argv[0]; supplied program arguments
  follow it (`native/src/qfli_py_bridge.c:194-225`).
- Bypass `PythonProgramRunner` for receiver execution: it reads project
  `input.txt`, prepares project-local bundled modules, compiles a sibling `.mpy`,
  and line-splits/strips CR/trailing newlines for UI display
  (`lib/python_runner.dart:80-108,313-355,679-714`). Those are standalone
  semantics, not explicit request input, independent artifact storage or exact
  transport output. `PythonPackageService.ensureBundledModules` writes beneath
  the project (`lib/python_packages.dart:121-171`), not a separate module lease.
- The raw callback executes synchronously under the VM lock. Copy/bound bytes
  there; do not call ArkTS/NAPI/UI from that worker callback, re-enter the VM,
  throw or longjmp. With callback mode, Python diagnostics arrive through the
  callback, while pre-VM failures remain in the returned error. Handle both
  (`native/src/qfli_py_bridge.h:95-120`; `native/src/qfli_py_hal.c:113-129`).

### Action mapping after receiver/runtime proof

| Negotiated OHOS action | Python-only mapping |
| --- | --- |
| `run` | `.py` source or compatible `.mpy`, no compile-only flag; finite request stdin and supported program argv. |
| `analyze`, `analysisLevel=syntax` | `.py` only, compile-only, no artifact FD/output; never execute the entry or imports. A payload-free `analyze` probe is not this action. |
| `compile` | `.py` only, compile-only, fresh bounded output FD; return typed `micropython-bytecode` bytes, not `.pyc`, a path-only success or a reused old artifact. |

Actual compile/load/execute branches are
`native/src/qfli_py_bridge.c:323-356`. Syntax-only and compile share upstream
`mp_compile_to_raw_code`; only run calls `mp_call_function_0`. Retain upstream
bytecode compatibility checks and test source-free rerun. No semantic analyzer,
CPython CLI, pip, interactive input, preview, format, validate or query is
inferred from this VM (Contract L247-L267,L281,L314-L322).

The currently authored `toolchain/capabilities.json:1` correctly keeps OHOS
`actions=[]`, `commands={}`, `delivery=none`, `nestedPath=false`,
`presentation=receiver`. Keep it disabled until wiring/tests pass. Any later
revision must generate the same complete canonical dual-platform document into
both resources; it must not copy Android availability into OHOS
(Contract L116-L174,L909-L915).

## 3. File roots and completion-owned cancellation

Keep three independent receiver-owned roots: validated copied **project**, verified
versioned **modules**, and fresh session **output**. None is a Studio private
path or a URI string cast into a filesystem path.

- Set `project_dir` to the copied project only. Current project `open` resolution
  canonicalizes target/parent and confines to that root; tracked descriptors
  close on completion (`native/src/qfli_py_file.c:28-47,73-121`). This is not a
  Python security sandbox: upstream import reading is a separate mechanism.
- Preserve entry/project/project-lib/module import precedence. The candidate
  `leased_module_root` replaces project-local bundled fallback without widening
  project `open` access (`native/src/qfli_py_bridge.c:228-255`). Materialize a
  verified OHOS-owned module layout from shipped assets; do not assume Flutter
  asset names or Android's leased extension directory are OHOS filesystem roots.
- Create/validate the fresh no-follow regular output file under output, then
  lend its FD with the artifact budget. The candidate writer checks regularity,
  limits new bytes and never seeks/truncates/closes the borrowed FD
  (`native/src/qfli_py_file.c:150-179`). Do not change `project_dir` to a common
  parent just to let legacy `artifactOutput` escape the project. Publish only
  successful fresh bytes; retain/dispose partial output under session ownership.
- For `.mpy` input, lend a validated pinned FD rather than reopening a possibly
  replaced pathname. Caller owns its offset and closes only after native return
  (`native/src/qfli_py_bridge.h:101-140`; `native/src/qfli_py_bridge.c:323-336`).
- Admit/reserve the session before any asynchronous copy/prepare. Recheck its
  generation/cancel state after every await and before native submission or
  artifact promotion. A cancelled prepare must not later submit a worker.
- The adapter owns the cancel token until the actual queued/running Promise
  settles, including exceptions and malformed outcomes. Cancel only signals;
  completion alone releases native resources/runtime admission. A prepared but
  never submitted token also needs explicit owner cleanup. Repeated/late cancel
  cannot signal another session or free a live token.
- Bound the whole operation, not just VM time. A timeout or disposal requests the
  same idempotent cancellation path. Blocking native I/O is not proved
  interruptible; a Future timeout is not native termination. Only actual worker
  completion plus transport/session cleanup permits confirmed stop. Output-grant
  retention remains a separate bounded lease until import/release/expiry; do not
  remove bytes while Studio is importing them (Contract L991-L1006,L1106-L1114).

## 4. Core-owned authenticated Want and final delivery

These are integration requirements, **not a proposed local receiver API**:

1. Forward cold `onCreate` and warm `onNewWant` through the same Core
   authentication path **before** replacing pending Wants, copying grants,
   changing busy state, cancelling work or sending callbacks. Authenticate the
   system-populated `ohos.aafwk.param.callerBundleName` as exactly
   `com.azurekiln.qflistudio`. Normalize caller UID/token from number or strict
   unsigned decimal string into signed-int32 range; UID >= 0, access token > 0.
   Legacy `callerBundle`, lifecycle `IPCSkeleton.getCallingUid()` and native
   cancellation pointers are not identity proof. OS callerToken and the
   64-lowercase-hex protocol sessionToken are different tokens
   (Contract L917-L980).
2. Bind the selected `expectedReceiverBundle=com.azurekiln.qfli.pyflow`, actual
   receiver identity/version, session ID/token and generation. Invalid warm
   input leaves legitimate pending/active work and grants intact. Valid second
   work gets a correlated busy result, not replacement. Studio must authenticate
   callbacks against that exact bound receiver, not any catalog member.
3. Receive the ZIP through actual `Want.uri`, MIME type and
   `FLAG_AUTH_READ_URI_PERMISSION`; `zipPath` is a launcher-local detail, never
   a Want key or receiver path. Copy into a random receiver cache, then let Core
   enforce canonical files/digest, safe ZIP inventory/extraction, 64 regular
   files, 256 KiB decoded input and 240-character relative paths. Reject rather
   than truncate. Existing picker `readUri` reads stat-sized buffers without
   those limits (`ohos/entry/src/main/ets/entryability/PickerBridge.ets:49-52`);
   it is not a substitute for the shared bounded payload reader.
4. Keep `qfli-interop/1` and legacy fields/types. Payload-free `action=analyze`
   with no purpose remains the legacy probe. Source work requires negotiated
   `extensionRevision=1`, `purpose=execute`, advertised action and proper input.
   `purpose=capabilities` and `purpose=cancel` never execute source/copy ZIP;
   cancel authenticates and targets the exact bound generation. No new cancel
   action enum or invented wire field (Contract L864-L915,L1028-L1059).
5. Return true output/status to Core for **one final** `done`/`error`, `seq=1`,
   at most 4 KiB UTF-8 text with Unicode-safe truncation and explicit
   `outputTruncated`. Do not send Android JSONL/accepted/progress/preview-ready
   callbacks. Core's terminal result carries status, exitCode, confirmedStop,
   reason and truncation; cancellation signalling alone cannot set confirmedStop.
   Client deadline starts before URI preparation/dispatch, includes the requested
   1000..120000 ms budget plus 3-second callback grace; late final may settle
   cleanup but cannot finish the UI twice. Preserve ordinary program exit codes;
   user cancel 130 and timeout 124 follow the session's actual termination cause,
   not merely stderr text or a coincidentally equal `sys.exit` value
   (Contract L302-L312,L982-L1006,L1061-L1084).
6. Deliver `.mpy` bytes through Core's authenticated output grant/typed descriptors:
   `{schema:1,uri,size,sha256,files}`, at most 64 regular files / 32 MiB decoded,
   Studio-read-only. Studio copies/verifies before import. Retain/revoke using
   Core's delivered release/expiry mechanism, not a guessed release-purpose.
   Legacy `artifacts:["name"]` is informational only (Contract L1087-L1118).

Independent public source cross-check: OpenHarmony Ability Runtime
`7ac9d0eba2f0ae1b933c7f1b6b1075f2e3373582`,
`services/abilitymgr/src/utils/update_caller_info_util.cpp:53-101,315-318`,
removes supplied UID/token/bundle fields and writes actual caller values.
[Want reference](https://raw.githubusercontent.com/openharmony/docs/master/en/application-dev/reference/apis-ability-kit/js-apis-app-ability-want.md)
parameters/flags rows confirm system replacement and temporary read grant
(`uri`/`parameters`/`flags`, lines 42-45 when inspected). That reference also
excludes cross-device UID/token identity guarantees; this is a same-device
boundary, not authorization for remote Wants.

## 5. Follow-up integration and required evidence

1. **Pending Core gate:** obtain the merged immutable receiver SHA, public adapter
   signatures, generated catalog/sync entry point, provenance format, readiness/
   busy/cancel/final/grant ownership and passing hosted run IDs. Pin that exact
   source and sync only its published bytes. Current setup still defaults to
   `476a30acee21dc486ee2849dd8064a7be665e4d5`
   (`.github/actions/app-setup/action.yml:20-43`); this is not evidence of the new
   receiver. No Core exported names are assumed in this report.
2. Wire ability/manifest to the delivered shared receiver and a Python-only
   adapter; coordinate the additive NAPI options path with the native owner and
   one runtime admission mechanism with local UI/debug/startup. Preserve both
   existing channel copies and the offline/no-preview policy
   (`ohos/entry/src/main/ets/entryability/EntryAbility.ets:21,60-63`;
   `.trellis/spec/frontend/python-offline-host.md:5-17`).
3. On GitHub-hosted runners, preserve/extend
   `native/tests/ohos_channel_test.cjs:128-357` (real handler with doubles),
   `test/python_lifecycle_test.dart:161-301` and the candidate
   `native/tests/toolchain_runtime.c:194-508` (real C cases). Cover finite EOF,
   exact UTF-8/argv/newlines, independent streams, no-execution syntax/compile,
   source-free `.mpy`, malformed/incompatible bytecode, distinct import/output
   roots, FD pinning/budgets and cleanup/recovery. Doubles do not prove NAPI/VM.
4. Add hosted shared-receiver/adapter behavior cases: cold/warm forged and missing
   identities, numeric/string bounds, stale/wrong session/cancel, invalid callback,
   busy without replacement, cancel during copy/prepare/queue/run, never-submitted
   token cleanup, sync throw/async reject/malformed result, no double free/final,
   timeout then late completion, ordinary nonzero exit versus stop, foreground
   truncation, bad ZIP inventory/digest/quota/links, grant import failure/release/
   expiry and stale artifacts.
   Verify invalid/probe/cancel requests never touch payload bytes or launch VM.
5. Compile ArkTS/NAPI and package on hosted OHOS jobs; compare synchronized Core
   bytes/provenance, both local channel copies and canonical capability resources.
   Existing anchors are `.github/workflows/app-ohos.yml:215-224,243-286,311-398`:
   SDK-compiler channel doubles, unsigned ARM64 HAP/APP and same-run runtime LOAD
   segment/embedded-HAP checks. Keep same-run/attempt native provenance. These
   checks do not prove actual system caller identity, grants or installed NAPI.
6. Record separate supported-OHOS device evidence for real cold/warm Studio
   calls, identity/grant roundtrip, local-vs-receiver busy, finite I/O, bytecode
   import, real cancellation, process loss/unconfirmed stop and final-only
   response. Official signing remains in `qflistudio-release`; hosted Python
   HAP/APP output is unsigned. No installed-device result exists from this work.
7. **Pending Next gate:** the immutable green reusable gate API/workflow and its
   two-APK Next-UID execution, current signer-set, API 29+ / actual 16 KiB cases
   are still external acceptance dependencies. OHOS source research, a local app
   channel, host tests or an unsigned HAP cannot close that gate
   (Contract L100-L114,L1274-L1291; adjacent `design.md:102-106`).

### Mutable-source receipt

At inspection, the following concurrent worker inputs were uncommitted. These
Git blob IDs identify source bytes, not a published/tested revision:

| Input | Git blob |
| --- | --- |
| `native/src/qfli_py_bridge.h` | `3870db32daf4cbe6cb42e6421a7920533133694e` |
| `native/src/qfli_py_bridge.c` | `71d8913e126b3dbc80686ac85f8a867d3422c545` |
| `native/src/qfli_py_file.c` | `3130579d3fa6bd9e0b98775040e6f2a103fa441f` |
| `native/src/qfli_py_hal.c` | `6ef7dd8e18c6d07315881aa812c3d6ef31b1f8f9` |
| `toolchain/capabilities.json` | `954ad3ded484014bf3570074d71a30a6f1220552` |

Only this report is owned by this research worker. Runtime, driver, packaging,
workflow and shared receiver files remain with their assigned owners; root alone
reviews/commits/pushes and dispatches hosted validation.
