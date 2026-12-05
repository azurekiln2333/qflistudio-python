# DRAFT — NAPI Native Resource Lifetime Review Matrix

## Status and review boundary

This is implementation preparation for the existing cross-app-toolchains task.
It is **not** adoption, an implementation, new green evidence, an API freeze, or
permission to change an API. Only this Markdown file is authored here. No public
NAPI entry name, argument shape, capability, schema, or runtime change is selected.
The hosted Core default stays `476a30acee21dc486ee2849dd8064a7be665e4d5`.

All Python source references below are repository-root-relative and refer to
`ed1136d7889300c8f3c4a948b43f9fb2a6c88da0`. The copied receiver contracts come
from Core `97cad7ed134f6f9f3f1dae00a1a4a51586b4a524`, not the default dependency;
`interop/shared/core/SOURCE.md:9-20` records their provenance. No sibling working
tree or live-ref observation supplies a contract in this review.

This document adds the missing resource ledger, failure transitions, and test
assertions to [NAPI adoption preparation](napi-adoption-preparation.md). It does
not repeat that document's broader integration plan. **Existing** means declared
or implemented at the source revision above. **Draft** means an internal
ownership proposal or a test obligation awaiting the named owner's review.

## 1. Evidence key and present implementation limits

| Key | Exact source at the Python revision above | Existing fact |
| --- | --- | --- |
| N-input | `native/src/qfli_py_napi.cpp:42-69,170-203,250-306` | Current `run` copies six string values into `RunWork`, rejects NUL, and invokes legacy `qfli_py_execute`. It has no program-argv table, byte-buffer options bridge, raw callback accumulator, or borrowed-FD arguments. |
| N-queue | `native/src/qfli_py_napi.cpp:317-392` | A `unique_ptr` owns work before successful queue submission. Allocation/argument/Promise failures return without a worker. Async-work creation failure rejects; queue failure deletes the async-work handle and rejects. Only queue success calls `release()`. |
| N-complete | `native/src/qfli_py_napi.cpp:150-159,205-240` | Completion makes JS values, resolves on `napi_ok` or rejects on non-OK completion status, then frees the C result, deletes async work, and deletes `RunWork`. Several NAPI statuses in conversion/settlement are unchecked. |
| N-token | `native/src/qfli_py_napi.cpp:100-118,396-441` | Token numbers are trusted registry-owned addresses, not validated capabilities. Create/request/free are separate exports. `RunWork` borrows its token and does not free it. |
| C-borrow | `native/src/qfli_py_bridge.h:50-56,95-144` | The caller retains the token through queued/executing worker completion. Options pointers and both FDs are borrowed through the synchronous call. Callback bytes are borrowed only for that callback. FDs must default to `-1`. |
| C-validate | `native/src/qfli_py_bridge.c:580-604` | Options shape/argv-element rejection returns exit 1 before VM/callback setup. Exactly one source form is selected. No stdin/source FD field exists: those inputs are byte buffers. |
| C-enter | `native/src/qfli_py_bridge.c:91-114,471-540` | The runtime mutex is acquired before the pre-start cancel check. A queued cancelled call waits for the mutex, then returns 130 without starting the VM. Heap-allocation failure returns a setup diagnostic before HAL callback installation. The GC heap is retained across invocations. |
| C-unwind | `native/src/qfli_py_bridge.c:363-425,542-561` | Cancellation clears the active token before printing `KeyboardInterrupt`; Python exceptions also unwind here. Common cleanup ends debug state, closes tracked project files, deinitializes the VM, clears HAL borrows, and unlocks before return. |
| C-result | `native/src/qfli_py_bridge.c:435-461,606-614` | Result strings are malloc copies. `qfli_py_result_free` frees and nulls both pointers. Allocation failure in `duplicate_string` returns NULL; `make_result` does not convert that into a distinct OOM result. NULL error also legitimately means no diagnostic, so a lost error copy is not identifiable from NULL alone. |
| HAL | `native/src/qfli_py_hal.c:29-47,59-87,113-164` | HAL retains stdin/callback/opaque pointers during execution and clears them at finish. Legacy capacities are 256 × 1024 stdout bytes and 64 × 1024 stderr bytes (`:29-30`), with one byte reserved for NUL (`:146-151`). Callback mode returns before that capacity/truncation logic (`:123-129`). |
| Cancel | `native/src/qfli_py_platform.c:20-29,38-51,396-410` | Token creation is `calloc`; free is plain `free`, with no reference count or worker join. Request/load use atomic operations. The runtime mutex serializes, rather than rejects, concurrent work. |
| FD | `native/src/qfli_py_bridge.c:323-350`; `native/src/qfli_py_file.c:148-179`; `native/micropython_embed/py/reader.c:105-139`; `native/micropython_embed/py/persistentcode.c:402-452` | The bytecode reader uses `close_fd=false`. Its reader state closes on successful load or exception without closing the borrowed FD. Artifact writes check regularity, current-offset byte budget and cancellation, and do not close/seek/truncate the FD. |
| Ark-owner | `native/ohos/QfliPyNative.ets:247-294,577-619` | The registry creates/claims a token, signals it on cancel, and removes/frees it after the submitted native Promise succeeds or rejects. Unknown handles acquire no token; duplicate submissions leave the original submitted owner intact. A prepared-but-never-submitted session has no native Promise completion branch in that handler. |
| Core-life | `interop/shared/core/ohos/receiver/v1/types.ets:122-172,234-239` | `startRuntime` returns a handle synchronously before native asynchronous start. `completion` and `stopAndRelease` are distinct. `runtimeStopped` and `resourcesReleased` are separate facts. Stage preparation must quiesce I/O; stage release is idempotent, uncancelled cleanup. |

