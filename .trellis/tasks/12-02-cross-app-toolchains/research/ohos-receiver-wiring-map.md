# DRAFT — OHOS receiver source-to-source wiring map

**Conclusion:** the received Core receiver supplies decoding and session/grant
policy, but Python supplies none of its platform/runtime ports today. The missing
work is the concrete Ability → ports → staged project → synchronous runtime
handle → independent output grant chain below. A source copy is not an endpoint.

This is **preparation only** for `.trellis/tasks/12-02-cross-app-toolchains`.
It is not adoption, implementation, green evidence, an API freeze, or permission
to change an API, schema, default, capability, or UI. The Core setup default stays
`476a30acee21dc486ee2849dd8064a7be665e4d5`. Only this Markdown file is authored.
Root owns adoption, Git mutations and hosted dispatch. No local dynamic check,
SDK/package/artifact download, device operation or private-log read accompanies it.

## 1. Evidence convention and the exact integration surface

All **P** references mean Python
`ed1136d7889300c8f3c4a948b43f9fb2a6c88da0`, not another worker's edits.
**C** means Core `97cad7ed134f6f9f3f1dae00a1a4a51586b4a524`.
**N** means Next amendment 5 `67b384e0be946af43796852ceb920f15ee0b5c42`,
design blob `40c81bc0e2da3c9339ecaab8c0069627d92c637a`.

