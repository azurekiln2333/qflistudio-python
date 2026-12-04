# Python adapter design

The Next revision-1 amendment-5 contract is frozen at
`67b384e0be946af43796852ceb920f15ee0b5c42`. Its design blob is
`40c81bc0e2da3c9339ecaab8c0069627d92c637a`. Amendment 4 at
`bd9a9e5fd29ed2fbdaef3309efb719ea43fcbfcd`, amendment 3 at
`2ceb001003b4185b01544242116bb7fb0d07e1e4`, amendment 2 at
`9e74ae678acf87573700161c38bc83e4aa09334f`, amendment 1 at
`a22773e89f6a04bfcb3006342c10da84fd1217cb` and the original freeze
`8be1e97651bd7a3ebd64e1ef2018bd5328b8ee5c` remain historical. This document selects local
implementation boundaries; it does not amend wire fields or shared schemas.

## Behavior gap and ownership

Current Android exports a JNI/FFI MicroPython shared library, not a CLI. Its C
bridge uses NUL-terminated input/results, entry-only sys.argv, project-contained
bytecode output and project-local bundled imports. The extension needs explicit
lengths, program argv, a leased import root and a distinct session output root.
These semantics live in common native C, not Kotlin or the Flutter runner.

Add an ABI-compatible execution entry point and options structure. Existing
execute/debug entry points and result layouts retain their behavior. The new
entry point adds byte-length stdin, an output callback, argv, leased module root
and caller-owned output descriptor. It uses the existing VM lock, cancellation,
compiler, cleanup and file tracking. Binary callbacks run before strlen-based
legacy capture. Caller owns validation and descriptor lifetime; the VM enforces
output size without broadening project file access. No global preconfiguration
outside the VM lock is used. Android C callers use the existing struct-return
qfli_py_execute family; qfli_py_execute_into is desktop-only today.

The additive options ABI uses explicit source_size and stdin_size. Program argv
is appended after entry_file as argv[0]. Initialize artifact_fd and bytecode_fd
to -1; zero initialization alone is invalid for an unused descriptor. A borrowed
bytecode FD is consumed at its current offset through
mp_reader_new_file_from_fd(..., false) and mp_raw_code_load inside the existing
NLR scope. It is never resolved or reopened by pathname. Reader cleanup releases
reader state on success and exception while leaving the caller's FD open. Buffer
read-ahead can advance its offset beyond the consumed bytecode. The driver sends
source=NULL, source_size=0 and bytecode_file=NULL for FD input. Hosted regressions
replace the original path after opening and assert the original object executes.

Output callbacks receive raw bytes synchronously under the runtime lock. They
must not throw, longjmp or re-enter the VM. Callback mode avoids duplicate legacy
capture; pre-VM errors still use the returned error string. The caller owns
decoding/framing, cancellation-token lifetime and output/input descriptors until
the synchronous call returns. Legacy signatures and result layout stay intact.

A real C++ PIE driver validates one bounded request, owner/mode/no-follow regular
files, canonical roots, language/action and pinned lease. It invokes the new C
entry point in a child process. One writer owns seq and JSONL framing, incremental
UTF-8 replacement, joint retained budget and a unique terminal. Program stdout
never leaks onto protocol stdout. Finite stdin includes embedded NUL. The driver
emits artifacts only after successful compile, hashing the actual fresh output.
Supervisor process-group cleanup belongs to Next; cooperative VM cancel does not
claim confirmed process-tree stop.

The command adapter supports a bounded script/bytecode entry plus program args
and a version query. It does not advertise CPython -m/-c or an interactive REPL.
An empty command map remains permissible until actual CLI parity tests pass.
Nested PATH remains false until a real Next-spawned execvp case passes.

## Packaging and provenance

Build the ordinary app first. Extract its final two-ABI libqfli_py.so bytes on
the hosted runner. The driver links those imported libraries. Package them
without a second strip. Explicitly finalize driver bytes before generating
metadata/assets; verify final APK member size/hash against embedded inventory.
The pure toolchain module uses AGP only, hasCode=false, no app components or
permissions, legacy JNI packaging and one universal two-ABI output.

The producer remains app-android.yml and promotes
qfli-toolchain-pyflow-android with
packages/qfli-toolchain-pyflow-<version>-android-arm64-x64.apk. Canonical capabilities
are the sole source for platform profiles and metadata. Both resources match.
All inventories/provenance are generated and checked on hosted runners.
Amendment 1 adopts the closed release record shapes from release commit
21805d9fdb77d5c4eabfe4e928a6cbb41c768399. The final four-field selector stays
unchanged. Candidate, reusable Next gate and promotion run in the same producer
run and attempt. Candidate and final contain the same three original members;
gate/promotion receipts bind later upload identities without a hash cycle.
Direct job outputs bind artifact IDs, archive/subject hashes, writer jobs and
attempts. Real green Core, Next, upload-wrapper and verifier pins are required
before publication; synthetic examples never supply implementation identities.

Amendment 3 fixes canonical capability strings recursively, including keys.
Use JSON short escapes for backspace/tab/LF/form-feed/CR, lowercase unicode
escapes for other permitted controls, and literal UTF-8 for slash, DEL and other
Unicode scalars. Reject NUL, invalid Unicode and decoded duplicate keys. Sort
keys by Unicode scalar value, preserve array order and do not normalize Unicode.
Hash bytes without BOM or final LF. The four normative vectors are copied
unchanged from the frozen Next Git object into tool/ci/fixtures. Python's three
nonquery action descriptors forbid queryModes. No query action is introduced.