An options declaration is not a NAPI implementation. In particular, the current
legacy Promise result is text, not a carrier for arbitrary callback bytes.
The actual exported names remain only those listed at
`native/src/qfli_py_napi.cpp:459-472`.

The existing registry's three cases must not be conflated:

- Unknown handle: `sessions.get` finds no session, and the rejected call acquires
  no token (`native/ohos/QfliPyNative.ets:581-585`).
- Duplicate submission: rejection does not claim or free the existing active
  token (`native/ohos/QfliPyNative.ets:587-590`); the original submitted call
  retains its success/rejection cleanup (`QfliPyNative.ets:595-619`). The doubled
  regression verifies no early free, continued cancellation access and one
  eventual free (`native/tests/ohos_channel_test.cjs:227-240`). These returns do
  not prove a leak.
- Prepared and **never submitted**: `prepareRun` registers the token
  (`native/ohos/QfliPyNative.ets:250-268`), but there is no submitted native Promise
  to trigger the handler's completion cleanup. This separate abandonment path
  needs an explicit owner decision; unknown/duplicate rejection is not its cause.
  The unknown-handle doubled test submits no native work and frees no token
  (`native/tests/ohos_channel_test.cjs:276-282`).

## 2. Ownership/state-transition matrix

### 2.1 Internal state vocabulary — draft, not public states

| State | Owner and transition | Stop/release rule |
| --- | --- | --- |
| P: prepared, not submitted | OHOS session owner holds admission, stage/preparation I/O, and any token. There is no NAPI worker. P → A after preparation actually finishes. | Stop prevents later submission. Wait for preparation I/O to quiesce, then use the no-worker cleanup path. Never leave the token waiting for a Promise that was never created. |
| A: assembling native inputs | NAPI caller thread owns a not-yet-queued work holder, copied bytes/strings, argv storage and draft accumulator. Existing equivalent: `Run`'s `unique_ptr` (N-queue). | Validation/allocation failure destroys only resources already acquired. The upper owner still owns borrowed token/FDs. No native completion callback will rescue a failed submission. |
| D: deferred/work handle acquired, not queued | NAPI caller thread still owns the holder. An acquired Promise is JS-owned; the deferred and async-work handle are not malloc buffers. D → Q only on queue success. | If work creation fails, reject the created Promise. If queueing fails, delete the acquired work handle once, reject, then destroy the holder. Failure to create the Promise is a synchronous error. |
| Q: queued in NAPI, or worker waiting for the C mutex | The async completion path owns the work holder after `work.release()`. The session owner retains the token and lends FDs. Q → V only after C obtains the mutex, passes cancellation/setup, and initializes the VM. | A stop signal does not dequeue, finish, free, or release admission. Current NAPI never calls `napi_cancel_async_work`. Cancellation while waiting for C is observed only after the preceding VM releases the mutex. |
| V: VM/setup/unwind using borrowed state | The C worker owns VM access and tracked project descriptors. HAL borrows input and callback context. A callback may signal cancellation but cannot call NAPI/ArkTS, throw, longjmp, or re-enter C execution. | Keep all borrows alive through native return, including diagnostic output during unwind. A deadline or a cancellation flag is not evidence that the worker stopped. |
| R: synchronous native call returned | C has released its borrows and mutex. `RunWork.result` now owns the C result buffers; the accumulator still belongs to its work holder. R → J when the NAPI completion callback runs. | Do not relabel an already returned exit 0/nonzero result merely because a stop arrives now. Retain the token until worker completion, not merely until a test observes C return. |
| J: completing on the NAPI owner thread | Copy/convert the result and draft accumulator into JS-owned values. Existing order is settle deferred → result-free → async-work-delete → holder-delete (N-complete). | Shared cleanup must run on both OK and non-OK completion paths. Promise conversion/settlement failures need explicit handling; current unchecked statuses do not prove successful delivery. |
| X: adapter cleanup confirmed | No queued/running worker can use the token, inputs, FDs or accumulator. Remove cancellation lookup before freeing token; close owned FDs, finish output disposition, and release stage/admission under one finalizer. | Report `runtimeStopped` only after actual worker termination/no-worker proof. Report `resourcesReleased` only after owned cleanup settles. A retained output grant is separately owned, not a retained VM/stage. |

P/A/D/X are a review vocabulary, not newly declared NAPI/Core members. For a
future bridge, X must be reached exactly once through either **no worker ever
submitted** or **worker completion plus cleanup**. Merely observing R does not
prove NAPI work/result cleanup, and merely settling a wrapper timeout proves
neither R nor X.

### 2.2 Per-resource ledger

Every draft options-holder resource below is absent from current NAPI unless
marked existing. No pointer table or raw JS buffer is lent to C before storage
is stable. The C borrow end is a lower bound; retaining everything until J is
a simpler candidate, not a newly frozen layout.

