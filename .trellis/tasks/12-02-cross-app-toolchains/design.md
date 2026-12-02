# Python adapter design

The Next revision-1 contract is frozen at
`8be1e97651bd7a3ebd64e1ef2018bd5328b8ee5c`. Its design blob is
`b7383a70080e4b1b68de7a11bd3cecfbb5801691`. This document selects local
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

The producer remains app-android.yml and emits
qfli-toolchain-pyflow-android with
packages/qfli-toolchain-pyflow-<version>-android-arm64-x64.apk. Canonical capabilities
are the sole source for platform profiles and metadata. Both resources match.
All inventories/provenance are generated and checked on hosted runners.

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

## File boundaries

- native/src bridge/HAL/file headers and implementations: additive C execution.
- native/toolchain and focused native tests: request/CLI protocol and PIE build.
- android/toolchain, toolchain data, producer helpers and app-android.yml:
  packaging, canonical data and exact-source evidence.
- OHOS adapter/manifest plus shared-source provenance: only after Core delivery.
- Existing Flutter adapters keep their legacy entry points and ABI.
