# NAPI Adoption Preparation

## Decision and status

- **User decision: KEEP default `476a30acee21dc486ee2849dd8064a7be665e4d5` pending adoption notice.** Do not alter the setup default, dependency pin, or synced Core source in this preparation.
- Core receiver source `97cad7ed134f6f9f3f1dae00a1a4a51586b4a524` is delivered, and the exact receiver bytes/provenance are already synchronized in merged PR #4. Python NAPI and Ability runtime wiring remains pin-gated until an adoption notice authorizes the Core pin.
- This is a plan only. It changes no source, capability, dependency, or public protocol. All future NAPI entry names and cross-layer interface shapes are unapproved proposals; none is a frozen signature.

## Current gap

The existing NAPI `run` accepts nine positional arguments, copies strings into async work, invokes legacy `qfli_py_execute`, and resolves a Promise in completion. It has no byte-length buffers, program argv, leased module root, descriptor-based artifact output, or raw output callback. The bridge header already declares `QfliPyExecutionOptions` and `qfli_py_execute_options`; that source declaration does not define an approved NAPI or receiver API. Core's portable types model the receiver request, staging, synchronous runtime handle, completion, and stop/release, but Python has not wired them to NAPI or an Ability.

References: [task requirements](../prd.md), [design](../design.md), [implementation plan](../implement.md), [NAPI source](../../../../native/src/qfli_py_napi.cpp), [bridge header](../../../../native/src/qfli_py_bridge.h), [Core receiver types](../../../../interop/shared/core/ohos/receiver/v1/types.ets), [existing OHOS boundary research](ohos-adapter-boundary.md), and [Core delivery receipt](core-source-delivery-receipt.md).

## Mapping to the existing options declaration

| Receiver/runtime data | Existing native options field(s) | Preparation notes |
| --- | --- | --- |
| Source | `source`, `source_size` | Preserve exact bytes and length; source need not be NUL-terminated. Respect the documented exclusive source selection with bytecode input. |
| Finite stdin | `stdin_data`, `stdin_size` | Copy request bytes and keep them alive through the worker's synchronous native call. Core's finite input ends at EOF; do not inherit process stdin. |
| Program arguments | `argv`, `argv_count` | Preserve order and empty strings; native appends arguments after `entry_file` as `argv[0]`. Validate against the frozen receiver contract, not a new NAPI protocol. |
| Project and entry | `project_dir`, `entry_file` | Point project access at the owned staged project; do not widen it to expose modules or output. |
| Leased modules | `leased_module_root` | Replaces the project-local bundled root while retaining entry/project/lib precedence and project file-access confinement. |
| Bytecode input | `bytecode_file` or `bytecode_fd` | Select one documented input mode. A borrowed FD is read at its current offset without reopen/seek/close; the caller retains it through native completion. |
| Compile artifact | `artifact_fd`, `artifact_byte_limit` | Caller validates/creates the regular output and owns its FD. Native enforces the byte limit; it does not seek, truncate, or close. Caller discards partial output on failure. Set unused FDs to `-1`. |
| Output streams | `output_callback`, `output_opaque` | Raw bytes arrive synchronously on the VM worker. Caller owns bounded capture/decoding/framing and stream mapping. Do not call NAPI/ArkTS from this callback or re-enter the VM. |
| Execution controls | `heap_kb`, `compile_only`, `cancel_token` | Keep token valid until the queued worker has actually completed; a cancellation signal is not completion or confirmed stop. |

The options call itself is synchronous. NAPI must keep every borrowed buffer, token, and descriptor valid until that call returns. Its async-work Promise then settles through the completion callback, which frees the C result and NAPI work. ArkTS must not free the token or close borrowed descriptors early; define one owner for every handle and release it after worker completion, including error and cancellation paths.

In callback mode, VM diagnostics arrive through the callback, while setup failures and pre-start cancellation can still return `QfliPyRunResult.error`. Preserve that returned diagnostic without duplicating callback output. The callback must not throw, longjmp, re-enter the VM, or call NAPI/ArkTS. Retain bounded bytes on the worker and perform any JS conversion on the owning thread. The retained-byte limit and stream-to-terminal mapping require review before implementation.

