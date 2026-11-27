# App packages on GitHub Actions

Five workflows define package builds for the full Flutter app on GitHub-hosted
machines. They need no local runner and no signing secret. A definition is not
successful delivery: record passing jobs and artifacts for the intended app SHA.
The separate `App hosted checks` workflow defines workflow/Bash lint, analyzer
and automated tests. All validation runs only on GitHub-hosted runners. Never run
these helpers, builds, tests, analyzers, linters or dependency installers locally.

## Run and download

Open this repository's **Actions** tab. Select one of the **App ... package** workflows,
then open the intended run. Select a package under **Artifacts** to download a ZIP.
Sign in to GitHub to download artifacts. The workflows request **14 days** of retention.
These files are not GitHub Release attachments.

A push or pull request that changes app source, native source, a platform directory,
`pubspec.yaml`, `pubspec.lock` or the CI files triggers the matching workflows.
Each workflow also accepts a manual dispatch with an optional `core_ref` input.
A nonempty value must be a full lowercase 40-character immutable commit SHA;
branches, tags and abbreviated SHAs are rejected. Setup verifies that the actual
shared-core checkout equals the selected SHA.

| Workflow | Artifact | Package | Signing state |
| --- | --- | --- | --- |
| App Android package | `app-android` | `QFLIPyFlow-<version>-android.apk` | Debug key. Installable. Not a store release key. |
| App OHOS package | `app-ohos` | `QFLIPyFlow-<version>-ohos-arm64-unsigned.hap` | Unsigned. Sign it before installing. |
| App Linux package | `app-linux` | `QFLIPyFlow-<version>-linux-amd64.deb`, `QFLIPyFlow-<version>-linux-x64.tar.gz` | Unsigned. |
| App Windows package | `app-windows` | `QFLIPyFlow-<version>-windows-x64-setup.exe`, `QFLIPyFlow-<version>-windows-x64.zip` | Unsigned. SmartScreen warns on first launch. |
| App Apple packages | `app-macos` | `QFLIPyFlow-<version>-macos-universal.dmg` | Ad-hoc signature. Not notarized. Gatekeeper blocks the first launch. |
| App Apple packages | `app-ios` | `QFLIPyFlow-<version>-ios-unsigned.ipa` | Unsigned. Re-sign it with your own certificate and profile. |

`<version>` is the `pubspec.yaml` version before `+`.

Each artifact also carries `SHA256SUMS`, `BUILD_INFO.txt`, the project's GPL-3.0 `LICENSE`
and `LICENSE-MicroPython`. `BUILD_INFO.txt` records the app commit, the core commit,
the Flutter version, the runner, the signing state and the toolchain versions.
It also records commit/tree identities, the resolved lockfile digest and drift
flag, and the GitHub run ID/attempt. The runner verifies every staged member
against the complete `SHA256SUMS` set before package upload.

## Small hosted evidence

Each target has a uniquely named diagnostic artifact, separate from its package:

| Target | Evidence artifact |
| --- | --- |
| Android | `app-android-evidence` |
| OHOS | `app-ohos-evidence` |
| Linux | `app-linux-evidence` |
| Windows | `app-windows-evidence` |
| macOS | `app-macos-evidence` |
| iOS | `app-ios-evidence` |

The upload steps use `always()` and request 14-day retention. Retrieve these
small reports rather than full packages on the development machine. Available
members depend on how far the job progressed; an early failure or cancellation
does not guarantee complete evidence or a successful upload.

- Successful staging writes `checksums.json` and copies `BUILD_INFO.txt` and
  `SHA256SUMS` into the evidence directory. These bind the staged packages and
  provenance; they do not establish application execution.
- OHOS evidence also retains `SOURCE_HANDOFF.json` and completed
  `native-build-evidence.json` from the verified same-run native producer.
- Dependency restoration retains `pubspec-lock.diff` and `resolved-pubspec.lock`
  when that step reaches evidence capture, including after a failed restore.
  Setup emits a warning for lockfile drift and retains the warning/evidence without
  failing that setup step. The independent `app-check` lock gate runs after
  successful restore and fails on any `pubspec.lock` drift.