| Resource | Allocation/ownership and transfer | Last valid use / release order | Existing coverage and missing boundary |
| --- | --- | --- | --- |
| Source bytes | Existing: `RunWork.source` owns a UTF-8 string copied during A. Draft options input needs owned bytes plus explicit `source_size`; do not silently send it through legacy `c_str()` semantics. | C may read the source through V. Free its backing storage after return, normally with the holder at J. For empty source retain a non-NULL address with size 0; bytecode input instead uses NULL source/size 0. | C1 covers sized/non-NUL-terminated and empty source. No current NAPI byte-snapshot coverage. |
| Finite stdin bytes | Existing: copied `stdin_text`; empty text becomes NULL at legacy invocation. Draft: native-owned byte snapshot or another reviewed immutable owner, mapped to `stdin_data/stdin_size`. | HAL reads it during V and clears its pointer before unlock. Do not mutate/free on cancel. Release after return/J. NULL stdin with nonzero size is invalid, not empty input. | C1 covers NUL, invalid UTF-8, shared cursor and EOF at C only. |
| Project path and entry path | Existing: `project_path`/`entry_file` strings owned by `RunWork`; C reads paths and copies entry into VM argv/file metadata. | Preserve strings and the actual owned project through native return. String lifetime alone cannot keep deleted stage files usable. Holder release at J; stage release at X. | C2 and C5 cover imports/reset/recovery. Ark tests prove routing only. |
| Leased module path and directory lease | Not present in NAPI. Declared C field: `leased_module_root`; draft native string owner plus OHOS module-directory lease. | Path is read in setup, imports can read files throughout V. Retain both path and directory lease until return; release lease only after all users finish. Do not broaden `project_dir`. | C2 covers precedence and no path leakage into the next call, not an OHOS lease lifetime. |
| Each program-argv string | Not present in NAPI. C declares `argv_count` and `const char *const *argv`; the holder must own each validated UTF-8/NUL-free string, including empty strings. | No mutation/reallocation once pointers are borrowed. Keep strings until return even though current VM setup copies them. Release with holder at J. | C2 covers ordered UTF-8/empty arguments, not JS-to-native ownership. |
| Program-argv pointer table | Separate native-owned table pointing into the finalized string storage; JS/NAPI callback `argv[9]` is only a local argument-handle array and is **not** this table. | Build pointers after all string-container growth. Table and pointees survive Q/V. Release table and strings only after C return. Avoid invalidation by moving the holder after pointer construction. | No NAPI test of table stability, partial-copy failure or long argument lists. |
| Bytecode pathname, if that C mode is selected | Existing legacy `bytecode_file` string is owned by `RunWork`. The C options declaration also permits a nonempty path, mutually exclusive with source/FD. | String and underlying file must survive return. For receiver FD pinning, leave this path NULL/empty rather than reopen it as a fallback. | C3 rejects ambiguous input and proves FD identity; no receiver bridge selection yet. |
| Legacy artifact-output pathname | Existing `RunWork.artifact_output` owns a copied string (`native/src/qfli_py_napi.cpp:179,201`). The legacy C path writer opens/truncates/tracks/closes its own project-contained output (`native/src/qfli_py_file.c:134-146`); it is not the borrowed-FD path. | Preserve the string and project through C return; destroy the string with work at J. C owns its internally opened descriptor, while the caller owns any surviving file. Do not use this path mode as an escape to the receiver's independent output root. | A1 tests pathname routing with a double. C3 tests the different borrowed-FD path. Neither establishes receiver artifact ownership through legacy NAPI. |
| Preparation read FD(s) for source/stdin/archive | Owned by the stage/OHOS preparer, **not** fields in `QfliPyExecutionOptions`. Reading a file/URI into the finite snapshot precedes native submission. | Close after that read/copy has truly quiesced, including failure/cancel. Keep the produced bytes until native return. A Promise raced against stop cannot release a still-reading FD/stage. | Core-life declares quiescence; existing native tests do not exercise OS grant/preparation FDs. |
| Borrowed bytecode input FD | Declared `bytecode_fd`; stage/session opens and validates the regular pinned object, or a reviewed native owner duplicates it (D3). C borrows the chosen descriptor. | Keep it open and do not change its offset during Q/V. C reads at current offset with read-ahead, never reopens/seeks/closes it. Close only after return/no-worker proof. A duplicate shares the open-file offset. | C3 covers renamed/replaced path, malformed input, advanced offset, and caller ownership. No NAPI owner-close accounting. |
| Borrowed artifact FD and partial output | Declared `artifact_fd/artifact_byte_limit`; session output owner creates/validates a fresh regular file. C does not own this FD or pathname. | Retain through return/no-worker proof. Then close/retain-for-read under one selected owner. On failure discard partial output after writer quiescence; on success copy/read/hash before stage deletion or grant promotion. No publication while writes may continue. | C3 covers compile-only, bounded/current-offset writes and open FDs, not adapter disposal/promotion. |
| Cancellation token | Existing `createCancel` allocates; Ark registry owns; `RunWork.token`/C borrow. Plain free has no join/refcount. Draft receiver must choose one owner compatible with existing sessions (D2). | Keep from P through Q/V and actual worker completion. Remove the session lookup before free, serialize signal/remove/free, and free once. On no-submit failure, free only after submission is impossible. Never reuse a cancelled token for another run. | C4 covers signal semantics; A1 covers registry logic using doubles; C6 covers a queued debug worker, not NAPI. |
| Callback function and opaque pointer | Declared C fields only. Function code remains loaded; `output_opaque` must point to a stable holder-owned accumulator, not stack/temporary/JS data. | C can call through HAL during V/unwind. Retain opaque state through return and through J if it is decoded there. `qfli_py_hal_finish` clears globals before unlock. | C4/C5 prove C callback cleanup, not an NAPI accumulator lifetime. |
| Individual callback `bytes,length` | C/VM-owned ephemeral borrow. Draft callback copies only the retained portion during that invocation. | The bytes cannot escape callback return by pointer. No NAPI/ArkTS call or exception may escape. Preallocation or caught nonthrowing failure bookkeeping must make this true. | C1 proves raw bytes and legacy-capacity bypass; no NAPI-thread conversion proof. |
| Bounded callback accumulator / stream metadata | Not present in NAPI. Draft holder owns retained bytes, sink/order metadata and truncation/failure bookkeeping; exact budget and terminal mapping remain D4. | Worker writes in V; completion reads only after worker completion, unless a separately synchronized delivery mechanism is reviewed. Retain until JS conversion at J completes; destroy on every terminal branch. A limit flag does not mean native stop. | No existing NAPI budget/allocator/decoding test. HAL's `result.truncated` is not the callback budget flag. |
| Options structure and scalar controls | Existing C declaration only; draft structure may live on the worker stack during the synchronous call and point to the holder-owned data. Scalars include sizes/counts, `heap_kb`, `compile_only`, FD numbers and limit. | Initialize both FDs to `-1` before selective assignment. Keep structure alive for the entire call, not just queue submission. Do not use all-zero FD defaults or reinterpret an options error as successful empty output. | C-validate/C3/C5 cover some malformed shapes; no NAPI packing test. |
| `RunWork` / draft additive holder | Existing A/D owner is `unique_ptr`; Q/J owner is the completion path. Current destructor owns its strings, not the externally owned token or C result automatically. | No post-queue delete in submitter. At J, free C result before holder deletion; include any draft accumulator/pointer table in holder destruction. On prequeue failure, RAII destroys acquired native copies. | No real NAPI allocation/work lifetime tests. |
| `napi_env`, argument handles and resource-name handle | Runtime-owned handles used on the NAPI owner thread. Existing `RunWork.env` stores a borrowed environment; Execute deliberately does not use it. | Do not use local `napi_value` handles from the worker. If retained JS data is chosen instead of copies, explicit references and detach/mutation rules are required (D1). Environment shutdown is D6, not implicit cancellation. | Current source only; real target-SDK and host-NAPI tests remain separate. |
| Async-work handle | Existing NAPI allocates in D. Submitter deletes it on queue failure; Complete deletes it after queue success. | Delete exactly once, never when merely cancelling a running/waiting worker. Creation failure has no acquired handle to delete. | A1 cannot prove NAPI allocation/deletion counts. |
| Promise, deferred and settlement values | Promise/JS values are NAPI/JS-owned. Work holds an opaque deferred, not a malloc allocation. Current prequeue paths distinguish synchronous throw from Promise rejection. | Settle once while env is usable. Do not manually free the deferred/promise. Copy result bytes into JS-owned storage before freeing native backing. Check conversion/settlement statuses rather than assume a successful empty value. | A1 proves surrounding handler completion with doubles, not real deferred/error behavior. |
| `QfliPyRunResult` struct and its output/error buffers | Struct is stored in work, zero-initialized before Execute. C allocates the two buffers. NAPI completion owns the free, even in callback mode where output is normally empty. | Read/convert before `qfli_py_result_free`, then delete work. Handle NULL allocation results without dereferencing or fabricating success. A non-OK completion still runs resource cleanup; native result existence must not be assumed. | C1–C5 free actual C results. No NAPI result-marshalling/OOM fault test. |
| Process-lifetime VM heap / static HAL arrays | C runtime owns `g_heap` and static legacy captures, not a session. The heap is allocated once and reused; VM state is initialized/deinitialized per invocation. | Do not put them in the per-run free ledger or claim a leak solely because warm heap memory remains. HAL pointer borrows, not these arrays, must be cleared per run. | C5 checks repeated runs/FD counts; it is not an allocator fault test. |

