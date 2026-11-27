# Native builds on GitHub Actions

These workflows build the embedded MicroPython libraries on GitHub-hosted machines.
They do not require a local runner, Flutter, the adjacent `qflistudio-core` checkout,
or app-signing credentials. The Dart package name remains `qfli_studio_core`.

## Run and inspect hosted artifacts

The coordinator runs validation on GitHub-hosted runners. Do not run native builds,
tests, analyzers, SDK setup or dependency installation on the development PC.
Keep libraries, installers, SDKs and build trees on GitHub; do not download them here.
Local review may inspect source, Git metadata, hashes and small static text checks.

Open this repository's **Actions** tab. Select **Native Android build**,
**Native OHOS build** or **Native Apple build**, then inspect the intended run.
Record its exact source commit, run ID, attempt, job conclusions and artifact IDs.
The workflow requests **14 days** of retention; the run page shows the actual expiry.
These files are workflow artifacts, not GitHub Release attachments. Expired artifacts
or an older successful run do not validate the current candidate commit.

Native source changes trigger the workflows on push and pull request. Manual dispatch
is also defined. GitHub displays the manual **Run workflow** button once the workflow
exists on the default branch; a push to the CI branch can trigger its first run.

| Workflow | Artifact | Main file | Target |
| --- | --- | --- | --- |
| Native Android build | `native-android-arm64-v8a` | `libqfli_py.so` | Android ARM64 JNI |
| Native Android build | `native-android-armeabi-v7a` | `libqfli_py.so` | Android ARM32 JNI |
| Native Android build | `native-android-x86_64` | `libqfli_py.so` | Android x86_64 JNI |
| Native OHOS build | `native-ohos-arm64-v8a` | `libqfli_py.so` | OpenHarmony ARM64 NAPI |
| Native OHOS build | `native-ohos-x86_64` | `libqfli_py.so` | OpenHarmony x86_64 NAPI |
| Native Apple build | `native-ios-xcframework` | `qfli_py_ffi.xcframework` | iOS ARM64 device + ARM64/x86_64 simulator static libraries |
| Native Apple build | `native-macos-universal` | `libqfli_py_ffi.dylib` | macOS ARM64/x86_64 FFI |

Each package includes `SHA256SUMS` and `BUILD_INFO.txt`. The build information identifies
the source commit and toolchain. Small test reports or binary inspection reports provide
the evidence for that target. A library is uploaded only after its build and validation
steps pass. OHOS retains a successful ABI artifact if the other ABI fails; the overall
job still reports failure in that case.
Packages also carry the project's GPL-3.0 `LICENSE` and `LICENSE-MicroPython`.
Apple packages include `*-platform.json` reports from the actual Mach-O load commands.
These checks distinguish iOS device, iOS simulator and macOS binaries for each architecture.

macOS runs real native checks on the architecture selected by the workflow's hosted
Mac runner. `BUILD_INFO.txt` records that architecture as `runner_arch`; the other
macOS slice is compiled and inspected without execution. Android, OHOS and iOS are
cross-compiled and inspected. Those jobs do not establish device execution.
No APK, AAB, HAP, IPA or full application installer is produced here.
The **App ... package** workflows build the app installers; see `tool/ci/README.md`.
Windows and Linux libraries are outside the selected publication targets.

## Toolchains and source inputs

Apple and Android builds consume the tracked `native/micropython_embed` package.
Android uses NDK `27.0.12077973`, static C++ linkage and 16 KiB ELF segment alignment.
OHOS initializes the pinned MicroPython 1.24.1 submodule and regenerates embedding inputs.
Apple builds use the Xcode SDKs preinstalled on the GitHub Mac runner.
These workflows compile the project's custom MicroPython runtime, not the compilers.
Existing GCC, Clang and Xcode installations are tools that produce the runtime libraries.
The Apple job uses Xcode 16.4. Its iOS minimums are 13.0 for devices and 14.0 for
simulators. macOS minimums are 11.0 for ARM64 and 10.15 for x86_64.

OHOS uses the official OpenHarmony **6.1 Release** Linux SDK, native version
**6.1.0.31 / API 23**. The SDK bundle is pinned by SHA256. This differs from the
development machine's DevEco native SDK **26.0.0.105 / API 26**. Check the packaged
application on the intended device before treating a cloud build as release validation.
The provenance JSON records paths and inputs on the GitHub runner; it is not a portable
assertion that another local SDK and checkout match those inputs.

The current OHOS app selects ARM64. An x86_64 native library alone does not provide
an x86_64 Flutter app. The reusable handoff below stages ARM64 only on the app's
hosted runner. Keep the tracked `ohos/entry/libs/arm64-v8a/libqfli_py.so` recovery input
unchanged until the coordinator records a successful hosted replacement and package
proof. Adding a workflow is not permission to delete that tracked binary.

Hosted standalone macOS FFI tests use an explicit dylib path. The iOS XCFramework
contains static libraries and public headers for native integration. Retain the FFI
symbols when linking the final app, as the existing Apple podspec does.
Android and Apple Flutter integration still compile tracked native sources during app
builds; neither app job consumes these prebuilt native artifacts.

## Same-run OHOS artifact handoff

