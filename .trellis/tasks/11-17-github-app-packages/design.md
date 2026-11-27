# Design

## Boundary

The change lives in `.github/`, `tool/ci/`, `windows/installer/` and documentation.
App source, the native runtime and the three native workflows stay unchanged.
A build-system fix (CMake, podspec, Gradle) is allowed only when a hosted build needs it.

## Layout

One workflow per platform family. Separate files let sub-agents work in parallel
and match the existing `native-*.yml` pattern.

| File | Jobs | Runner |
| --- | --- | --- |
| `.github/workflows/app-android.yml` | APK | `ubuntu-22.04` |
| `.github/workflows/app-ohos.yml` | HAP | `ubuntu-22.04` |
| `.github/workflows/app-linux.yml` | deb, tar.gz | `ubuntu-22.04` |
| `.github/workflows/app-windows.yml` | setup exe, zip | `windows-2022` |
| `.github/workflows/app-apple.yml` | matrix: ios, macos | `macos-15-intel`, Xcode 16.4 |

Shared pieces:

- `.github/actions/app-setup/action.yml`: composite action. It checks out the core,
  restores the Flutter cache, runs `tool/ci/setup_flutter.sh` and runs `flutter pub get`.
- `tool/ci/setup_flutter.sh`: clones the pinned Flutter SDK and verifies its commit.
- `tool/ci/stage_artifact.sh`: stages packages, licenses, `BUILD_INFO.txt` and `SHA256SUMS`.
- `tool/ci/README.md`: download and usage notes.

## Shared contracts

### Checkout layout

```text
$GITHUB_WORKSPACE/qfli_python        app, actions/checkout with path: qfli_python
$GITHUB_WORKSPACE/qflistudio-core    core, checked out by app-setup
$RUNNER_TEMP/flutter                 Flutter SDK
```

Every `run` step uses `working-directory: qfli_python` and `shell: bash`.
A workflow calls the composite action as `./qfli_python/.github/actions/app-setup`.

### `app-setup` inputs and effects

- Input `core-ref`. Empty selects the pinned `476a30acee21dc486ee2849dd8064a7be665e4d5`.
  The value must be a full lowercase 40-character hexadecimal SHA. Each workflow exposes a
  `workflow_dispatch` input `core_ref` and passes it through.
- Input `cache-scope`, required. Each build target keeps its own SDK cache.
- Checks out `azurekiln2333/qflistudio-core` at `core-ref` into `qflistudio-core`.
  The Dart package/import name remains `qfli_studio_core`.
- Caches `$RUNNER_TEMP/flutter` with key `flutter-<commit>-<os>-<arch>-<cache-scope>`.
- Adds `$RUNNER_TEMP/flutter/bin` to `PATH`. Exports `QFLI_CORE_COMMIT` and `QFLI_FLUTTER_VERSION`.
- Runs `flutter config --no-analytics`, `flutter --version` and `flutter pub get`.
  It retains `resolved-pubspec.lock` and `pubspec-lock.diff`, including when restore fails.
  It emits a `::warning::` when `pubspec.lock` changes. It does not fail on that change.
  The app-check workflow independently runs `git diff --exit-code -- pubspec.lock` after
  successful restore and fails when the committed lockfile changes.

### Small helpers

- `bash tool/ci/app_version.sh` prints the `pubspec.yaml` version before `+`.
- `bash tool/ci/run_logged.sh <label> <command>...` runs a command. On failure it repeats
  the last 60 output lines as an `::error::` annotation and returns the command's exit code.
  Wrap every long build command with it.

### `tool/ci/setup_flutter.sh`

```text
bash tool/ci/setup_flutter.sh <target-directory>
```

- Skips the clone when `<target-directory>/bin/flutter` exists and `HEAD` matches.
- Otherwise runs `git clone --depth 1 --branch 3.41.10-ohos-1.0.1
  https://gitcode.com/openharmony-tpc/flutter_flutter.git`, with three attempts.
- Fails when `HEAD` differs from `adaf911c35c9136a7d18fc424d714c9ec7724e60`.

### `tool/ci/stage_artifact.sh`

```text
QFLI_SIGNING="<signing state>" bash tool/ci/stage_artifact.sh <platform> <file>...
```

- Writes `build/ci-artifacts/app-<platform>/` in the app checkout.
- Copies each file, `LICENSE` and `native/LICENSE-MicroPython`.
- Writes `BUILD_INFO.txt`: target, app commit, core commit, Flutter version, runner OS and
  architecture, signing state, run URL. A job appends its toolchain versions through
  the optional `QFLI_BUILD_INFO_EXTRA` file.
- Writes `SHA256SUMS` for every staged file. Uses `sha256sum`, or `shasum -a 256` on macOS.

### Artifacts and naming

Artifact names: `app-android`, `app-ohos`, `app-linux`, `app-windows`, `app-ios`, `app-macos`.
Package names: `QFLIPyFlow-<version>-<platform>[-<arch>][-unsigned].<ext>`.
`<version>` is the `pubspec.yaml` version before `+`. Retention is 14 days.
Each job writes a step summary with the signing state and the missing device validation.