## 3. Terminal/failure transition matrix

**No-worker release:** prevent any later submit → quiesce preparation I/O → delete
an acquired-but-unqueued work handle → destroy input holder → remove/free the
owned token → close owned FDs/discard partial output → release stage/admission.
The exact prequeue rejection/deletion order is N-queue; token/FD cleanup belongs
to the upper owner, not to `RunWork` today.

**Worker release:** retain all borrows → let C unwind and return → let Execute
finish → perform J conversion/settlement and unconditional C-result/work/holder
cleanup → remove/free token and close/dispose owned FD/output resources → await
stage release → release admission. Successful artifact bytes must first move to
independent grant ownership if publication is authorized. These are dependency
constraints: token/FD release can be grouped differently after quiescence, but
no owner may publish X before all its cleanup has actually completed.

| Event / transition | Owner, last use, release path | Observable result from existing code; draft obligation | Existing hosted-test coverage |
| --- | --- | --- | --- |
| Work allocation or argument-copy failure, A → no worker | NAPI submitter destroys any holder/copies; upper session owns token/FD cleanup. No Execute/Complete is expected. | Existing `bad_alloc` paths throw synchronously; invalid arguments throw TypeError/RangeError. Draft argv/byte/accumulator partial allocation must do likewise without leaking or submitting. | A1 simulates native throws/invalid values and frees the claimed token. It does not inject a real NAPI/C++ allocation failure. |
| Promise creation failure, A/D → no worker | Submitter retains holder; no async-work handle has been acquired. Upper owner follows no-worker cleanup. | Existing synchronous error; no returned Promise to await. A wrapper must catch this and finish its claimed session, not wait forever. | A1 tests synchronous throw only with a double. No real Promise-creation failure coverage. |
| Async-work creation or queue failure, D → no worker | Create failure: holder cleanup, no work-delete. Queue failure: delete the acquired handle once, reject, then holder cleanup. Token/FDs stay with upper owner until rejection/failed-submit proof. | Existing returns a rejected Promise. Draft must prove zero Execute/Complete calls and no orphan deferred. | A1 async rejection exercises outer cleanup only. Real NAPI status injection is missing. |
| Stop before submission, P/A → no worker | Session owner latches stop, blocks delayed submit and quiesces I/O. Frees prepared token/copies/FDs without waiting for native completion. | No source side effect. The existing standalone registry's pre-cancel-then-submit path is different: it retains the token and eventually receives native 130. Draft receiver must explicitly choose its never-submitted finalization. | A1 covers pre-submission signal routing, not abandoned preparation. Core-life is a declaration, not platform resource evidence. |
| Stop while queued/waiting for mutex, Q → R/J | Async completion still owns work; retain token/input/FDs until actual completion. After mutex acquisition C observes signal before VM/HAL setup. | C returns 130, empty output, returned `error` containing `KeyboardInterrupt`, and zero callback calls. Existing NAPI resolves this outcome on `napi_ok`; it does not reject merely because exit is 130. | C4 proves pre-cancelled C semantics; C6 proves queued-debug cancellation/no side effect. A1 has separate queued-session doubles. None proves real NAPI queued lifetime. |
| Stop in VM, V → R/J | Worker owns VM; callback/context/token stay alive through cancellation diagnostics, file/VM/HAL cleanup, then J. Upper owner releases only after that. | C returns 130. In callback mode diagnostics are callback stderr; returned output is empty/error NULL after successful setup. Legacy NAPI instead marshals legacy captured diagnostics. Blocking native I/O has no proven interrupt guarantee. | C4 real callback-triggered VM stop; C5 recovery; A1 cancellation ownership only. |
| Returned setup failure before V, Q → R/J | Shape validation uses no VM/HAL; cold heap failure unlocks before returning. Result buffers still need C-result free at J. Retain token through worker completion and FDs at least through native return. | Invalid options/argv/heap setup returns exit 1 with returned error and no callback, not a Promise rejection. Source selection/argv validation (`native/src/qfli_py_bridge.c:583-599`) precedes the call into execution (`:601-603`) and its locked cancellation check (`:490-494`), so a signalled token does not override invalid options. Legacy NAPI argument validation also precedes queue submission (`native/src/qfli_py_napi.cpp:250-306,353-365,384-391`); it is not the options ABI. | C3 ambiguous source/FD/path; C5 invalid stdin shape. No cold-heap allocator fault or NAPI preservation of setup diagnostics. |
| Python exception or malformed bytecode, V → R/J | C unwinds, reader/tracked files clean up, borrowed FDs remain open; J frees result. Adapter disposes partial output after quiescence. | Exit 1; callback mode sends diagnostics only through callback after successful setup. A rejected NAPI Promise denotes infrastructure/transport failure, not every Python error. | C3 malformed input/syntax; C4 exception; C5 recovery; A1 malformed-outcome tests are doubles. |
| Callback retained-stream limit, V remains active until return | Draft accumulator owns budget/truncation. Copy only within the chosen budget and discard excess without throwing. Either continue execution or request token cancellation under reviewed D4 policy; do not free context on overflow. | Existing callback C path imposes **no** legacy stream cap and normally returns `truncated=0`. Draft must report its own retained-output truncation through the existing reviewed adapter mapping; no new wire field is implied. | C1 proves 300000 bytes bypass legacy cap, not adapter cap enforcement. No existing accumulator-limit test. |
| Artifact byte limit/write failure, V → R/J | C writer raises EFBIG/write error; caller retains open FD and owns partial output. Do not delete/reuse the output while writer can still run. | Normally exit 1 with callback stderr under callback mode; zero budget writes no bytes. Preserve real native result unless an actual stop caused unwind. No successful artifact publication. | C3 covers zero/four-byte budgets, preserved prefix/current offset and caller-open FD. It does not cover adapter deletion or write-error fault injection. |
| Normal completion / nonzero program exit, V → R/J/X | Worker release path. Copy JS result before freeing native buffers. Later stop lookup must not touch freed token or replace the result. | Existing NAPI resolves actual exit/output/error/truncated, including Python exit 7. Draft Core outcome mapping must distinguish program exit from a latched cancel/timeout; integer 130/124 alone is not a cause. | C1/C2/C5 plus C smoke exit cases; A1 preserves a mocked exit 7 and late-stop no-op. Real NAPI additive completion is missing. |
| NAPI conversion/settlement failure or non-OK Complete, J → cleanup | Completion owner must free result/work/holder regardless of conversion failure. Upper owner must not confuse failed delivery with a still-running VM. | Existing non-OK status attempts rejection and cleanup. `MakeString`, result-field construction, resolve/reject and work-delete statuses are unchecked. No evidence proves recoverable failures always settle; D6 is required before asserting that. | No real NAPI fault coverage. A1 proves what the handler does *if* a rejection/malformed value reaches it. |
| Native returned, then stop/deadline before J, R → J | Work/result/accumulator still belong to completion; retain token until worker done. A signal now must not rewrite the already-produced result. X still waits for cleanup. | Existing Execute simply stores the C result; no post-return token-based exit rewrite. Draft `stopAndRelease` must join completion/finalization, not resolve success on the signal. | No NAPI race-window coverage. Existing late-stop A1 is after mocked Promise completion. |