- `run_logged.sh` retains at most the last 2,000 lines per wrapped command.
  The complete command output stays in the GitHub job log.
- When its recording step runs, `job-status.txt` records the platform, app/core
  commits, run ID, run attempt and `package_steps_conclusion`. This is a snapshot
  of the package steps before evidence upload, not the final GitHub job conclusion.

The final per-platform GitHub job conclusion is authoritative. A later evidence
upload failure or cancellation can invalidate an earlier success snapshot. Record
that final conclusion together with the exact app SHA, core SHA, run ID/attempt
and available artifact evidence; neither artifact presence nor `job-status.txt`
alone closes a delivery gate.

## What the jobs check

Each job inspects its package before upload. A failed inspection fails the job.
The checks cover package structure, the embedded MicroPython runtime library,
target architectures and the stated signing state.

No package job launches the app. No job tests a device, an emulator or a desktop session.
A green package run proves that the package builds and has the expected contents,
not that it executes on the destination device. Staging re-reads every package and
checks the complete `SHA256SUMS` set on the runner. Logs contain a small JSON member
and digest report; do not download full packages to the development machine.

### Hosted workflow and Bash lint

The `workflows` job in `app-check.yml` installs checksum-pinned actionlint 1.7.12
on its GitHub-hosted runner and checks `.github/workflows/*.yml`. It also runs
`bash -n` on shell scripts under `tool/ci`, `.github/actions` and `native/tools`.
Do not repeat these commands locally. Passing syntax checks does not prove that
an SDK installs, a runtime test passes or a platform package builds.

### Hosted test matrix

`app-check.yml` checks Linux and Windows with freshly compiled host libraries.
`QFLI_PY_CONTENT_TEST_LIBRARY`, `QFLI_PYTHON_TEST_LIBRARY` and
`QFLI_PY_DEBUG_TEST_LIBRARY` all point to the exact library compiled in that job.
The app checkout initializes the pinned MicroPython submodule because the
source-overlay checks read its upstream files.
Both jobs run `flutter analyze`, the full `flutter test` suite, the real Dart FFI
smoke program, Python native debugger tests, Python regression tests, the native
debug-overlay tests and handoff/checksum negative tests. Linux also runs the real
C runtime smoke suite. Windows places the DLL in `native/build/windows`, so the
Windows-only package, analyzer, source-check, module, activity and tools-page
regressions can run instead of silently skipping for a missing DLL.

OHOS packaging runs `native/tests/ohos_channel_test.cjs` and
`tool/test_python_offline_platform.cjs` with the installed SDK TypeScript compiler.
These execute channel handlers with doubles; they are not NAPI/device evidence.
Apple native CI runs the real debugger suite on the hosted Mac architecture.

Limits/exclusions remain explicit:

- Windows-only Dart native cases skip on Linux, but have the fresh Windows DLL job.
- Windows owned-process controls run `--synthetic-only`. Real child/Job controls
  require a separately authorized execution grant; synthetic PASS is not containment proof.
- Android JNI self-checks and release-runtime acceptance need an emulator/device.
- OHOS NAPI/self-check/hilog and installation need a device and a signed HAP.
- iOS installation/runtime needs Apple signing/provisioning and a device.
- macOS GUI launch/Gatekeeper and Windows/Linux desktop interaction are not exercised.
- The standalone stdlib smoke script targets the embedded VM; running it under
  host CPython would not prove VM support. Existing real VM package tests stay gated.

## Inputs pinned by the workflows

- Flutter: `https://gitcode.com/openharmony-tpc/flutter_flutter.git`, tag `3.41.10-ohos-1.0.1`,
  commit `adaf911c35c9136a7d18fc424d714c9ec7724e60`. All six targets use this one SDK.
