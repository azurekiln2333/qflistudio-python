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

## Post-untracking hosted evidence and final inventory hold

At accepted commit `7fe56e7b0574d113cc8839ec667108c70d4f3a77`, tree
`13ca36761b242c108646a580e161d01314e72336`, app-OHOS run `45990059939`,
attempt 1, passed native production and HAP packaging. HAP inspection job
`140476769083` passed exact-source handoff, package entries, bundle name, ABI
set and AArch64 library checks. This supplies the post-untracking hosted
regeneration evidence required above. Its native producer archives are
`15193597000` and `15192873365`; the separate standalone OHOS archives are
different outputs. See [the exact-SHA ledger](hosted-7fe56e7.json).

This result does not release the original library or backup. The accepted
handoff records 53 verified opaque preservation files and 214 historical
candidate files with backups. Originals, source `.git`, the retained candidate
branch and repair stash, root `build/`, recovery archives, private backups and
shared caches remain preserved. This update relies on the completed inventory
and preservation audit; it does not rescan private content or backups.

Source/target migration parity and ownership transfer are complete for the
accepted snapshot. Windows checks still fail, and GUI/device/signing acceptance
is not established. Cleanup remains inventory-only even after any later CI
repair. Python owns none of the five listed WSL distributions. No deletion,
movement, WSL startup or unregister is authorized by this evidence update.

## Saved target repair and post-publication stash

The 21:25 ruling requires retaining the target binary patch and its three
untracked-file copies. Patch SHA256 is
`fe4276d74490a7ddfc185f6ad70b027d272af463b0634f6a4866f197ff36fa09`.
The external backup manifest binds all paths and hashes to base `7fe56e7`.
Source applies and reviews this copy; target does not commit or discard it.
After source gate PASS, target creates `python pre-ff repair copy` with
`git stash push -u`, retains that stash permanently for this migration, then
pulls ff-only and compares HEAD/tree. Record the resulting stash object ID
in the external progress receipt; it does not exist yet at this source review.
The existing source stash and every earlier preservation hold remain intact.

After gate publication of `dd2b0dbb2a79cf3cdb54bd19bf092f9ec1fa54cb`, the
target completed that stash and ff-only pull. Retain target stash object
`6eb824ccd666b77707445b0773c83e26158b8bc3`, named `python pre-ff repair copy`.
It preserves 18 tracked repair paths and three untracked files. The target
acknowledged the exact commit/tree and clean status; independent read-only
metadata confirmed the stash. Never drop it. No cleanup was performed.

The full tracked comparison at that snapshot found expected EOL-only
differences, including ten stdlib assets that retained old CRLF checkout bytes
after the attribute-only update. Their normalized contents match, but their
raw manifest hashes do not. Keep this separate from clean Git status. No target
refresh was performed during inspection; the source coordinator requested a
bounded ruling before any target refresh. This caveat does not authorize
discarding target work, changing Git history or deleting preserved files.

## Partial target refresh preservation

The first bounded checkout-index refresh failed raw-byte acceptance. The
subsequent exact-blob operation stopped after seven writes, before statistics.py.
Both failed receipts, private raw backups and repair stash remain preserved.
No all-ten-byte parity or cleanup approval follows from those attempts.

The November 28 02:45 ruling requires a binary patch named
`target-partial-refresh-0245.patch` in the existing private backup root, then
a retained stash named `python failed partial refresh copy`. Record its object
ID in the external cleanup receipt once the target owner reports it. Never
drop that stash or `6eb824ccd666b77707445b0773c83e26158b8bc3`. Target resumes
only by ff-only pull from the gate-published source. Source, original backups,
root build contents, Git refs and shared WSL holds remain inventory-only.

## Target cleanup after partial refresh stop

The target owner completed the November 28 target-clean ruling at published
`4504f01ad5414e9108ca397b02a003b37fd3546f`, tree
`69264e83e835429c9c245c05ea151a259fa62127`. The target remains clean on `main`
and tracks only the GitHub origin. The owner preserved an empty binary patch at
`D:/MyNewProjects/_migration-backup/qflistudio-python-20261127/target-partial-refresh-0245.patch`
with SHA256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`.
The seven partial-refresh worktree changes produced no diff output, so the patch
is empty even though the seven files were modified by the earlier stopped write.

Retained target stash `c74ed424491c84f9e7ed9d278f322fa322b33675` is named
`python failed partial refresh copy`. Retain it permanently with the existing
`6eb824ccd666b77707445b0773c83e26158b8bc3` stash named `python pre-ff repair copy`.
The target performed no further byte refresh, source copy, commit or cleanup.
Raw parity is still open for `statistics.py`, `string.py` and `textwrap.py`.
Their normalized content matches the pinned source, but their checkout bytes
remain CRLF and fail the committed manifest hashes. Source remains the only
writer and gate owner. The target may only pull later gate-published source with
`--ff-only` after gate publication and coordination.