## 4. Existing hosted tests: precise coverage, not new evidence

These identifiers are used in the matrices. Test bodies establish the stated
scope. No test or hosted run was executed/repolled for this document.

| ID | Exact test source | What it covers / does not cover |
| --- | --- | --- |
| C1 | `native/tests/toolchain_runtime.c:194-256`; `native/src/qfli_py_hal.c:29-30,123-151` | Real C sized source, empty source, raw finite stdin/output, EOF and independent sinks. The `300000`-byte case at `toolchain_runtime.c:249-255` exceeds the legacy stdout capacity `256 * 1024` (`hal.c:29`, maximum retained bytes 262143 after NUL reservation); callback dispatch returns before that cap. No JS snapshot/decoder or callback budget. |
| C2 | `native/tests/toolchain_runtime.c:258-305` | Real C UTF-8/empty argv, import precedence, fresh modules and leased-root reset. No NAPI argv storage/lease owner. |
| C3 | `native/tests/toolchain_runtime.c:307-433,527-530` | Real C compile without side effects, original-open-object bytecode load after path replacement, malformed input, open/advanced borrowed input FD, bounded artifact writes, syntax failure and FD-count recovery. No NAPI FD transfer or adapter publication. |
| C4 | `native/tests/toolchain_runtime.c:436-469` | Real C pre-start stop, zero side effect/callback, callback-triggered in-VM stop, separated cancellation diagnostics and exception cleanup. No real NAPI queue. |
| C5 | `native/tests/toolchain_runtime.c:471-508`; `native/tests/smoke.c:112-114,211-231` | Options suite: legacy capture after options/cancel, repeated runs/FD recovery, borrowed callback not reused and pre-VM invalid-input error. Smoke suite: exact `sys.exit(7)` regression at `smoke.c:112`, overflow/recovery at `:113-114`, and tracked-file cleanup at `:211-231`. Exit-7 coverage is not attributed to `toolchain_runtime.c`. No C-result allocator failure. |
| C6 | `native/tests/debugger.py:461-556` | Ordinary VM holds mutex using ready/release files; queued **debug** worker is stopped before release; both threads are joined and sentinel remains absent. This is a scheduling pattern and C/debug regression, not NAPI evidence. |
| A1 | `native/tests/ohos_channel_test.cjs:185-287,331-357` | Actual ArkTS handler with native/platform doubles: sync throw, rejection, malformed result, successful/late stop, duplicate claim, separate queued tokens, pre-submit stop, allocation-zero and argument-error cleanup. `:4-5` explicitly excludes C VM, NAPI worker, ArkTS type checker and device. |