For compact file:line references, **R/** expands to P's
`interop/shared/core/ohos/receiver/v1/`. Its ten `.ets` blobs equal C's
`interop/ohos/receiver/v1/` blobs, checked with read-only Git-object comparison.
In particular, `types.ets` is blob `26ea1c21358381f95eaca82c0369bee5e94b6317`
and `receiver_host.ets` is blob `87ad926e9e96639639d7738ed10bf7b14dca38cf`.
Thus R line references also identify those exact received Core sources.
P's `interop/shared/core/SOURCE.md:9-24,30-50` and
`tool/ci/verify_core_receiver.py:15-33` bind the source and manifest digest
`075d71ab737c731414a804c094583484210efeb0ddd045df2e9f045a68c497de`.
The copy exists; do not repeat the historical instruction to obtain/sync it.

The existing factory and ports are declared at `R/index.ets:1-19` and
`R/types.ets:110-255`. No Python call site instantiates that factory.
P's `.trellis/tasks/12-02-cross-app-toolchains/task.json:27` still has
`core_implementation_sha: null`; the unchanged setup default is
`.github/actions/app-setup/action.yml:25`. Neither observation closes an adoption
gate.

Short Python filenames below resolve as follows: `QfliPyNative.ets` is
`ohos/entry/src/main/ets/plugins/QfliPyNative.ets` (its native/ohos mirror has
identical bytes); `module.json5` is `ohos/entry/src/main/module.json5`;
`app-ohos.yml` and `app-check.yml` are under `.github/workflows/`;
`qfli_py_bridge.c`, `qfli_py_file.c` and `qfli_py_bridge.h` are under
`native/src/`. Short received `.ets` references resolve under R. Short C
`interop_targets.dart` resolves to `lib/interop/interop_targets.dart`; short N
`StudioInterop.ets` resolves to
`ohos/entry/src/main/ets/interop/StudioInterop.ets`. N `design` means
`.trellis/tasks/12-02-cross-app-toolchains/design.md` at the frozen SHA above.

This document deepens [OHOS adapter boundary](ohos-adapter-boundary.md), rather
than repeating its VM/platform survey. Native allocation, callback-thread and
NAPI fault details belong to [NAPI lifetime review](napi-lifetime-review-matrix.md).
Here the deliverables are per-port owners, actual ingress/egress mappings,
ordering assertions, and the unresolved platform decisions.

### Proposed implementation file ownership — names are not approved APIs

**A/** below means `ohos/entry/src/main/ets/entryability/`.
**O/** means `ohos/entry/src/main/ets/interop/`.
Every new path in this table is a **draft file allocation**, not an existing
module/export or an instruction to create it now. Root must assign disjoint
allowlists before implementation.

| Draft file owner | Concrete path to own after approval | Responsibility, excluding shared receiver policy |
| --- | --- | --- |
| Ability owner | `A/InteropAbility.ets`; `ohos/entry/src/main/module.json5` | Fixed receiver entrypoint and lifecycle forwarding. Keep existing EntryAbility/home skill. |
| Ability owner | `O/PythonReceiverWant.ets` | SDK-bound conversion of the original delivered Want into `ReceiverWantEnvelope`; no second request/session decoder. |
| Ability owner | `O/PythonReceiverPorts.ets` | Compose one host with the settled ports and fixed route. No eager port reads or replacement host per warm Want. |
| Platform owner | `O/PythonReceiverSdk.ets` | Installed self identity, clock/epoch, synchronous hash/capability access, actual grant bit and fixed reply transport. |
| Stage owner | `O/PythonReceiverStage.ets` | Receiver-owned project/archive/input storage and quiescent release. |
| Grant owner | `O/PythonReceiverGrants.ets` | Independent Studio-read-only export storage, metadata, recovery, revocation and deletion. |
| Python runtime owner | `O/PythonReceiverRuntime.ets` | Handle-first runtime preparation, finite input/options mapping, output publication join and stop/release. |
| Native/channel owner | `native/src/qfli_py_napi.cpp`; both `native/ohos/QfliPyNative.ets` and `ohos/entry/src/main/ets/plugins/QfliPyNative.ets` | Reviewed additive native seam and shared admission integration. No future NAPI name/signature is selected here. |
| Root/build owner | Proposed `tool/ci/stage_ohos_receiver.py`; `.github/workflows/app-ohos.yml` | If selected, stage verified R bytes into the hosted ETS compile graph without maintaining another editable receiver fork. |

`A/EntryAbility.ets` is an **existing coordination seam**, not a default edit:
root must approve any readiness/admission attachment there. No UI handler or
standalone behavior change is included in this allocation.

## 2. Current no-actions state versus later gated wiring

| Boundary | What exists at P | What must not be inferred |
| --- | --- | --- |
| Capability | `toolchain/capabilities.json:1`: OHOS `actions=[]`, `commands={}`, `delivery=none`, `nestedPath=false`, `presentation=receiver`. | Android descriptors or the presence of MicroPython do not enable OHOS run/analyze/compile. No Python preview/format/query/validate route is proposed. |
| Ability | `A/EntryAbility.ets:25-48` only configures the window/Flutter engine and native channel. It has no cold/warm/destroy receiver forwarding. `module.json5:14-34` exports only EntryAbility with the home skill. | A compiled `.ets` copy does not make negotiation or execution available; even the no-actions capability reply is not wired today. |
| Native channel | `QfliPyNative.ets:55-64,97,196-231,517-619` provides `qfli_py/native`, legacy `run` and local token sessions. | This is not the cross-app Want endpoint. Preserve this channel and the existing platform/account channels at `A/EntryAbility.ets:18-19,60-63,134-137`. |
| Compile graph | R is outside `ohos/entry/src/main/ets`; no app import roots it. C's fixture stages exact receiver bytes under `entry/src/main/ets/interop/shared/core` (`tool/interop/compile_receiver_arkts.sh:153-190`). | C's compile fixture does not prove Python can import a module-external ETS directory. Root must select/prove the app's hosted staging/import layout, not run Core's sync helper at the app root and create a second maintained copy. |
| Standalone policy | `A/EntryAbility.ets:21,60-63,134-137` preserves offline refusals; `module.json5:36-45` requests pasteboard only. | No browser preview, account/network permission or UI change follows from receiver integration. |

A later authorized **no-actions integration checkpoint** can prove fixed routing,
authenticated probes and execute refusal with the unchanged shipping profile.
Execute-path hosted cases must use explicitly synthetic fixture capabilities,
not edit that profile to make tests pass. A real negotiated execute device case
requires a separately authorized non-release candidate profile. This document
authorizes neither that candidate nor capability enablement.

## 3. Ingress and route map: do not wire the wrong Ability

The fixed values are already declared, not new choices:

- Python bundle `com.azurekiln.qfli.pyflow`: P
  `ohos/AppScope/app.json5:3`; C
  `interop/catalog/toolchain-products.generated.json:1`.
- Target Ability **`InteropAbility`**, not `EntryAbility`: C
  `lib/interop/interop_targets.dart:63-68`; N
  `ohos/entry/src/main/ets/interop/StudioInterop.ets:41-42,343-351`.
- Fixed reply destination `com.azurekiln.qflistudio`, Ability
  `InteropBridgeAbility`, action `action.system.qfli.interop.event`: C
  `lib/interop/interop_targets.dart:33-42`.
- The existing Next launcher sets request action
  `action.system.qfli.interop.request` and MIME `application/zip` at N
  `StudioInterop.ets:348-351`. These are **existing launcher values**, not proof
  its legacy payload already satisfies the delivered revision-1 decoder.

Adding only an interop skill to Python's EntryAbility would leave the declared
`InteropAbility` target absent. The draft allocation is a dedicated receiver
Ability with the fixed target name and reviewed request skill, preserving the
home Ability. Headless lifecycle, launch mode, process sharing, control/probe
skill matching and context lifetime still need decision Q1 below.

| Ingress/egress seam | Exact received endpoint and ordering | Missing Python work / mandatory negative assertion |
| --- | --- | --- |
| Cold delivered Want | `A/InteropAbility.ets` → `O/PythonReceiverWant.ets` → `host.onColdStart(envelope)` (`R/receiver_host.ets:25-33,82-101`). | Constructor/composition must not read identity/capabilities/grants. Forged or missing OS caller leaves all port-call counters, pending work and replies unchanged. |
| Warm delivered Want | Same converter/host instance → `onWarmWant` (`:33,82-149`). | Never assign a new pending Want, clear a stage, reset a deadline or replace the host before Core authenticates/adjudicates it. A second valid execute gets busy, not replacement. |
| Cancel Want | The normal cold/warm path already decodes `purpose=cancel`; `requestCancel` is an additional delivered entrypoint, not a second invocation (`:32-34,103-111`). | Forward once. Never pass Want token strings to native cancel. Wrong UID/token/sessionToken/generation leaves active native and input handles untouched. |
| Readiness | Call `onReady()` only when the settled runtime/admission/module prerequisites are usable (`:36-40`). | `registerQfliPyNativeChannel()` is void and starts unawaited self-check (`QfliPyNative.ets:517-518`). Registration/first frame is not proof of VM idleness. Repeated ready must not start twice. |
| Disposal | Keep one observed cleanup operation for `dispose()` (`R/receiver_host.ets:43-49,253-308`). | Do not terminate the context needed by stop/reply or free live native handles merely because a void lifecycle callback returned. No pause/switch-back-to-home means cancellation. An independent output grant survives receiver session disposal until its original expiry. |
| Reply | Core `capabilityReply` / `terminalReply` → `ports.replyToStudio(reply)` → fixed Studio Ability, with exact typed `reply.parameters` (`R/event_writer.ets:35-87`). | No route from `bridgeAction`, URI, artifact ID or any other received value. No JSONL/accepted/progress callback. Transport rejection is not successful delivery; Core makes one terminal attempt (`receiver_host.ets:294-305`). |

### Original Want values → declared receiver fields

| Original field | Existing Core mapping/check | Adapter obligation, not a new wire choice |
| --- | --- | --- |
| System `ohos.aafwk.param.callerBundleName`, `callerUid`, `callerToken` | `R/identity.ets:3-24`; host authenticates before any port call at `receiver_host.ets:82-89`. Exact Studio bundle; UID nonnegative, token positive; numeric or strict decimal-string values normalized to signed-int32. | Preserve the original system-injected trio, not lifecycle IPC identity, `callerBundle`, PID, native pointers or `want.bundleName`. See Q2/Q4 for selected SDK provenance/conversion. |
| Protocol/session/callback scalars | `R/request_codec.ets:54-76`: `qfli-interop/1`, fixed bridge action, exact expected bundle, 32-hex session ID, 64-hex protocol token, native safe-integer generation. | Preserve types and values. Do not stringify `generation` or confuse OS callerToken with protocol sessionToken. Legacy probe grammar remains separate. |
| Legacy request fields / purposes | `R/request_codec.ets:195-243`: closed keys, required fields, `timeoutMs` **string**, native `stdinPresent` **boolean**, revision **string** `1`; nonexecute purposes have empty files/input and no URI/argv/options. | Do not coerce a number timeout, strings `"false"`/`"true"`, absent fields or an empty URI into valid input. `probe` is an internal Core purpose, not a new Want `purpose` value. |
| `Want.uri`, `flags`, `type` | Envelope slots are declared at `R/types.ets:6-10`; execute URI/flags checks are `request_codec.ets:240-241`; actual read-bit check is a platform port. | Use the actual URI; never a `zipPath` or `payloadUri` **parameter**. Preserve MIME, but note the received codec does not inspect `type`: allowed MIME policy is Q5, not an already implemented guard. |
| Native `parameters` map | Portable map permits scalar/scalar-array values (`R/types.ets:2-5`); decoder rejects every key outside `request_codec.ets:195-198`. | A cast from native `Record<string,Object>` is not validation. Never whitelist-copy protocol keys and silently erase unknowns. Metadata projection remains Q4; no proposed projection is adopted here. |

**Two pinned caller incompatibilities remain external decisions, not receiver
workarounds.** N's legacy `StudioInterop.ets:331-341,443-454` sends numeric
`timeoutMs`, a `payloadUri` parameter and no required `files/filesDigest`; its
probe also selects `language=java`. Core requires the received shapes above and
Python's language. Next owns the revision-1 caller mapping; Python must not
coerce these values or weaken the closed decoder to accept the legacy launcher.
Also, inline `files` is still required by R: a maximum-size single file encodes
to 349528 base64 bytes before JSON/Want overhead. C's
`.trellis/tasks/12-03-cross-app-toolchains/research/ohos-want-transport-proposal.md:8-18,24-32`
records the 100/200 KB documentation conflict and an **unadopted** proposal.
Neither that proposal nor this map changes revision, budgets or transport. Q4/Q9
must be resolved before claiming full-range platform interoperability.

## 4. Complete top-level port map

All ports below are **missing in Python**; existing adjacent code is evidence of
a seam, not an implementation. Q identifiers point to the exact SDK/owner
question in §9. Assertions are mandatory for the later owner, not passing tests.

| Required port, existing declaration | Concrete draft owner / current seam | Lifetime/call ordering | SDK decision | Mandatory negative/cleanup assertion |
| --- | --- | --- | --- | --- |
| `receiverBundle` (`R/types.ets:223`) | `O/PythonReceiverPorts.ets`; bundle already declared in AppScope. | Fixed for host lifetime; installed self identity must equal it. | Q1/Q2: target and actual self identity. | A request-supplied different expected bundle cannot create stage, cancel work or choose a callback. |
| `studioBridgeAction` (`:224-225`) | `O/PythonReceiverPorts.ets`; use C's declared Studio action, not a fixture value. | Fixed before ingress; Core compares, never adopts, the received bridgeAction. | Q1/Q10: fixed destination/skill and transport. | Arbitrary action/destination is silent when correlation fails; no outgoing Ability launch. |
| `clock.now` (`:174-175,226`) | `O/PythonReceiverSdk.ets`; no receiver monotonic clock exists. | Nonnegative safe integer milliseconds; same domain for admission, runtime deadline and grant expiry; no await. | Q3: monotonic source and units. | A delayed timer cannot allow late materialize/start/publish; wall-clock changes do not renew a lease. |
| `clock.epoch` (`:176`) | Same file; no boot-epoch receipt exists. | Stable across process restart within the same monotonic epoch, different after reboot; unavailable is null, not invented. | Q3: restart-comparable epoch authority. | Null/changed epoch expires recovered grants; never assign a fresh 15 minutes. |
| `clock.schedule` (`:177-178`) | Same file; local channel uses timers but not this port. | Asynchronous callback; cancellation function idempotently prevents its own outstanding callback. Core owns session/grant scheduling. | Q3: suspension/lifecycle guarantees. | Callback cannot run inline before timer ownership is stored; duplicate cancel causes no duplicate cleanup. |
| `sha256(bytes): string` (`:227`) | Same file; stored manifest hashes and Android helpers are not an ETS implementation. | Synchronous exact-byte lowercase 64-hex hash, used before dispatch and during grant validation. | Q3: synchronous primitive/utility; no async cast. | Changed ZIP/file/capability bytes cannot keep a previous digest; no text encoding or trailing-LF normalization. |
| `readOwnIdentity(control?)` (`:228-230`) | Same file; AppScope's version is not installed metadata. | Bounded on handshake/rejection/final even **without** control; with control settle only after lookup quiesces. Core validates and rechecks negotiation before staging (`receiver_host.ets:113-118,167-177,355-367`). | Q2: installed bundle/version/UID/access token API. | Wrong bundle, token zero/overflow, malformed version or a changed identity cannot inherit negotiation. Stop while lookup waits produces no late stage allocation. |
| `readCapabilities(): string` (`:231`) | Same file plus root's resource staging. Proposed generated resource: `ohos/entry/src/main/resources/rawfile/qfli-toolchain-capabilities.json`; absent today. | Return the complete immutable dual-platform document synchronously; Core projects OHOS and hashes canonical bytes (`R/capability_codec.ets:153-184`). No Android-only object, dynamic action promotion or port read before authentication. | Q3/Q8: synchronous resource availability and exact generated resource binding. | Current no-actions profile rejects execute before any URI copy/VM call. Missing/corrupt resource never becomes optimistic run support. |
| `hasInputReadGrant(flags)` (`:232-233`) | Same file; P imports no receiver grant constant. N `StudioInterop.ets:351` names `wantConstant.Flags.FLAG_AUTH_READ_URI_PERMISSION`. | Inspect selected SDK's bit only after Core authenticated/decoded execute and before admission (`receiver_host.ets:90-100`). | Q5: exact declaration/value and ordinary-app semantics. | Missing bit refuses before createStage; a set bit with inaccessible URI still fails at the actual open. Never use the test fixture's numeric `1`. |
| `createStage(binding, control)` (`:234-236`) | `O/PythonReceiverStage.ets`; picker can open URIs, but is not bounded receiver staging. | Core has reserved its slot and read identity first. Return a fresh stage with identical full binding, or clean all partial allocations **before rejecting**. | Q6 plus Q11 admission. | Cancellation/rejection cannot orphan a random directory, input grant or FD. No subsequent materialize/submit after the await. |
| `startRuntime(request, context)` (`:237-239`) | `O/PythonReceiverRuntime.ets`; current NAPI calls legacy C only. | Return a synchronous stop handle **before** asynchronous prepare/native launch. Later continuations recheck stop/deadline. See §6. | Q7/Q11; NAPI owner decisions remain external. | Calling publish inside startRuntime rejects; stop in the caller's synchronous turn prevents later native side effects. |
| `replyToStudio(reply)` (`:240-241`) | `O/PythonReceiverSdk.ets`; EntryAbility already uses `abilityContext.startAbility` for a different, offline-refused URL path (`A/EntryAbility.ets:87-99`). | Launch fixed Studio bundle/Ability/action with Core's scalar/array types unchanged; await actual transport result. It must not depend on a freed receiver context. | Q10: SDK call/route lifetime; Q12 for artifact read access. | A reply failure makes one failed attempt, not a second final or success receipt. URI strings embedded in JSON alone do not grant Studio access. |
| `grants` (`:242`, members `:213-220`) | `O/PythonReceiverGrants.ets`; no receiver export/recovery store exists. | Independent of stage/VM; exact sub-port order is §7. | Q3/Q6/Q12. | Disposing execution neither deletes live grant bytes nor keeps VM admission for the TTL. |

### App-wide admission is a real interface gap, not another mutex

Core's `ReceiverSessionRegistry` excludes only receiver sessions
(`R/session_registry.ets:58-97`). `onReady()` is one-way, not an idle/busy switch
(`receiver_host.ets:36-40`). Python's Dart gate is isolate-local
(`lib/python_runtime_activity.dart:4-31`), the ArkTS registry accepts multiple
queued IDs (`QfliPyNative.ets:247-294,577-593`), and the C mutex serializes callers
(`native/src/qfli_py_bridge.c:490-495`). The debugger uses a direct FFI backend
(`lib/python_debugger.dart:62-63`; `lib/python_debugger_ffi.dart:38-60`).

Consequently, readiness once, a receiver-only map, or locking only NAPI does not
prove one app-wide session. There is **no declared `ReceiverPorts` busy/admission
hook**. Throwing from createStage/startRuntime becomes receiver-error cleanup,
not the correlated `toolchain_unavailable`/`reason=busy` branch
(`receiver_host.ets:127-139,160-162,311-330`). Q11 must settle the coordination
point and its busy-result mapping with Core/native/root, including pending and
stopping work, before implementation. Do not invent a port, exception sentinel,
new wire field, or UI behavior in this map to conceal that gap.

## 5. Project-stage ports: exact storage and quiescence handoff

Core's actual sequence is identity → createStage → readArchive → independent
inventory check → materialize **request.files** → prepareInput → startRuntime
(`R/receiver_host.ets:166-231`). All five asynchronous preparation operations
share one `ReceiverPreparationControl` (`R/types.ets:106-113,148-162`).
Core checks liveness after each await; the platform must also stop its own I/O.

| Required stage member | Current implementation / draft file | Lifetime and required mapping | SDK question | Mandatory negative/cleanup assertion |
| --- | --- | --- | --- | --- |
| `binding`, `projectRoot`, `fresh` (`R/types.ets:149-151`) | Missing; `O/PythonReceiverStage.ets`. Self-check cache is unrelated (`QfliPyNative.ets:330-347`). | Allocate under receiver-owned storage using SDK context and random ownership, not session strings as arbitrary paths. Return the full Core binding and fresh canonical project subroot, never a shared parent containing module/output/grant roots. Core's root check is lexical (`request_codec.ets:44-51`), not proof of filesystem ownership. | Q6: owned cache root, randomness, canonical/no-link checks. | Reused root, foreign/link parent or forged binding fails before archive materialization. Only the newly allocated owned tree is eligible for cleanup. |
| `readArchive(uri, flags, control)` (`:152-156`) | Missing; same file. `A/PickerBridge.ets:49-52` allocates stat-sized buffers and is not reusable as this port. | Actually open the granted URI, copy into the random owned stage and inspect without extracting. Return bounded bytes and actual entry kinds; cap reads/decompression before allocation, not only after building the array. Core then enforces ≤64 entries, regular-only, valid paths, duplicates, ≤262144 decoded bytes and exact request-file length/hash/set equality (`receiver_host.ets:186-200`). | Q5/Q6: URI open/grant release, bounded ZIP inventory/decompression and compressed-input limit. | Reject traversal, links, directories/other kinds, duplicate/prefix entries, digest/length/set drift and decompression excess before project writes. Do not relabel links as regular or hide invalid entries. Stop waits for copy/inflate/open cleanup, not Promise.race. |
| `materialize(files, control)` (`:157`) | Missing; same file. | Write only the Core-validated `session.request.files`, byte-for-byte, beneath projectRoot after ZIP comparison. Ensure no linked ancestor/target and wait for all writes/close operations. Do not extract ZIP directly into the project or decode/re-encode source. | Q6: exclusive/no-follow regular creation and safe parent traversal. | Partial write/space failure/cancel leaves no out-of-root file and no worker. Return/reject only after writers quiesce; release owns partial in-root data. |
| `prepareInput(input, control)` (`:158-159`) | Missing; same file. | Own the finite snapshot described below. For later approved Python descriptors, run maps to request-only and compile/analyze to none; those OHOS descriptors do not exist today. No inherited stdin, project `input.txt` fallback or project overlay for these Python policies. | Q6/Q7: byte snapshot ownership through native completion, not a new stdin API. | False+empty and true+empty both reach EOF without fallback; retain the distinct boolean. Stop during prepare cannot let a delayed continuation launch native work. |
| `release(): Promise<boolean>` (`:160-162`) | Missing; same file. Existing picker only closes its one FD. | Idempotent **uncancelled** cleanup of input grant/handles, finite input, archive/project and complete stage-owned temporary data. Settle true only after cleanup; Core calls it only after runtime stopped **and** resources released (`receiver_host.ets:274-307`). | Q5/Q6: grant-release versus FD-close semantics and owned-tree removal. | A close/unlink/release failure returns false/rejects, retains busy/unconfirmed state and cannot delete an independent grant/module root. Retry must not double-close or act on a reused FD. |

### Finite input mapping — declared facts, not adopted descriptors

`R/request_codec.ets:205-208,224-243` already requires finite, no-NUL UTF-8 stdin
≤4096 bytes, boolean presence, and action-valid policy. Core makes a fresh byte
copy with `eof=true` at `receiver_host.ets:206-217`; it synthesizes **no** missing
policy. Its general Lua/project-file fallback fields do not assign Python a
fallback. Python's existing Android descriptors declare request-only run and
none for analyze/compile (`toolchain/capabilities.json:1`); applying those to a
future OHOS profile remains a separately gated owner decision.

For an approved request-only Python run, map `context.input.bytes` to declared
C `stdin_data/stdin_size`, including zero bytes; preserve `stdinPresent` in the
adapter session, not a C field that does not exist. For approved none-policy
analysis/compile, reject explicit input via Core rather than read `input.txt`.
Do not call `PythonProgramRunner`: it reads project input and bundled modules,
writes sibling compilation output, and splits output for display
(`lib/python_runner.dart:80-108,313-355,679-714`). Its encoding guessing and CR/
newline display transformations are not receiver byte semantics.

## 6. Runtime dispatch, publication and stop-handle map

Current NAPI exposes only legacy `run/createCancel/cancel/freeCancel/version`
(`native/src/qfli_py_napi.cpp:459-472`). It copies strings, rejects NUL, and
calls `qfli_py_execute`, not the options entry (`:42-69,170-203,250-306`). The
options **C declaration and implementation already exist**, but no reviewed
additive NAPI call is declared. Use [NAPI adoption preparation](napi-adoption-preparation.md)
and the native owner's lifetime matrix for that seam; do not invent its name.

| Core field/operation → existing C field or operation | Concrete missing owner and lifetime order | Mandatory assertion / owner decision |
| --- | --- | --- |
| `context.projectRoot`; `request.entry` → `project_dir`; confined absolute `entry_file` | `O/PythonReceiverRuntime.ets`. Keep stage alive through actual worker completion. Entry is rooted only in validated project; `entry_file` supplies argv[0]/`__file__`. | No Studio-private path or URI cast; do not widen project root to let legacy artifactOutput reach a sibling output root. Q6/Q7. |
| Selected entry bytes → `source/source_size`, or pinned `.mpy` FD → `bytecode_fd` | Same file plus native seam. Exactly one input form; for FD input use NULL source/zero size and no pathname fallback. Both unused FDs start at **-1** (`native/src/qfli_py_bridge.h:101-140`). | Bytecode rename/replacement cannot change the opened object; no reopen/seek/early close. Malformed/incompatible `.mpy` fails and cleans up. Q6/Q7. |
| `request.argv` → `argv/argv_count`; verified module lease → `leased_module_root` | Same file. Keep ordered/empty/UTF-8 args and a separately inventoried, receiver-owned module root through completion. Existing module assets are `assets/python_stdlib/manifest.json`; `lib/python_packages.dart:121-171` instead installs under project and is not this lease. | C's entry/project/lib/module precedence remains (`qfli_py_bridge.c:194-255`); no shell string, shared self-check root or unverified Flutter-asset pathname. Q7/Q8. |
| Compile output → fresh regular `artifact_fd/artifact_byte_limit` | Same file; independent session output subroot, not project. C writes only at current offset and never seeks/truncates/closes borrowed FD (`qfli_py_file.c:148-179`). | Enforce ≤32 MiB aggregate artifact policy; no partial/stale file publication, including zero-budget and syntax failure. Final native completion precedes close/read/hash. Q6/Q7/Q12. |
| Raw stdout/stderr callbacks + returned setup diagnostic → `ReceiverRuntimeOutcome.text/outputTruncated` | Same file/native owner. Bounded worker capture, then reviewed single-text projection on the owner thread; Core final bounds at 4096 UTF-8 bytes (`R/event_writer.ets:12-33,65-87`). | Preserve real output/newlines within the reviewed budget; mark truncation. No worker ArkTS/NAPI call, guessed unlimited capture, dropped pre-VM error, or duplicate diagnostic. Projection/invalid-byte policy is native decision D4, not a new wire stream schema. Q7. |
| `startRuntime` → synchronous `ReceiverRuntimeHandle` (`R/types.ets:131-134,237-239`) | Same file. Return handle first; defer all async module/output/native preparation to a later continuation. Private stop latch fences every runtime-prepare await and deadline. The execution context has a deadline, **not** the preparation control/onStop port. | An `async startRuntime` or native call before returning handle violates the contract. Cancel before submit frees never-submitted resources once, without awaiting a native Promise that was never created. Q7/Q11. |
| `handle.completion` (`:133`) | Same file. Settle after actual native outcome and any required artifact publication join; do not settle compile success while publication is still in flight. | Ordinary exit 7/124/130 is not reclassified from number or stderr text. Rejection/malformed native output is not success. Core's latched stop reason owns terminal cancel/timeout (`receiver_host.ets:311-330`). Q7. |
| `handle.stopAndRelease(reason)` → native token signal, actual completion join, local resource finalizer (`:134`) | Same file with one native token/FD owner. On completed work do not signal freed tokens. On active work signal once/idempotently, then await actual completion and release owned FDs/module lease/output/preparation resources. Return stopped/released facts separately. | `cancelRun()` true only means requested (`QfliPyNative.ets:271-281`); it cannot set either fact. Blocking I/O/no worker completion retains resources and admission. Repeated/late stop cannot affect another generation. Q7/Q11. |
| `context.publishArtifacts(files)` (`:170-172`) | Runtime file builds typed bytes; `O/PythonReceiverGrants.ets` owns copied export bytes. Call only **after** startRuntime has returned and after compile worker is quiescent. Await it before resolving successful compile completion. | Core rejects inside-start, stale/mismatched binding, concurrent/second grant and unadvertised output type (`receiver_host.ets:51-73,224-229`). Stop during publication joins its cleanup; never produce a successful path-only compile. Q12. |

### Narrow action dispatch, only after its own gate

| Future gated action | Existing native branch to map | Output/negative assertion |
| --- | --- | --- |
| `run`, `.py` or compatible `.mpy` | `compile_only=0`; selected source or pinned bytecode FD. | No artifact implied. Finite EOF/argv survive. A successful direct native run is not proof of negotiated cross-app availability. |
| `analyze`, `analysisLevel=syntax`, `.py` | `compile_only=1`, `artifact_fd=-1`. | No source/import side effect. Payload-free analyze is still probe, never syntax work. |
| `compile`, `.py` | `compile_only=1`, fresh bounded output FD. | Await typed `micropython-bytecode` grant before successful completion. C compiles without `mp_call_function_0` (`native/src/qfli_py_bridge.c:323-356`). |

The existing Android driver emits `{id:"program",path:"program.mpy",
type:"micropython-bytecode",abi:"none",runMode:"vm"}` with actual size/hash
(`native/toolchain/driver.cpp:192-193`). Those are **existing Android values**,
not a frozen OHOS artifact ID/path decision. Reusing them is a reviewable Q12
choice; actual MicroPython bytes, compatibility, size/hash and VM mode must
remain truthful. Core requires a program-type output for compile
(`R/receiver_host.ets:335-345`). A diagnostics-only grant does not satisfy it.

## 7. Output-grant sub-ports: storage is not the execution lease

`R/types.ets:196-220` declares the existing record and five ports. Core validates
individual bytes/descriptors before create, but trusts the platform to actually
create readable export bytes and the returned container size/hash. It does not
implement OS grants, encode an export container or hash that returned container
itself (`R/payload_grants.ets:30-61,99-137`). All five implementations are missing.

| Required grant port → draft `O/PythonReceiverGrants.ets` work | Exact ordering/lifetime | SDK authority needed | Mandatory negative/cleanup assertion |
| --- | --- | --- | --- |
| `create(binding, files, createdAtMs, expiresAtMs)` | Copy into fresh **grant-owned** storage. Return id/URI/size/hash only when the selected export representation is complete and the bound Studio has the settled read access. No reference to mutable request arrays, runtime output FD or stage. Core's expiry is already fixed before the create call (`payload_grants.ets:33-38`). | Q6/Q12: export container, URI permission creation, scope, uniqueness and access enforcement. | Partial create rejection must clean itself: Core has no returned record to revoke. Slow creation cannot reset TTL. ID collision cleanup cannot revoke/delete an earlier grant that shares the string ID. Hash actual exported bytes, not files[0] or the descriptor JSON. |
| `persist(record)` | Durably save the existing record's binding, descriptor inventory, URI ownership and original created/expires/epoch values before publish resolves; exact internal storage format is an owner choice. On failure Core awaits revoke→delete (`:54-63`). | Q6/Q12: atomic persistence, integrity/path validation and process-loss window. | Persistence failure cannot yield success/leave readable untracked output. Cleanup settles before rejection; crash between allocation and persistence needs bounded owned-orphan recovery. |
| `recover()` | Read only the receiver's grant metadata; validate owned locators/records and bound bytes before serving. Core keeps the original deadline for same-epoch live records and expires invalid/old-epoch records (`:79-96,126-145`). | Q3/Q6/Q12: epoch continuity, metadata/locator safety, export reopen semantics. | Restart never recreates/renews grants or accepts caller paths. Invalid metadata must not direct revoke/delete at unrelated project data. Unrecoverable deadline means expire. |
| `revoke(record)` | Remove Studio's read access **before** deleting owned bytes. Core serializes cleanup/retries (`:162-172`). | Q12: actual ordinary-app revocation, suspended/dead-process expiry and reader behavior. | Revocation failure must prevent delete. Retrying cannot revoke another session/UID/URI. A grant flag or returning from a timer is not evidence of revoked access. |
| `deleteOwnedData(record)` | Only after revoke succeeds; remove only that grant's backing bytes/metadata and finish I/O before resolve. No runtime/module/project root dependency. | Q6/Q12: verified owned-tree deletion, metadata removal and crash reconciliation. | Delete failure is retryable without repeated destructive action; no broad cache wipe. No natural completion/dispose deletes an unexpired grant while Studio is copying it. |

The TTL is exactly **900000 ms**, with no renew/release Want request
(`R/payload_grants.ets:7,33-37`; N design §12, `:1435-1447`). Session disposal
intentionally retains live output (`R/receiver_host.ets:43-49`). Recovery is
lazy on publish/sweep, not performed by the host constructor or onReady
(`receiver_host.ets:25-29,36-40,76`; `payload_grants.ets:30-32,72-85`).
The platform must provide a bounded legitimate recovery/sweep/serve lifecycle
without invoking grant I/O as a side effect of a forged Want. An in-process timer
alone does not prove expiry enforcement after suspension/process death: Q12.
Do not add a release-purpose handler to solve it.

## 8. Lifetime transcript and mandatory race assertions

This is the required dependency ordering for the missing adapter, not a proposed
new state enum. Core enforces the host-side portions; platform/native owners must
prove their I/O portions. Count closes/frees only for owned resources.

1. **Before authentication:** construct host/immutable routing only. No port read,
   URI access, grant sweep, busy replacement, VM work or callback on untrusted input.
2. **After authenticated decode/negotiation:** Core admits one pending slot and
   schedules the original deadline (`receiver_host.ets:120-147`). App-wide admission
   is Q11; do not call this slot an app-wide lease before that decision.
3. **Before each preparation await:** retain control/subscription and all acquired
   resources. On stop, cease work and join actual I/O. On createStage rejection,
   clean partial allocations yourself; after stage return, Core owns its release.
4. **Before native submission:** return/store the runtime handle, latch stop,
   retain module lease/copies/token/FDs, then recheck deadline/stop after each await.
   A stopped prepare never submits later.
5. **While queued/running:** signal cancellation only. Keep all native borrows
   alive through real worker completion, including C unwind and NAPI cleanup.
6. **After successful compile worker completion:** finish writer ownership →
   validate/read/hash exact fresh bytes → await independent grant create/persist →
   settle runtime outcome. A cancelled publication expires its newly created grant
   instead of attaching it to stale work (`receiver_host.ets:64-72`). No grant keeps
   the module/native/stage lease.
7. **Core finalization:** wait preparation → `stopAndRelease` → only if both true,
   `stage.release` → one terminal attempt → release receiver slot only if all three
   cleanup facts are true (`receiver_host.ets:274-308`). Stage release false means
   `transport_failed/stop_unconfirmed`, not a successful result with a warning.
8. **Unconfirmed stop:** retain stage/slot/borrows. Core can retry cleanup on a later
   completion but never send a second terminal (`:294-308`). An uncooperative
   preparation can keep disposal pending; a wrapper Future timeout proves no stop.
9. **Output expiry/restart:** revoke → delete independent grant bytes, once per owned
   object with retry. Preserve original epoch/deadline. Do not retain runtime
   admission for 15 minutes or reset expiry when the Ability is recreated.

Mandatory disjoint cases for the receiver owner (the NAPI matrix owns deeper
native allocation tests):

| Case | Precise assertion at this boundary |
| --- | --- |
| Cold/warm forged identity or callback route | Zero identity/capability/hash/grant/stage/runtime/reply port calls; legitimate pending/running binding remains unchanged. |
| Authenticated malformed scalars/unknown keys, including extra OS metadata | No coercion or silent key dropping. Correlated rejection only after original identity/correlation; zero stage/VM work. Projection/representation policy must be frozen first (Q4). |
| Valid second execute, same/new generation; local VM occupied | Receiver busy never replaces work. Test app-wide local/startup/FFI collision separately after Q11, including its exact busy result, not generic throw. |
| Stop/timeout held at identity/create/read/materialize/input | Notify the same control; no final/stage release while I/O still touches storage. After quiescence, zero downstream calls and owned-resource baseline restored. Create failure cleans allocations without a returned stage. |
| Bad ZIP, oversize, no real URI access, unexpected MIME | No project writes/native launch; all copied ZIP/FD/grant resources released. MIME assertion must use the approved Q5 policy, not invent one in Core. |
| Stop held after handle return but before submit | Never-submitted token/FD/module/output owners release once; no sentinel file/VM call; late continuation remains fenced. |
| Natural exit versus cancellation/timeout, late completion | Preserve true ordinary exit/output; Core's first latched cause governs final. Signal is not stop. One final, retained slot/stage on unconfirmed cleanup, then safe later cleanup with no final replay. |
| Compile success/failure/publication race | No source side effect; no reused artifact after failure; successful compile waits grant publication. Early/concurrent/stale publish fails; partial create and persist rejection leave no readable orphan. |
| Final callback transport failure | Exactly one terminal attempt, no successful-delivery assertion and no resend under a new identity. Confirmed local cleanup stays separate from Studio receiving the final. |
| TTL/recovery/cleanup fault | Test 899999/900000/900001 ms; same epoch restart, changed/null epoch, corrupt metadata, revoke failure then retry, delete failure then retry, create collision. No TTL extension, unrelated deletion, runtime lease retention or importer access after expiry. |

## 9. Open decisions: exact question and required authority

No absent SDK function is named as an implementation here. A known symbol from
another pinned source is labelled as evidence only. Each row blocks the mapped
ports; hosted compilation alone cannot answer runtime provenance/lifetime.

| ID / accountable owner | Exact question to settle before implementation/admission | Required authority/evidence |
| --- | --- | --- |
| Q1 — root + OHOS Ability owner + Next | Confirm dedicated `InteropAbility`, fixed request skill, launch mode and same-process host ownership. How do cold/warm probe/execute/cancel enter once, and who keeps a usable context through dispose/reply without a second Flutter engine? | C `interop_targets.dart:33-42,63-68`; N `StudioInterop.ets:343-351,455-458`; P `module.json5:14-34`. Selected API-26 UIAbility/FlutterAbility lifecycle declarations and hosted app compile; device cold/warm skill/instance/context evidence. Do not fix this by renaming the catalog or wiring only EntryAbility. |
| Q2 — OHOS SDK reviewer + Core/Next identity owners | Which ordinary-app self-metadata call yields installed bundle/versionCode/UID/access-token values with the exact Core ranges, and how do these match the OS-injected callback identity on API 18..26? Which operations have bounded completion/cancel behavior? | P `ohos/build-profile.json5:7-9` targets 26.0.0 with compatible 5.1.0(18); `app-ohos.yml:69-70` selects tools 26.0.0.821/API26. C research `ohos-want-projection-review.md:151-167` records packaged declarations for `getBundleInfoForSelf`, BundleInfo and ApplicationInfo, **not execution or token equality**. Require the selected runner SDK declaration/hash receipt, actual self lookup and delivered identity comparison; no privileged query or lifecycle IPC fallback. |
| Q3 — platform owner + hosted SDK reviewer | What supplies synchronous monotonic milliseconds, restart-comparable epoch, asynchronous cancellable scheduling and synchronous byte SHA-256? How is the synchronous full capability string made available without optimistic fallback? | `R/types.ets:174-178,226-231`; selected API26 declarations or reviewed synchronous source utility plus compile/behavior evidence. Prove suspend/delayed callback, clock rollback, restart and digest vectors. No guessed system-time/crypto API names or Promise casts. |
| Q4 — Core + Next + platform boundary owner | What **exact installed SDK/route-bound** native metadata projection and unsupported-value rejection path is approved? Raw Want can carry callerPid/other metadata that the closed receiver rejects. Preserve identity before projection; who produces correlated refusal when a raw value cannot fit the portable map? | C `request_codec.ets:195-198`, `types.ets:2-10`; C research `ohos-want-projection-review.md:34-44,91-122,162-167` is explicitly unadopted. Require owner approval and exact cold/warm raw key/type receipts for the chosen route. Do not copy the proposal as adopted, drop all `ohos.*`, auto-detect a PID profile, or edit shared bytes here. |
| Q5 — stage owner + OHOS SDK reviewer + Next | Which selected SDK declaration/semantics provide the real input read-grant bit, actual URI open and eventual grant release? Is MIME enforcement required at this boundary, and which exact values are accepted? How are inaccessible/revoked grants reported? | N names `wantConstant.Flags.FLAG_AUTH_READ_URI_PERMISSION` and `application/zip` (`StudioInterop.ets:349-351`); P picker proves only generic fs open/close (`PickerBridge.ets:49-56`). Require API26 declarations, ordinary-app permission/close/release semantics and real two-app access/denial. R does not enforce MIME today. |
| Q6 — stage/grant owner + SDK/native reviewer | Which safe owned-root/random allocation, no-follow regular open/traversal, FD transfer, bounded ZIP inventory/decompression, partial-I/O cancellation and owned deletion mechanisms are available? Select an explicit compressed ZIP cap; 256 KiB is the **decoded** cap, not an archive allocation allowance. | `R/types.ets:148-162,213-220`; P native borrowed-FD declaration `qfli_py_bridge.h:101-140`. Selected SDK/native declarations and bounded implementation review; hosted traversal/link/space/short-read/cancel cases, then device URI/FD ownership. No stat-sized allocation or unsafe unzip substitute. |
| Q7 — Python native + runtime owners | Settle additive NAPI shape, copied byte/argv storage, token/FD ownership, bounded ordered-text projection, pre-VM diagnostics, runtime outcome mapping and environment drain. How does stop fence runtime-prepare work after the synchronous handle returns? | Existing C options and Core handle types only. Decisions D1-D6 and tests L01-L14 in `napi-lifetime-review-matrix.md` remain draft. Require reviewed interfaces, real hosted NAPI+VM cases, target SDK compilation and device native stop/drain. No public NAPI name is allocated by this map. |
| Q8 — root/build + module/runtime owner | Choose exact verified ETS compile placement and full capability resource path/reader. How are the inventoried shipped stdlib bytes materialized as a separate versioned OHOS module lease without project writes, and what signals readiness after startup self-check? | C `compile_receiver_arkts.sh:153-190`; P `interop/shared/core/SOURCE.md:46-73`, `pubspec.yaml:49`, `assets/python_stdlib/manifest.json`, `lib/python_packages.dart:121-171`, `QfliPyNative.ets:517-518`. Require same-source byte/provenance/resource checks and hosted HAP compile. Root must preserve the canonical no-actions document and authorize any packaging/import glue. |
| Q9 — Next contract/caller owner + root | Supply revision-1 caller mapping and a reviewed resolution of full-range Want parcel feasibility. What exact total-envelope budget/route is supported on the selected SDK? | N design `:1344-1375,1409-1427`; N legacy launcher mismatch in §3; C's transport proposal is not adoption. Need immutable owner decision and actual delivery evidence. No revision-2 fields, silent input reduction, truncation or Core coercion is authorized. |
| Q10 — Ability/transport owner + Next | Confirm fixed Studio bundle/Ability/action and exact `replyToStudio` Want serialization, send failure and context lifetime. How is a reply with artifacts actually read-granted while preserving the closed reply fields? | C `interop_targets.dart:33-42`; R `event_writer.ets:35-95`; selected SDK startAbility declarations and real Studio-side authenticated callback evidence. The Core fixture's callback route is not a product value. |
| Q11 — Core + Python native/runtime + root | Where is app-wide admission reserved/released across receiver pending/preparing/running/stopping, local run/compile/analyze/debug and startup self-check? How does an occupied **local** VM yield the specified correlated busy result using an approved coordination interface? | §4's exact registry/gate/mutex evidence; `R/types.ets:222-242` has no such hook. Require reviewed immutable coordination design and disjoint source allowlists before changes. No receiver-only flag, C queue, readiness delay or generic error can stand in for this answer. |
| Q12 — grant/platform owner + Core/Next + SDK reviewer | Select export container bytes and truthful aggregate size/hash, artifact ID/path, actual Studio-read-only URI creation/revocation/serving mechanism and required manifest declarations. How does expiry remain enforceable while receiver process is suspended/dead? How are persistent records/orphans safely recovered? | R grant records/ports and `payload_grants.ets:30-61,126-172`; N design `:1429-1447`. Core bounds returned container size too (≤33554432); archive overhead is not a reason to enlarge it. Require exact selected SDK declarations/permission constraints, representation agreed with Studio importer, hosted failure/recovery cases and real two-app access/expiry proof. Returning a URI/hash or embedding a URI in reply JSON supplies none of that authority. |

The C research paths in Q2/Q4/Q9 are under
`.trellis/tasks/12-03-cross-app-toolchains/research/` at **C**, not the sibling's
moving task directory. Their proposals/declaration receipts do not change N's
frozen wire contract or establish a matched SDK/device runtime.

## 10. Minimal disjoint implementation sequence after adoption

This is an execution order for implementation owners **after** explicit root
adoption and the applicable decisions above. It does not authorize the edits.

1. **Root/interface checkpoint:** record the adoption notice and approved SDK,
   route, caller/projection/transport, app-wide admission and native/grant
   interfaces. Retain exact R bytes/provenance. Resolve Q11 before presenting
   generic runtime failure as busy; resolve Q4/Q9 before claiming a real caller
   can exercise the complete supported input range.
2. **Platform/storage slice:** platform, stage and grant owners implement only
   their allocated `PythonReceiverSdk/Stage/Grants.ets` files and matching hosted
   fixtures. Root/build owner owns the proposed staging helper/workflow and
   resource glue. Prove every port's quiescence/recovery/partial-failure contract
   before connecting real execution; do not modify R or the capability source.
3. **Native/runtime slice:** native owner owns NAPI and the two byte-identical
   channel copies; runtime owner owns `PythonReceiverRuntime.ets`. Implement only
   the separately reviewed additive path and admission coordination. Prove
   handle-first/no-late-submit, real VM options, publication-before-completion
   and stop/resource joins. No receiver code duplicates C VM or Core policy.
4. **Ability composition slice:** Ability owner owns Want conversion, ports
   composition, `InteropAbility.ets` and manifest wiring. Any EntryAbility
   readiness attachment needs a separate explicit allowlist. Preserve window,
   Flutter/plugin setup, home skill, offline refusals and existing channels.
   First shipping-profile checkpoint remains no-actions/probe/refusal only.
5. **Integrated acceptance slice:** test owner adds focused real-port/adapter
   cases; root owns PR/Git/hosted workflow changes and exact-head validation.
   Use the acceptance rows below. Device/signing and any later action enablement
   need their own authorization/evidence. This preparation selects no new pin,
   capability revision or public signature.

## 11. Hosted versus device acceptance matrix

Every integration row is **open**. Existing test source is a reusable pattern,
not new passing evidence. Core component run `47254204593` and Core-acceptance
consumer run `47254204633` are historical accepted evidence recorded in
[Core source delivery](core-source-delivery-receipt.md); neither covers Python's
missing Ability/runtime integration or installed-device acceptance. No run was
dispatched or repolled for this document.

| Concern | GitHub-hosted acceptance to require | Supported-device acceptance to require separately |
| --- | --- | --- |
| Exact receiver/compile/resource graph | Verify R provenance and every compiled staged byte; compile real Ability/ports/native against selected SDK; assert full dual-profile resource identity. Existing P anchors: `verify_core_receiver.py:15-33`, `app-check.yml:13,33,128`; app OHOS build `app-ohos.yml:243-286`. | Installed receiver package identity/version/ABI/native module actually matches the approved source/package; declare exact SDK/API/device. A copied Core fixture cannot satisfy this. |
| Cold/warm route, metadata, identity and fixed reply | Test the actual converter/composition with SDK-shaped doubles: missing/forged trio, strict types/unknowns, fixed target/action, unchanged pending binding. C pattern `tool/interop/tests/receiver/host.test.ts:208-247`. | Real ordinary Studio-UID start on cold/warm receiver, selected key/type/provenance profile, self/callback identity equality, exported skill routing and authenticated Studio final. No shell launch or caller-supplied map substitute. |
| Current no-actions and caller compatibility | Empty OHOS actions never copy/open input or call VM; legacy analyze remains probe. Test pinned legacy caller mismatch as refusal, not success. Positive candidate tests inject only separately approved synthetic descriptors. | Unchanged shipping profile negotiates no actions once route is authorized. Actual execute negotiation requires separately authorized candidate/caller, not this draft. |
| Deadlines/admission and quiescent preparation | Hold each real adapter I/O boundary; stop/timeout then resume and assert no next-stage/start, no early delete, one cleanup and truthful busy. C patterns `host.test.ts:249-265,292-499`; add Python app-wide startup/channel/FFI collisions after Q11. | Cold queue consumes original deadline; real local-vs-receiver contention, suspended/delayed callbacks and resumed operations never replace or late-start work. |
| URI ZIP/grant and finite input | Exercise bounded reader/inventory/materializer on actual production helper plus filesystem fixtures; malicious ZIP/link/size/digest/set mismatch; false/true-empty EOF and UTF-8/no-NUL/argv limits. C patterns `host.test.ts:501-556`; deeper native tests remain NAPI owner's. | Real Studio-created read-granted URI works; no bit/denied/revoked URI fails; receiver project contains exact bytes. No URI/path cast, inherited stdin or local input.txt fallback. Prove full-range transport separately (Q9). |
| Runtime action and publication join | Real options→NAPI→VM, nonexecuting syntax/compile, source-free bytecode, budgets, exact exit/text mapping, fresh typed grant before completion. C grant timing pattern `host.test.ts:678-732` is doubles, not Python native evidence. | Target NAPI actually executes approved candidate action/finite I/O and Studio verifies/imports real `.mpy` bytes. Source-only compile/rerun evidence does not prove URI import. |
| Stop, cleanup, lifecycle and failed callback | Test cancel at prepare/queue/run/publish, repeated/late stop, unconfirmed stage retention, stage release failure, one terminal attempt and failed reply. C host policy `receiver_host.ets:253-330`; existing P channel suite is doubles (`native/tests/ohos_channel_test.cjs:4-5`). | Real VM stop/completion and input-resource cleanup, actual blocking-I/O limitation, context disposal, warm relaunch and process loss. No confirmation from a successful cancel signal, Future timeout or package build. |
| Independent grant retention/recovery/expiry | Actual store/recovery code plus controlled clock: fixed TTL boundaries, persisted deadline/epoch, partial create/persist/revoke/delete failures, collision/orphan safety. C patterns `tool/interop/tests/receiver/grants.test.ts:65-177,265-280`. | Only Studio can read, never write; importer verifies before expiry; unrelated app denied. Same-epoch restart never renews; suspension/process death/expiry revokes access under the selected OS mechanism. Runtime and stage already released while output remains live. |
| Package/provenance/signing | Preserve same-run native handoff and HAP/APP checks (`P app-ohos.yml:83-98,311-398`), exact tested source/run/attempt/job/package hashes. `pull_request` already exists (`:21-37`); root must include any new `interop/**` inputs in the app packaging validation trigger/staging as appropriate. | Record package actually installed, signing identity and matching native/resources. Public CI output is unsigned; official signing remains in private `qflistudio-release`. No local install or device operation is authorized. |

Device cases need a separately approved remote device lane/hosted orchestration;
this PC remains source-only. Keep artifacts on GitHub. Record immutable source,
run/job conclusions, checksums and signing/device limitations in the same task
when the implementation owners actually obtain them. No new evidence or
capability availability is claimed by this document.