### Failure visibility

A failing build step prints the last log lines through `::error::`.
Run and job status, plus these annotations, are readable through the public GitHub API.

## Platform jobs

### Android

- Install NDK 27.0.12077973 and CMake 3.22.1 with `sdkmanager`, as `native-build.yml` does. Use JDK 17.
- `flutter build apk --release`. Output `build/app/outputs/flutter-apk/app-release.apk`.
- Inspect: `apksigner verify`, package ID `com.azurekiln.qfli.pyflow`,
  `lib/<abi>/libqfli_py.so` and `libflutter.so` for arm64-v8a, armeabi-v7a and x86_64.

### OHOS

- Install `libgl1-mesa-dev`. Run `ErBWs/setup-ohos` pinned to the SHA of `v2`,
  `version: 26.0.0.821`, `cache: false`. Fail unless the `api-version` output is `26`.
- `tool/ci/strip_ohos_signing.py` edits the runner's copy of `ohos/build-profile.json5`.
  It removes `app.signingConfigs` and each product's `signingConfig`. The commit keeps the tracked file.
- `flutter build hap --release --target-platform ohos-arm64 --no-codesign`.
- Inspect: the HAP is a ZIP with `module.json`, `libs/arm64-v8a/libqfli_py.so`,
  `libflutter.so` and `libapp.so`.
- The job uses no secret. `github.token` is read-only.

### Linux

- Install `clang cmake ninja-build pkg-config libgtk-3-dev liblzma-dev libstdc++-12-dev`.
- `flutter build linux --release`. Output `build/linux/x64/release/bundle/`.
- `tool/ci/package_linux.sh` builds a `.tar.gz` of the bundle and a `.deb`.
  The `.deb` installs to `/opt/qfli-pyflow`, with a launcher in `/usr/bin`,
  a `.desktop` entry and the app icon. Its `Depends` lists GTK 3.
- Inspect: `ldd` reports no missing library; the bundle holds `lib/libqfli_py_ffi.so`;
  `dpkg-deb --info` and `--contents` succeed.

### Windows

- `flutter build windows --release`. Output `build/windows/x64/runner/Release/`.
- Portable `.zip` of that directory. Setup `.exe` from `windows/installer/qfli_python.iss`
  with Inno Setup. Install Inno Setup with Chocolatey when `iscc` is absent.
- Inspect: `qfli_python.exe`, `flutter_windows.dll`, `qfli_py_ffi.dll` and `data/app.so` exist.

### macOS

- `flutter build macos --release`. Package the `.app` into a `.dmg` with `hdiutil`.
- Inspect: `lipo -archs` of the app binary shows `x86_64 arm64`; `codesign -dv` reports
  ad-hoc; `hdiutil verify` passes; the bundle ID matches the Xcode project.

### iOS

- `flutter build ios --release --no-codesign`. Zip `Payload/Runner.app` into an `.ipa`.
- Inspect: the app binary is arm64; `Info.plist` holds the bundle ID;
  the binary exports `_qfli_py_execute` or the FFI symbols kept by the podspec.

## Triggers

Each workflow runs on `push` and `pull_request` for `lib/**`, `assets/**`, `native/**`,
`pubspec.yaml`, `pubspec.lock`, its platform directory, `tool/ci/**`,
`.github/actions/app-setup/**` and its own file. Each also has `workflow_dispatch`.
Concurrency cancels an older run of the same workflow and ref.

## Trade-offs

- One SDK for six platforms keeps CI equal to local development. The cost is a dependency
  on gitcode availability. Hosted caches cover repeat runs. Local cache evidence for the
  previous SDK is superseded.
- A pinned core commit makes builds reproducible. The baseline is the immutable full lowercase SHA
  `476a30acee21dc486ee2849dd8064a7be665e4d5`.
- This SDK update does not lower the required SDK constraint. SDK compatibility validation remains pending.
- The third-party OHOS tools are not an official Huawei channel. The SHA pin fixes the
  action code, not the release assets. The job has no secret and a read-only token.
- `macos-15-intel` trades runner speed for availability, per the earlier task.

## Delivery

- The coordinator uses the unified migration push gate only. The brain confirmed
  that the gate remains available while its scheduler loop is stopped. It publishes the
  reviewed main candidate; hosted workflows then validate that submitted SHA.
- Do not use direct `git push` commands, push URLs, mirror remotes, branch/ref deletion
  or file deletion. The coordinator owns gate requests and Git mutations.
- Read run, job and annotation status through the public GitHub API.
- Verify the exact submitted app SHA and full lowercase core SHA through hosted workflow
  results before completion. Record hosted package evidence and final job conclusions.
- Do not download full packages or use local credentials in this workspace.
- A hosted workflow definition or an exploratory result does not close acceptance. Exact-SHA
  hosted package, analyzer and test acceptance remains required before completion.

## Rollback

Use a new coordinator-approved revert commit through the unified migration push gate.
Do not delete workflows, actions, tools, branches, refs or mirrors.