Hosted wiring is `.github/workflows/app-check.yml:148-152,194-198` with
`native/tests/run_host.sh:9-20` for real C suites and fresh-library debugger
checks. `.github/workflows/app-ohos.yml:215-218` runs A1 with SDK TypeScript and
doubles. The recorded original C baseline is Python
`0f33b4458b50088ae2b2284d1827115bab854124`, run `46870149307`, 100 smoke and
83 options assertions (`hosted-progress.md:7-12`). Later recorded component
runs at `b3b3077153709ccee2bd40179f656b383b54fd4a` include App hosted checks
`47375659543`, App OHOS `47375694822`, and Native OHOS `47375751507`
(`hosted-progress.md:406-434`). These are existing recorded workflow results,
not newly inspected per-case logs or proof of a real options-to-NAPI bridge.
Target compilation/package success is not native resource-lifetime execution.

## 5. Concrete new hosted test cases and minimal private seams

### 5.1 Test-only seams, not public APIs

- **S-real:** the production NAPI translation unit, a real same-job MicroPython
  runtime, and real Node N-API for host execution. The proposed include-forwarding
  header/host runner in `napi-adoption-preparation.md:46-53` may adapt inclusion
  and registration only; it must not replace runtime/NAPI calls with doubles.
  Prove this seam is faithful and compile separately against the pinned OHOS SDK.
- **S-fault:** a test-build-only, one-shot, site-scoped allocator/status failure
  controller for holder/copy/accumulator allocation and NAPI create/queue/convert
  calls. Return a selected failure only at the requested site; successful calls
  still execute the real API. Do not globally exhaust the Node process, change
  production C sources, or add faults to release exports. Record whether the
  injected NAPI failure has a pending exception instead of assuming it does not.
  A non-OK completion-status case forwards one changed status into the single
  real completion invocation; it must not invoke cleanup a second time.
- **S-ledger:** test-build counters/events for holder construction/destruction,
  acquired/deleted async work, Execute/Complete entry, C-call return, C-result
  free, token allocation/free and owned FD close. Observation must not dereference
  freed resources. Count borrowed-FD owner closes separately from C activity.
- **S-gate:** private deterministic barriers before native call and after native
  return, plus an out-of-band atomic/latch observation of a callback-ready marker.
  Do not call JS/NAPI from that callback. Gate release and all worker joins belong
  in unconditional test cleanup. Use actual in-VM ready/release files for the
  mutex-holder case, following C6, not a fixed sleep as proof of VM entry. For a
  precise second-worker lock-entry event, a test-link observer may wrap
  `qfli_py_runtime_lock` and then call the real lock; it must not replace mutual
  exclusion or edit the production C source. Observe this event from outside JS
  callback execution. Merely entering Execute is not proof of waiting at C's lock.
- **S-cold:** an isolated hosted subprocess for heap/result-allocation failures.
  The retained global heap means a warm run cannot prove cold heap allocation
  failure. Scoped test linkage/wrapping must target C allocations without failing
  unrelated Node allocations. This is fault testing, not a runtime replacement.

The seams are requirements for later test-owner review, not files or functions
implemented by this document. Existing `native/tests/ohos_channel_test.cjs`
remains useful for outer-handler logic but cannot stand in for S-real.

### 5.2 Before/after assertions

For every case, warm ordinary host/NAPI infrastructure first unless testing cold
startup. Snapshot a **scoped ownership ledger** and owned-FD baseline. Before
release, assert that live workers still own their inputs/token/FDs. After actual
completion/finalization, assert one owned finalizer and no duplicate result.
Require one deferred settlement only if a Promise exists and the environment can
settle it; synchronous errors and L13's unavailable-delivery outcome are distinct.
Require zero remaining per-run holder/work/result/accumulator/token allocations,
no extra owned FDs, and a successful subsequent real execution where the process
remains usable. Exclude process-lifetime C heap, JS GC timing, and unrelated Node
descriptors from per-run leak assertions. Never deliberately free a live token
or close a borrowed FD to provoke a UAF.