- Shared core: `azurekiln2333/qflistudio-core` at
  `476a30acee21dc486ee2849dd8064a7be665e4d5`. The app resolves it through
  `path: ../qflistudio-core`; its Dart package name remains `qfli_studio_core`.
  This published baseline is pending Python compatibility validation, not a final
  migration SHA. Root overrides use its tracked `vendor/re_editor` and
  `vendor/xterm` directories. Update the pin in `.github/actions/app-setup/action.yml`
  after a core change, or dispatch a run with a full lowercase 40-character
  immutable `core_ref` SHA. Setup verifies checkout identity before dependency
  restoration; mutable refs and another workspace's dirty files are not provenance.
- OHOS tools: the local `.github/actions/setup-ohos` action (a copy of `ErBWs/setup-ohos` at commit `4dbb630`, minus its Node 20 cache step) installs HarmonyOS
  command-line tools `26.0.0.821` from `ErBWs/ohos-sdk` releases. This is a third-party
  redistribution, not a Huawei download channel. The job holds no secret and a read-only token.

### Exact-source OHOS native handoff

`app-ohos.yml` calls `native-ohos.yml` as a local reusable workflow before packaging.
It works on the first candidate-branch push; it does not depend on `workflow_run`
or prior default-branch installation. Both ABI producers must pass. The ARM64
artifact ID is passed through job outputs and downloaded from this same run.

The producer completes the existing source/toolchain/SDK provenance verification,
then records repository, commit, tree, MicroPython gitlink, run ID/attempt, ABI and
output/provenance digests in `SOURCE_HANDOFF.json`. The consumer rejects mismatched
metadata, incomplete checksums or wrong ELF identity before staging the library.
The HAP inspector requires matching loadable ELF segments after packaging (allowing
only non-loadable section-header differences caused by stripping). It never waives
an arbitrary runtime digest difference. The package artifact retains the handoff
and completed native provenance JSON. Those producer SDK paths describe the cloud
runner, not a portable local SDK verification claim.

The tracked recovery SO remains in Git until the coordinator proves the hosted
replacement and removes it separately. Packaging overwrites it only on the runner.
The tracked build profile contains no machine signing configuration. Local signing
must be configured privately; do not recommit paths, passwords, certificates or profiles.
Native CI uses official OpenHarmony API 23; packaging uses HarmonyOS API 26.
Their compatibility still needs target-device validation.

Official action revisions were resolved read-only from `actions/*` tags on
2026-11-27 and pinned to commits. Keep the accompanying major-version comments.
Flutter caches stay on runners. Full Flutter/native build trees and SDKs are not
published; only final packages, reusable native outputs and small reports are retained.

## Files

| File | Purpose |
| --- | --- |
| `.github/actions/app-setup/action.yml` | Requires and verifies an immutable core SHA, prepares Flutter, restores dependencies and retains resolved-lock/drift evidence. |
| `tool/ci/setup_flutter.sh` | Clones the pinned Flutter SDK and verifies its commit. |
| `tool/ci/app_version.sh` | Prints the app version. |
| `tool/ci/run_logged.sh` | Wraps commands, annotates failures and retains a bounded 2,000-line log tail. |
| `tool/ci/stage_artifact.sh` | Verifies packages, licenses, provenance and complete checksums; copies small evidence. |
| `tool/ci/package_conclusion.sh` | Records run/attempt/commit and package-step status; the final GitHub job conclusion remains authoritative. |
| `tool/ci/verify_artifact.py` | Verifies complete member checksums on the runner. |
| `tool/ci/native_handoff.py` | Captures/verifies the same-run source/ABI handoff. |
| `tool/ci/native_handoff_test.py` | Hosted negative tests for the handoff and checksum contract. |
| `tool/ci/strip_ohos_signing.py` | Removes local signing entries from the runner's copy of `ohos/build-profile.json5`. |
| `tool/ci/package_linux.sh` | Builds the `.deb` and the `.tar.gz` from the Linux bundle. |
| `windows/installer/qfli_python.iss` | Inno Setup script for the Windows installer. |

The native-library workflows are separate. See `native/CI.md`.
