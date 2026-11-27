# Native CI contract

## 1. Scope / Trigger

Apply when changing .github/workflows/native-build.yml, native-ohos.yml, native-apple.yml or their
native build helpers. This is native-only GitHub-hosted CI, independent of Flutter
and adjacent shared-core repositories. See native/CI.md for user instructions.

## 2. Signatures

```text
sh native/desktop/build.sh
QFLI_APPLE_TARGET=<ios|macos> bash native/tools/ci_apple_build.sh
OHOS_SDK_NATIVE=<native-sdk> QFLI_OHOS_ABI=<arm64-v8a|x86_64> bash native/tools/ci_ohos_build.sh
python tool/python_native_provenance.py capture|finish|verify <existing arguments>
```

## 3. Contracts

- Use hosted runners, contents:read permissions, bounded job timeouts and exact ABI names.
- Selected publication targets are Android, OHOS, iOS and macOS. Existing compiler
  toolchains are used to build the project's runtime libraries, not rebuilt themselves.
- Pin Android NDK 27.0.12077973 and keep static C++ / 16 KiB ELF checks.
- Pin the official OHOS SDK bundle and checksum. Record native SDK version/API and
  source commit. An OpenHarmony SDK build does not establish HarmonyOS device acceptance.
- Apple/Android read tracked embedding inputs. OHOS initializes only the pinned
  MicroPython submodule and regenerates embedding inputs with the target compiler.
- Complete capture/build/dependency/finish/verify for one OHOS ABI before starting
  another ABI, because regeneration changes the shared embedding package.
- Upload only passing target outputs, SHA256SUMS, BUILD_INFO.txt and small reports.
  Set 14-day artifact retention. Never upload SDKs, CMake trees or private credentials.
- Include root GPL-3.0 LICENSE and the pinned upstream LICENSE-MicroPython in artifacts.
- QFLI_PY_LIBRARY_TYPE accepts SHARED (default) or STATIC. iOS requires STATIC;
  desktop default behavior stays shared. Keep common source selection in one CMake target.
- Use Xcode SDKs with explicit deployment minimums: iOS device13/simulator14,
  macOS ARM64 11/x86_64 10.15. Inspect the actual Mach-O platform per slice.
- Select the hosted Mac architecture explicitly. Record `runner_arch` in build
  metadata; runtime tests cover that architecture, while the other macOS slice is
  compiled and inspected. The workflow currently uses `macos-15-intel` with Xcode 16.4.
- Migration publication uses the orchestra push-gate file. Recheck that its
  selected remote has exactly the canonical GitHub push URL. Never invoke a
  direct push or allow a remote with multiple push destinations.
- Reusable OHOS exports `arm64-artifact-id`. The consumer downloads that exact
  ID and verifies it before copying the library. Require equality of repository,
  HEAD/tree, run ID, attempt, MicroPython gitlink and ABI. Reject unlisted files,
  symlinks, missing checksums, incomplete provenance and mismatched ELF headers.
- A consumer-only rerun cannot reuse a previous-attempt native artifact. Rebuild
  producer and consumer in the same attempt. Do not relax attempt matching.
- See [App CI](./app-ci.md) for platform package/evidence and core input contracts.

## 4. Validation & Error Matrix

| Condition | Required outcome |
| --- | --- |
| C smoke/debugger failure | Target fails; no passed library upload |
| SDK checksum mismatch | Stop before extracting or executing SDK tools |
| Unexpected ELF dependency/alignment | Target fails |
| OHOS source/tool/SDK drift | Provenance fails; no passed library upload |
| One OHOS ABI fails | Other ABI may complete; overall job still fails |
| Cross-compilation passes | Build evidence only; device gate remains separate |

## 5. Good / Base / Bad Cases

Good: verify ABI members, SHA256 and source/toolchain metadata on the hosted runner;
retrieve only small evidence metadata locally, not full libraries/packages.
Base: the Mac debugger suite loads the exact dylib that will be uploaded.
Bad: call a self-hosted local build a cloud build that saves local disk space.

## 6. Tests Required

The private MSVC `unistd.h` compatibility header supplies `<io.h>` and
`<stdio.h>`. MicroPython stream code includes `unistd.h` and uses standard
`SEEK_SET`/`SEEK_CUR`; retain those definitions without patching regenerated
vendor C files or suppressing compiler errors.

Build CocoaPods target configuration in a local hash and assign it through
`spec.pod_target_xcconfig = config`. The attribute writer does not imply a
supported getter. Add platform exclusions to the local hash before assignment;
preserve compiler, header, linker and deployment settings. Validate both Apple
package jobs after changing their shared helper.

Run actionlint and Bash syntax checks on GitHub-hosted runners. Observe cloud job
results. Do not install tools, build, test, analyze or download packages locally.
Follow [Portable Workspace](../guides/portable-workspace.md).
Check ZIP members, digests and ELF/Mach-O machine identities for published outputs.
Keep native runtime tests on executable host targets. A successful YAML parse alone
is not a successful build. Existing unrelated Flutter/device acceptance remains open.

Resolve temporary test roots with Path.resolve() before comparing paths returned by
the native runtime. Hosted Windows TEMP can contain an 8.3 alias such as RUNNER~1;
macOS /var may resolve to /private/var. Preserve path equality assertions and resolve
the fixture root instead of weakening assertions or altering native paths.

## 7. Wrong vs Correct

Wrong: ship an iOS dylib with a macOS platform identifier as an iPhone library.
Correct: compile with the matching iPhoneOS/iPhoneSimulator SDK and package distinct
device and simulator slices in an XCFramework. Inspect platform and architecture metadata.

Wrong: delete all ohos/entry/libs files because .gitignore mentions that directory.
Correct: check git ls-files and preservation evidence. The migration untracks
the inherited ARM64 library only after verified hosted replacement and an
independent backup, while retaining both local copies. Require a clean hosted
checkout of the post-untracking commit to regenerate and package the library.
