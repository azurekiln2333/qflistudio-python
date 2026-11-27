# Findings (2026-11-17)

> Historical findings. The local SDK observations below used a patched local SDK
> and the original `3.27.5-ohos-1.0.1` pin. The active hosted SDK contract is now
> `3.41.10-ohos-1.0.1` at `adaf911c35c9136a7d18fc424d714c9ec7724e60`.
> Retain the observations as historical evidence. Do not treat the old local
> cache or its compatibility observations as current hosted validation.

## Existing CI

Three workflows exist. All build native libraries only; none produces an installer.

| Workflow | Output |
| --- | --- |
| `.github/workflows/native-build.yml` | Android `libqfli_py.so` for arm64-v8a, armeabi-v7a, x86_64 |
| `.github/workflows/native-ohos.yml` | OHOS `libqfli_py.so` for arm64-v8a, x86_64 |
| `.github/workflows/native-apple.yml` | iOS XCFramework, macOS universal dylib |

Windows and Linux have no workflow. `native/CI.md` states that no APK, AAB, HAP or IPA is produced.

## Repositories

- App: `azurekiln2333/qflistudio-python`, public, default branch `main`.
  Local `main` equals GitHub `main` at `a2f9e75`.
- Shared core: `azurekiln2333/qflistudio-core`, public. GitHub `main` is
  `573d1b6eecf1c2b392ad753264a5a09f62f8335e`, equal to the local core HEAD.
- The local core checkout has 46 uncommitted files. CI builds against the committed core.
  The app may depend on uncommitted core changes; a CI build failure would show this.
- `pubspec.yaml` uses `qfli_studio_core: path: ../qfli_studio_core` and a `re_editor`
  override at `../qfli_studio_core/vendor/re_editor`. CI must check out the core as a sibling directory.
- `origin` fetches from GitHub but pushes to gitee, gitlab, gitcode and cnb only.
  A GitHub push needs the explicit URL `https://github.com/azurekiln2333/qflistudio-python.git`.
- `gh` is not installed on the development machine.

## Flutter

- Flutter: historical local SDK: `D:\ProgramFiles\flutter_ohos`, version
  `3.27.5-ohos-1.0.1`, Dart 3.11.5. The active hosted SDK is
  `3.41.10-ohos-1.0.1` at
  `adaf911c35c9136a7d18fc424d714c9ec7724e60`.
- Historical SDK source: `https://gitcode.com/openharmony-tpc/flutter_flutter.git`.
  Tag `3.27.5-ohos-1.0.1` existed remotely at
  `12587c79e88aacf3172a84e536f226457d037594`.
- `bin/internal/engine.version` is `42d3d75a56efe1a2e9902f52dc8006099c45d937`.
  The local cache holds android, ohos and windows engine artifacts from this one SDK.
  Linux, macOS and iOS artifacts were never downloaded locally; availability is unverified.
- Artifact sources, probed with HTTP HEAD on 2026-11-17:
  - Dart SDK, host `artifacts.zip`, patched SDK and OHOS artifacts come from
    `https://flutter-ohos.obs.cn-south-1.myhuaweicloud.com/flutter_infra_release/flutter/<engine.ohos.version>/`.
    `engine.ohos.version` is `ab1841593ed352873a3d26cb41e942e90b813be0`.
    Dart SDK zips exist for linux-x64, darwin-x64, darwin-arm64 and windows-x64.
  - Android, iOS, macOS, Linux and Windows engine artifacts come from
    `https://storage.googleapis.com/flutter_infra_release/flutter/<engine.version>/`.
    The release artifacts for all five exist (HTTP 200).
- `native/micropython_embed/` is tracked (219 files). The `native/third_party/micropython`
  submodule is not needed for a build. The native workflows check out without submodules.
- `.gitignore` ignores `**/build/`, `.trellis/spec/` and `**/ohos/entry/libs/`.
- No `FLUTTER_STORAGE_BASE_URL` or `PUB_HOSTED_URL` is set locally.
- App and core both require `sdk: ^3.11.5`.

## OHOS

- `ohos/build-profile.json5`: `runtimeOS` HarmonyOS, `targetSdkVersion` 26.0.0,
  `compatibleSdkVersion` 5.1.0(18). Signing material points to `D:/Keystore` with
  DevEco-encrypted passwords. None of it exists on a hosted runner.
- The root `build-profile.json5` is strict JSON and can be edited with a JSON parser.
- `ohos/entry/libs/arm64-v8a/libqfli_py.so` is tracked. `ohos/entry/build-profile.json5`
  selects arm64-v8a only. A HAP build needs no native compilation.
- Fork tooling (`packages/flutter_tools/lib/src/ohos`):
  - SDK lookup reads `DEVECO_SDK_HOME`, then `HOS_SDK_HOME`. A valid SDK has
    `<sdk>/default/sdk-pkg.json`. Node is expected at `<sdk>/../tool/node` on Linux.
  - `flutter build hap` accepts `--target-platform ohos-arm64` and `--[no-]codesign`.
  - `checkOhosSignedInfo` fails only when codesign is on and `signingConfigs` is an empty list.
  - The tool writes `ohos/package.json` and runs `npm install` for `flutter-hvigor-plugin`.
- Huawei command-line tools need a signed-in download. `ErBWs/setup-ohos@v2` installs a
  redistributed copy from `ErBWs/ohos-sdk` releases. Release `26.0.0.821` has Linux amd64 assets.
  The action runs `gh release download`, joins split parts, checks the release's own SHA256
  file, adds `command-line-tools/bin` and `tool/node/bin` to `PATH`, and exports
  `HOS_SDK_HOME=~/ohos-sdk/command-line-tools/sdk`. Outputs: `sdk-version`, `api-version`.
  It passes `github.token` to `gh`. Linux needs `libgl1-mesa-dev`.
- The checksum comes from the same release as the archive. It does not prove Huawei origin.

## Platform projects

- Android: `android/app/build.gradle.kts` pins NDK 27.0.12077973 and CMake 3.22.1, builds
  three ABIs, and signs release with the debug key. Gradle 8.14, AGP 8.11.1, Kotlin 2.2.20, Java 17.
- Linux: `BINARY_NAME` is `qfli_python`, application ID `com.azurekiln.qfli.pyflow`.
- Windows: `BINARY_NAME` is `qfli_python`. `native/desktop/CMakeLists.txt` has an MSVC branch
  requiring MSVC 19.28+. `native/PLATFORMS.md` records MSVC as unverified; only MinGW was run.
- iOS and macOS: no Podfile is tracked. Flutter generates one on first build.
  `native/pubspec.yaml` declares FFI plugins for windows, linux, ios and macos.
  A full Flutter app has never been built for Linux, macOS or iOS.
- Hosted Mac: the earlier task found `macos-15` ARM runners queued for over eleven minutes.
  `macos-15-intel` with Xcode 16.4 received runners.

## Conventions from the earlier CI task

- Hosted runners, `contents: read`, bounded timeouts, 14-day artifact retention.
- Each artifact carries `SHA256SUMS`, `BUILD_INFO.txt`, `LICENSE` and `LICENSE-MicroPython`.
- Commits use Conventional Commits. The user requires commits without assistant attribution
  and a check for its absence before every push.