| Case | Before / trigger | Required after assertions | Seam and existing gap |
| --- | --- | --- | --- |
| L01: complete resource baseline | Real legacy run using only its declared arguments. After reviewed wiring exists, exercise the additive path with finite bytes, independent sinks, empty/Unicode program argv, token, and actual exit 7. | Exact bytes/order/exit preserved under each path's declared semantics; C-result freed once; one async-work delete and holder destruction; token freed by its selected owner only after completion. Later session remains cancellable. | S-real/S-ledger. Existing C exit-7 authority is `native/tests/smoke.c:112` (C5), not `toolchain_runtime.c`. C1/C2 cover bytes/argv; A1 covers outer-handler behavior with doubles only. No existing real NAPI additive exit-7 execution is claimed. |
| L02: partial native allocation | Fail holder creation; then each source/stdin/path/module/argv-string copy, argv table allocation and accumulator preallocation separately, including after earlier copies succeeded. | No Execute/Complete or native side effect. All earlier acquisitions return to baseline. Synchronous error before Promise creation, or reviewed single rejection if failure is later. Upper session removes/frees its token and closes its owned FD set once. | S-fault/S-ledger. No current real NAPI allocation-failure suite. |
| L03: Promise/work/queue allocation | Independently fail `napi_create_promise`, resource-name creation, async-work creation and queueing. Before each attempt record which handles actually exist. | Promise-create failure: no async work. Work-create failure: no work-delete. Queue failure: one delete, zero Execute/Complete. No orphan returned Promise when recoverable failure permits rejection. Resource-name failure is an existing unchecked-status gap, not an assumed passing case. | S-fault/S-ledger. A1 supplies only synthetic throw/rejection cleanup. |
| L04: token creation/publication failure | Fail token `calloc`, then separately fail the NAPI number creation after successful token allocation. No session is yet registered. | Allocation-zero is visible and no worker starts. For number-publication failure, the native token must not be orphaned. Current `CreateCancel` does not check `napi_create_int64` or free on that failure; record the gap for owner review rather than claim success. | S-fault/S-ledger. A1 tests zero returned by a double, not real token publication. |
| L05: stopped preparation, never submitted | Hold a source/input read or later preparation continuation; stop the session before submit, then let I/O quiesce and resume the continuation. | No queue/Execute/Complete, no sentinel, no late submit. Read FD closes only after I/O stops; prepared token is freed once without a native Promise; stage cleanup settles before admission release. Repeat stop/dispose invokes no second finalizer. | Stage test fixture plus S-ledger. Native integration is not exercised if no worker starts; distinguish that adapter test from S-real cases. |
| L06: stop at NAPI queue gate | Submit, hold before native call, mutate only caller-owned JS inputs after submission, signal the real registered token, then release the gate. | Until release, token/copies/FDs remain live and Promise is pending. Afterwards pre-start 130, returned diagnostic preserved once, zero callback/sentinel and one cleanup. No NAPI queue cancellation is required. | S-real/S-gate/S-ledger. C4 is C-only pre-cancel. Snapshot content is exercised without stop separately in L10. |
| L07: stop behind occupied C mutex | First VM writes/closes ready marker and holds lock until release file; observe the second NAPI worker entering the real C lock through the test-link observer, then signal its token before releasing the holder. | Both runs remain pending while lock held; second resources stay live. Finally release/join both even on assertion failure. Holder exits normally; second returns 130 with zero callback/sentinel. Its result/token/work are reclaimed once, not on signal. | S-real/S-gate/S-ledger plus C6 handshake. C6 currently tests a debug worker, not this NAPI path. |
| L08: confirmed in-VM stop | Program emits ready bytes then loops. Observe readiness via private atomic/latch, signal token from owner thread, and issue duplicate stop while completion is pending. | Preceding output retained, exit 130 and one cancellation diagnostic, no duplicate completion/free. All callback bytes are consumed/copied before accumulator destruction. A blocking-I/O variant must retain resources and report unconfirmed stop until worker actually ends. | S-real/S-gate/S-ledger. C4 covers callback-triggered C stop, not owner-thread NAPI cancellation/cleanup. |
| L09: setup and returned-diagnostic failures | Invoke actual options with ambiguous source/FD, NULL stdin/nonzero size, NULL argv element; separately force every cold `ensure_heap` malloc fallback through its minimum to fail, not just its first attempt. Put a sentinel in otherwise valid source. | Exit 1, no callback or sentinel, returned error delivered once and C-result freed. Borrowed input offset/output size unchanged on pre-VM rejection. Repeat invalid options with signalled token to assert validation precedence. Do not turn returned setup failure into exit 0. Cold-heap evidence covers that setup branch, not every VM-internal allocation site. | S-real/S-cold/S-ledger. C3/C5 cover some validation shapes only. |
| L10: snapshot/table stability | Hold before C, submit sized source and stdin with trailing unselected bytes; mutate original JS buffers and replace argv-array elements before release. Use many empty/Unicode args to force holder growth during A, plus distinct paths/modules. | Native sees the submitted snapshot, exact chosen source length, exact finite stdin and original argv order/bytes. Pointer-table addresses remain valid. Invalid argv/bytes fail before side effects under the reviewed transport rules. Native binary support does not enlarge OHOS's current UTF-8/no-NUL input contract. | S-real/S-gate; D1 must choose storage first. C1/C2 cover C behavior, not async copying. |
| L11: FD pin/offset and failure disposal | Open compatible bytecode, replace/rename its old path, lend its FD at a selected valid prefix offset. Compile separately to fresh output with a preserved prefix; try budget 0, 4 and sufficient bytes, malformed bytecode, syntax failure and injected write error. | Actual opened bytecode object runs without source/path reopen. Input FD remains open and offset advances, with no exact final offset assumption. Artifact prefix survives; new bytes never exceed budget; owner closes once after native return. Failed partial output is discarded once and never published; next call works. | S-real/S-ledger, test-only writer error injection if needed. C3 covers C pin/budgets, not NAPI close/dispose/publication ordering. |
| L12: bounded stream and callback allocation | Produce stdout/stderr with NUL, invalid/split UTF-8, exact cap, cap+1 and one chunk larger than cap. Force any fallible accumulator append/decoder preparation site. | Retained bytes never exceed the reviewed budget. Callback never throws/uses NAPI. Truncation is explicit and independent of HAL `result.truncated`. Exact reviewed final text mapping holds; if cancellation-on-limit is chosen, join real stop before release and retain its actual result/cause. Verify diagnostic output after limit is safely handled. | S-real/S-fault/S-ledger; D4 selects budget/mapping/policy. C1 demonstrates why legacy caps cannot supply this proof. |
| L13: completion conversion and C-result OOM | Separately fail JS object/string/field conversion, resolve/reject, and each C result-string allocation. Also exercise a non-OK Complete status with and without an executed native call. | C result/work/holder cleanup still occurs exactly once. Detectable malformed output must not become fabricated success; NULL error alone cannot identify a lost diagnostic under the current C ABI. Recoverable conversion failures reach the upper owner. If the pinned env cannot settle, record unavailable delivery separately from native quiescence, not a fulfilled/rejected Promise. NULL pointers never crash conversion. | S-fault/S-cold/S-ledger; D6 decides supported failure guarantees and the undetectable-error-copy gap. Current statuses are unchecked and no existing test closes this. |
| L14: late stop, repeated failure/recovery, teardown | Gate after native return but before worker completion; request stop/deadline/dispose, release gate, then issue late stop after finalization. Separately tear down a hosted test environment with pending work only under the reviewed SDK drain protocol. | Stored successful/nonzero result is not rewritten from token flag; resources remain retained until worker completion and cleanup. Late lookup does not call native on freed token. Repeated failures plus success leave baseline counts. Teardown must prove worker drain before environment/resource destruction; a timer expiry alone is not proof. | S-real/S-gate/S-ledger. A1 covers only after-Promise late stop. D2/D5/D6 must settle the real finalization/shutdown contract. |