`native-ohos.yml` supports `workflow_call` and `workflow_dispatch` with no inputs.
It builds the triggering checkout, not a caller-selected ref. The caller names its
reusable job `native` and consumes `needs.native.outputs.arm64-artifact-id` only after
that job succeeds. Both ABI builds must pass for the reusable job to succeed.
A separately retained successful ABI artifact is diagnostic evidence if the job fails.

The output is the upload action's immutable artifact ID for `native-ohos-arm64-v8a`.
The other publication is named `native-ohos-x86_64`. Download the exact output ID on
the consuming hosted runner, into a fresh directory, with no cross-run selector.
Do not select the latest artifact by name or poll an unrelated workflow run.

The producer and consumer use this stable CLI on hosted runners only:

```text
python3 -B tool/ci/native_handoff.py capture <artifact-dir> <arm64-v8a|x86_64>
python3 -B tool/ci/native_handoff.py verify <artifact-dir> <arm64-v8a|x86_64>
```

Capture runs after the real build, dependency inspection and full native provenance
verification. It rechecks the producer's source/tool/SDK closure before writing
`SOURCE_HANDOFF.json`. It then recomputes and verifies `SHA256SUMS` over every member.
Verify never requires the producer's absolute SDK/build paths on the consumer.
Instead it requires the same repository, checked-out commit/tree, workflow run,
run attempt, pinned MicroPython gitlink, ABI and exact library/evidence identities.
Authored native inputs must still match the checkout; regenerated embedding inputs
are covered by the producer's full provenance manifest rather than a clean-tree check.

`SOURCE_HANDOFF.json` schema version 1 has these fields:

| Field | Contract |
| --- | --- |
| `schemaVersion` | Integer `1` |
| `repository` | Exact `GITHUB_REPOSITORY` |
| `commit`, `tree` | Exact checkout SHA and tree SHA |
| `runId`, `runAttempt` | Exact `GITHUB_RUN_ID` and `GITHUB_RUN_ATTEMPT` strings |
| `abi` | `arm64-v8a` or `x86_64` |
| `microPythonGitlink` | Exact `git ls-tree` entry for the pinned submodule |
| `library`, `provenance` | SHA256 and byte count for the SO and completed evidence |

The artifact is a closed, flat set of regular files: `libqfli_py.so`,
`native-build-evidence.json`, `sdk-package.json`, `dependencies.txt`, `BUILD_INFO.txt`,
`LICENSE`, `LICENSE-MicroPython`, `SOURCE_HANDOFF.json` and `SHA256SUMS`.
Missing, extra, unchecked, symlinked or nested members fail. The library must be a
64-bit little-endian shared ELF matching the selected machine. Failed, pending or
non-Release provenance fails even if its output filename matches.

The consumer runs `verify` before copying the SO to
`ohos/entry/libs/arm64-v8a/libqfli_py.so` on its ephemeral runner. Preserve
`SOURCE_HANDOFF.json` and `native-build-evidence.json` with the app's package evidence.
The final HAP inspection must compare its runtime with this verified producer output.
Checksums provide transport integrity, not independent third-party build attestation;
trust also rests on the same-run artifact ID and the reviewed workflow source.

`native_handoff_test.py` runs in the OHOS workflow before SDK setup, and in the hosted
app checks. Its synthetic cases cover producer failure, same-run/source mismatches,
wrong ELF, failed evidence, missing/extra files and checksum tampering. They do not
prove compilation, SDK compatibility, signing, installation or device execution.
All dynamic checks, including these Python tests, run on GitHub-hosted runners only.

## Historical local disk inventory

The 2026-11-17 inventory measured logical file sizes, in decimal units:

| Directory | Size | Purpose |
| --- | ---: | --- |
| `build/` | 12.59 GB | App outputs and test data |
| `build/content-import-avd/` (inside `build/`) | 8.68 GB | Test emulator disk and boot snapshot |
| `build/app/` (inside `build/`) | about 3.39 GB | Flutter app outputs and intermediates |
| `.dart_tool/` | about 567 MB | Dart/Flutter generated files |
| `ohos/entry/build/` | about 257 MB | OHOS app outputs |
| `native/build/` | 41.57 MB | Native libraries, objects, logs and evidence |

Do not add the emulator or app rows to the `build/` total: both are already included.
Logical sizes can differ from physical disk allocation for sparse emulator images.
For the two largest emulator files, Windows reported equal logical and allocated
sizes: 6.43 GB for the device disk and 2.15 GB for the boot snapshot.
The emulator includes test-device state, and `build/` also holds prior acceptance evidence.
The figures above are historical, not a current cleanup authorization. The coordinator
must preserve authored recovery material and required evidence before any scoped cleanup.
Do not delete shared WSL data or caches without their owners' preservation decision.
No local files are removed by these workflows.

Hosted compilation keeps new native intermediates and toolchains on ephemeral runners.
Upload only verified libraries and evidence, never SDKs or CMake trees. It does not remove
existing Flutter outputs or emulator snapshots. Do not recreate them with local builds.
Keep `native/micropython_embed`: it is tracked build input, not a disposable cache.
`native/third_party/micropython` is the pinned upstream source submodule.