## Core lifecycle and cleanup contract

`ReceiverPorts.startRuntime` must synchronously return a `ReceiverRuntimeHandle` before starting asynchronous native work. The handle exposes a completion Promise and `stopAndRelease`; stop reports actual runtime stop and resource release separately. Artifact publication is valid only after the synchronous start call returns. The adapter should connect completion to the NAPI Promise, not equate a cancel request with completion.

Core preparation operations must settle only after their I/O quiesces. On every terminal path, wait for native completion or actual stop before releasing token, descriptors, and runtime admission. Then perform idempotent, uncancelled `ReceiverProjectStage.release`; it releases the input grant, finite input, and owned stage and settles after cleanup finishes. Do not release the stage or borrowed handles while native work may still read them. A late completion must not trigger duplicate finalization or early reuse of session resources.

## Minimal disjoint ownership for a later implementation

- Native owner: implement the reviewed additive bridge in `native/src/qfli_py_napi.cpp`. The existing options ABI is sufficient for the mapped fields; change `qfli_py_bridge.h` only if a separately reviewed gap requires it. Preserve legacy exports and consumers.
- OHOS owner: after pin authorization, own the Python adapter and Ability/manifest wiring. Consume the delivered Core API and source bytes; do not edit Core's shared receiver implementation or capability data as part of this preparation.
- Test owner: own the proposed `native/tests/node_compat/napi/native_api.h`, `native/tests/run_napi_host.sh`, and `native/tests/napi_host_test.cjs`. These paths are proposals, not existing tested files. Keep fault injection confined to test inputs.
- Root/coordinator: implement only user-authorized pin adoption, review exact Core source/provenance and cross-owner interfaces, assign file allowlists, and own workflow/Git/CI changes. Retain capability and publication gates until their required evidence is accepted.

## Hosted evidence proposal and implementation gates

- Linux hosted job: build the production NAPI binding as a real `.node` adapter against the same-job production MicroPython runtime. A test-only include-forwarding seam may route the OHOS NAPI include to real Node N-API headers; it must not replace NAPI calls or the runtime with doubles. Exercise raw source/stdin bytes, argv, callback output, Promise completion, cancellation, FD lifetime/limits, failure cleanup, and repeated calls. Prove the include/registration seam is faithful before relying on its results.
- Reuse the fresh host runtime produced by `app-check.yml`. Pin matching Node binaries/headers in the eventual workflow change. Do not substitute downloaded runtime binaries or another run's artifacts.
- Require actual cases for embedded-NUL stdin and Unicode argv; mutate a JS input buffer after submission and verify snapshot semantics; compile without a source side effect and rerun the real bytecode without source; retain borrowed FD ownership and current offsets.
- Use ready/release handshakes for queued cancellation, with release and both joins in unconditional cleanup. Check invalid inputs before side effects, returned pre-VM errors, byte limits, stream truncation, and a successful call after every failure. Test Promise/work-queue allocation failures through separate test fault injection; successful calls do not establish those paths.
- The existing `native/tests/ohos_channel_test.cjs` uses doubles; it is useful for channel behavior, not evidence of real NAPI/native execution.
- Separately compile against the target OHOS SDK on a hosted runner. Separately record supported-device Ability identity/grant/lifecycle, real cancellation and cleanup evidence. Linux `.node` success cannot substitute for target-SDK compilation or device acceptance.
- Before implementation: receive the adoption notice for the immutable Core pin; preserve the already synchronized receiver bytes/provenance; settle runtime/Ability wiring and NAPI callback-thread delivery/ownership; assign disjoint file ownership. Hosted integration alone does not enable capabilities or establish publication. The [OHOS identity/grant and lifecycle gates](ohos-adapter-boundary.md#5-follow-up-integration-and-required-evidence) and [Next-UID/release gates](hosted-progress.md#external-integration-gates) remain open. No local build, test, analyzer, formatter, install, code generation, device operation, or artifact download is part of this plan.

## Unresolved choice

No adoption notice has authorized replacing the default Core pin. Keep `476a30acee21dc486ee2849dd8064a7be665e4d5` until that notice; choose no future NAPI entry name or cross-layer signature in advance.