The hosted staging root is RUNNER_TEMP/qfli-toolchain. Extracted app runtimes go
under runtime/<abi>, native/toolchain builds under native-build/<abi>, and final
members go under module/jniLibs/<abi>. Generated assets and the Android manifest
live in that same module staging directory. The Gradle module receives the
absolute directory through qfliToolchainStage and explicit version properties.
The native CMake graph requires QFLI_PY_RUNTIME_LIBRARY, imports that library,
and emits the qfli_toolchain and qfli_python executable targets with .so package
names. Linux hosted tests use the fresh host FFI library with the same graph.

## Integration and compatibility

Do not implement a guessed OHOS common receiver. Core owns codecs, canonical
validation, catalog and receiver lifecycle. Pin its delivered green SHA, sync
its exact source with provenance, then write only the Python runtime adapter.
Next owns discovery/signers/leases/supervisor/installation and two-app orchestration.
The package is not reported available before those integration gates pass.
No bundled runtime replacement, CPython compatibility claim or security sandbox
is introduced. Distribution signing is centralized; producer output is debug or
unsigned. Rollback reverts this feature and restores the previous pinned Core,
preserving user projects and lease-owned data.

Next owns installed-package snapshot trust and the launch lease recheck. The
driver validates the owner-only request, package, compiled ABI, decimal version
and digest syntax, then echoes the complete lease. No extra trusted environment
key or circular self-embedded manifest digest is introduced. Next has explicitly
accepted QFLI_PYFLOW_ASSETS_ROOT as an owner adapter variable equal to verified
assetsRoot; the trailing stdlib import root remains within the same inventoried
lease. Amendment 1 fixes the module layout as assetsRoot/stdlib. Read contract
files through git show at the recorded immutable SHA.

Android sessionId is exactly 32 lowercase hex characters from 16 CSPRNG bytes.
stdinPresent is a required JSON boolean, independent of byte length. False
requires zero request bytes; true permits explicitly empty input. Python run
uses request-only input; compile/analyze use none. Keep protocol/session/closed
lease trust separate from subsequent semantic validation. An untrusted request
gets empty stdout, one fixed bounded stderr diagnostic and exit 2. A trusted
envelope gets accepted with the exact lease, then a correlated semantic error
before any operation side effect.

Amendment 2 separates JSON syntax from semantic field validation. Preserve every
valid number token without rounding or coercion, including fractional/exponent
tokens and integers outside int64. Integer-only fields require an integer lexical
token in range. Reject malformed JSON, invalid Unicode, duplicate decoded keys
at any depth, unknown top-level/lease keys and invalid protocol/session/lease
before accepted. Missing or wrong-type semantic fields and invalid action options
remain correlated errors after accepted. Keep lease longVersionCode a canonical
positive decimal string in 1..9223372036854775807. Entry permits at most 240 UTF-8
bytes and rejects absolute/drive prefixes, colon, backslash, ASCII controls,
DEL, empty/dot/dotdot segments and links.

Next owns the complete private project snapshot and its 32 MiB decoded input,
4096 regular file, 64 component and 240 UTF-8 path-byte limits. The snapshot
includes unsaved content and local dependencies, excludes external workspace
references and remains leased until actual process and stream cleanup. SDK assets
have their own verified lease. These host limits add no request/capability fields
and do not alter OHOS limits. The driver retains confined no-follow descriptor
validation and search-only ancestor traversal. No hostile same-UID isolation is
claimed. Amendment 1's OHOS, capability, runtime and release records remain in force.

Amendment 3 requires lease ABI equality with the running driver's compiled ABI
before accepted. A different supported ABI is still an invalid lease. Escaped
NUL in semantic entry/argv strings survives JSON parsing and receives accepted
then bad_request. NUL in protocol/session/lease remains a preaccept failure.
Capability strings retain their separate NUL ban. Preview HTTP ownership,
preserved-binary acquisition and canonical ZIP inventory remain separate gates.
The accepted public signature classifier transport does not close those gates.

Amendment 4 requires decoded engine, archive ID and artifact ID to fullmatch
`[\x21-\x7e]{1,64}`. They are opaque exact identities. Python's fixed emitted
IDs meet that grammar and are not derived into paths, URIs or shell commands.

Amendment 5 validates decoded lease packageName with the complete ASCII grammar
`[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z][A-Za-z0-9_]*)+`, 3..223 UTF-8 bytes.
Decode escapes before matching and counting. Preserve spelling and case without
trimming, normalization, segment caps or keyword filtering. Invalid syntax or
type fails before accepted. A valid different package is accepted and echoed
exactly; installed identity and catalog checks remain Next-owned. The host/Core
compares the first accepted lease with its registered expected lease. Existing
compiled-ABI, positive-int64 version, digest and session checks remain intact.

The Next-owned reusable Android gate interface is specified in amendment 1;
its immutable green implementation remains pending. Core's accepted green receiver
revision is `97cad7ed134f6f9f3f1dae00a1a4a51586b4a524` (see
[Core source delivery](research/core-source-delivery-receipt.md)); Python pin
adoption and receiver integration remain pending.
Candidate identity, same-run/attempt receipt and unchanged final-upload wiring
must follow that contract and the later green implementation receipt.
OHOS uses authenticated native Want scalars, exact generation/version/digest,
busy admission and expiry-only 15-minute grants under the shared receiver.
Host tests or package inspection do not satisfy Next-UID,
signer-set or actual 16 KiB emulator execution acceptance.

## File boundaries

- native/src bridge/HAL/file headers and implementations: additive C execution.
- native/toolchain and focused native tests: request/CLI protocol and PIE build.
- android/toolchain, toolchain data, producer helpers and app-android.yml:
  packaging, canonical data and exact-source evidence.
- OHOS adapter/manifest plus shared-source provenance: only after Core delivery.
- Existing Flutter adapters keep their legacy entry points and ABI.