## 6. Exact cross-layer decisions still requiring owners

No alternatives below select a new exported function or change C/Core types.
The implementation owner must record the selected internal policy and update
its corresponding assertions before treating those cases as accepted.

| Decision / owner | Existing boundary | Alternatives for review and required invariant | Cases unlocked by a decision |
| --- | --- | --- | --- |
| D1: byte/argv storage — native + OHOS owners | C borrows pointers; current NAPI copies strings (N-input/C-borrow). | Native snapshot of every byte/string before queue **or** adapter-owned immutable native backing retained through completion. Retaining a JS reference alone prevents neither mutation nor detachment; any retained-JS alternative must prove both and retain explicit NAPI references. Decide empty-source sentinel storage and pointer-table construction order. | L02/L06/L10, not an OHOS transport expansion. |
| D2: token and app-wide admission — OHOS + native owners | Existing Ark registry owns the token; C free has no lifetime synchronization. Local channel/startup work can also enter the same VM (`native/ohos/QfliPyNative.ets:310-433,517-518`). | Retain borrowed tokens under one adapter finalizer compatible with the existing registry **or** introduce a separately reviewed private native lifetime holder with explicit cancellation access. Choose exactly one free authority and one signal/remove/free synchronization mechanism. A receiver-only busy flag cannot exclude local/startup/debug work. Prepared-but-unsent tokens require a no-worker release path in either choice. | L04–L08/L14. No numeric pointer is exposed as a Core session identity. |
| D3: FD holder — OHOS + native owners | Both C FDs are borrowed; runtime never closes them (FD/C-borrow). | Borrow the stage/session descriptor while its owner retains it **or** duplicate into a per-run native holder and close only that duplicate after completion. Duplication does not make an independent file offset. Select the post-compile reader/hash/grant-copy owner and failure-discard owner so close/publication cannot race. | L02/L05/L11. No path-reopen fallback. |
| D4: accumulator/terminal projection — OHOS + native owners | Callback raw bytes bypass HAL limits; Core runtime outcome exposes `text` and `outputTruncated` (`types.ets:125-129`), not a new stream schema. | Review fixed preallocated bounded capture versus bounded nonthrowing growth; select per-sink or joint retained budget, ordered single-text projection, incremental UTF-8 replacement and truncation behavior. Decide discard-and-continue versus request-cancel-on-cap. Any cancellation-on-cap needs an explicit internal cause ledger and real completion, not an invented C exit or public field. OHOS final text remains at most 4 KiB UTF-8 per `ohos-adapter-boundary.md:213-224`. | L02/L08/L12/L13. No capability/wire change is authorized. |
| D5: stop/result/finalization join — OHOS owner with native review | Core separates runtime completion, stopped, and released; C only returns exit/streams and does not encode the stop cause. | One idempotent finalization Promise shared by completion/stop **or** separate join points over one guarded cleanup authority. Both must await actual worker end and resource cleanup. Define races among ordinary `sys.exit(130/124)`, cancellation, timeout, R-before-J stop and dispose without replacing an already produced native result. Failed/unconfirmed stop retains resources/admission. | L05–L09/L14. No Future timeout is proof of `runtimeStopped`/`resourcesReleased`. |
| D6: NAPI failure and environment shutdown — native + test owners, OHOS SDK reviewer | Completion conversion/settlement and token-number statuses are unchecked; C result malloc can yield NULL (N-complete/N-token/C-result). No reviewed drain protocol is established here. | For recoverable failures, choose checked conversion with unconditional cleanup and one usable rejection/exception path. For unrecoverable allocation/env shutdown, document the pinned SDK's guarantees and an explicit drain/retain protocol. Distinguish detectable NULL output from NULL error, which is also legitimate: stronger detection of lost error copies requires a separate C-result scope review, not a NAPI guess. Decide host teardown drain versus a supported env cleanup hook. Do not reset/free the C cached heap to simulate cold startup. | L03/L04/L09/L13/L14. Requires real hosted fault/SDK evidence, not A1 doubles. |

## Handoff

The native owner can use sections 2–3 as the per-resource review checklist and
L01–L14 as concrete assertions when an additive bridge is separately authorized.
The test owner has bounded seam requirements, not permission to alter production
exports. The OHOS owner must settle D1–D5 with the native owner; D6 also needs
pinned-SDK review. The root retains Git/CI and adoption authority. This draft
changes no source/default/capability and supplies no new runtime or device proof.
