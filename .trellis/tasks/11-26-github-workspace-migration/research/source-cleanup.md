# Source cleanup procedure and preservation holds

## Authorization and prerequisites

This migration inventories cleanup only. No directory, cache, image or WSL
distribution has been deleted or unregistered. Do not execute deletion recipes
while migration acceptance is incomplete.

Before any later cleanup, verify all of the following with the owning
coordinator: source/main, live GitHub/main and destination/main agree; normal
Git status is empty in both copies; reviewed authored recovery and portable
Trellis progress are committed; required hosted jobs/artifacts passed; destination
Codex acknowledged ownership; private/generated preservation holds have an
independent backup. A clean Git status does not prove ignored files disposable.

Source root: `D:/MyNewProjects/qfli_python`.
Destination root: `E:/MyNewProjects/QFLIProjects/qflistudio-python`.
Backup root: `D:/MyNewProjects/_migration-backup/qflistudio-python-20261127`.

## Output candidates for a later owner-approved cleanup

| Exact source-relative path | Required review before deletion |
| --- | --- |
| `.dart_tool/` | Generated Flutter metadata only; preserve no authored recovery here |
| `android/.gradle/` | Gradle cache; no local builds should recreate it |
| `android/app/.cxx/` | Generated native build intermediates |
| `native/build/` | Generated native builds; record any unique reports before cleanup |
| `linux/flutter/ephemeral/` | Generated Flutter/plugin tree |
| `windows/flutter/ephemeral/` | Generated Flutter/plugin tree |
| `macos/Flutter/ephemeral/` | Generated Flutter tree |
| `ios/Pods/`, `macos/Pods/` | Restored CocoaPods outputs; preserve authored lockfiles |
| `ohos/.hvigor/`, `ohos/oh_modules/`, `ohos/build/` | Generated OHOS caches/dependencies/build outputs |
| `ohos/entry/build/`, `ohos/entry/oh_modules/` | Generated entry outputs; retain source/resources |
| Individual `__pycache__/`, `.pyc`, logs | Classify by exact path; preserve cited historical evidence |

Resolve each existing path to an absolute path inside the source root. Check
`git ls-files` and authored ignored-source inventory before any recursive action.
Use one PowerShell operation with `-LiteralPath` and the verified path; do not
compose deletion commands through another shell. This document intentionally
does not execute or authorize those future operations.

## Explicit exclusions

- Keep root `build/`: it contains authored scripts, patches, content snapshots,
  release evidence and private monitor exports. Do not blanket-delete it.
- Keep `.git/`, all worktrees, source files and portable Trellis files until
  acceptance and handoff. Do not use `git clean` or `reset --hard`.
- Keep the local `ohos/entry/libs/` original and its independent backup. The
  inherited ARM64 library was removed from the Git index after hosted
  replacement passed in app-OHOS run 45961737696, attempt 1. No local binary
  was deleted. Require the post-untracking commit to pass a fresh hosted
  app-OHOS run before migration acceptance; any later cleanup is separate.
- Keep ignored archive snapshots/review tools and cited logs until their
  preservation disposition is recorded. Private dialogue stays unopened and
  outside Git. See `recovery/README.md` for reviewed source copies.
- Keep shared SDK/package caches outside this repository. Python does not own
  their deletion. The destination must never create build/test outputs.

## WSL inventory from planning

All listed distributions were stopped at the planning snapshot. Recheck
registration metadata without starting WSL before any later owner decision.
File lengths are not measured reclaimable disk space.

| Distribution | Registered/image path | Observed image bytes | Owner |
| --- | --- | ---: | --- |
| Ubuntu | `D:/WindowsExt/Subsystem/Ubuntu/Ubuntu_2204.1.7.0_x64`; actual image unresolved | Unknown | User/global owner |
| qfli-terminal-test | `D:/MyNewProjects/qflistudio/.artifacts/terminal-runtime-test/ubuntu/ext4.vhdx` | 19723714560 | Terminal/product coordinator |
| qfli-terminal-al3-clean | `D:/MyNewProjects/qflistudio/.artifacts/terminal-runtime-test/al3-clean/ext4.vhdx` | 13742637056 | Terminal/product coordinator |
| qfli-terminal-al3-test | `D:/MyNewProjects/qflistudio/.artifacts/terminal-runtime-test/al3/ext4.vhdx` | 7114588160 | Terminal/product coordinator |
| qfli-java-build | `D:/MyNewProjects/qfli_java/build/wsl/qfli-java-build/ext4.vhdx` | 84817215488 | Java/product coordinator |

Python owns none of these images. Do not start, terminate, unregister, move or
delete them as part of Python migration. WSL deletion has no Git rollback.

## Inherited native library preservation

The original `ohos/entry/libs/arm64-v8a/libqfli_py.so` has 2,553,760 bytes and
SHA256 `3d00d2f0b907e29427fc598d7286390e1eababad614b49be626b2636edabb7ff`.
Its independent copy and manifest live under
`_migration-backup/qflistudio-python-20261127/inherited-native/` outside Git.
The original remains ignored in the source workspace. The hosted consumer
requires the exact native artifact, verifies provenance, copies it, compares
the copy, and checks its loadable segments in the HAP. There is no fallback
to the inherited file. See [first hosted evidence](hosted-0bf2f38.md).
