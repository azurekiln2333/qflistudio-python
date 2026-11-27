# GitHub-hosted app installer builds for six platforms

## Goal

Build the QFLIPyFlow app into installer packages for Android, iOS, OHOS, Linux, Windows
and macOS on GitHub-hosted runners. Publish each package as a downloadable Actions artifact.
The user gets installable or re-signable packages without running local app builds.

## Background

- The user approved task creation on 2026-11-17 and asked for the result to be pushed to CI.
- Existing workflows build native libraries only. See `research/findings.md`.
- User decisions on 2026-11-17:
  - D1: Build the OHOS HAP on a hosted runner with the third-party action `ErBWs/setup-ohos`,
    pinned to a commit SHA, using command-line tools 26.0.0.821.
  - D2: Configure no signing secrets in this task.
  - D3: Push to a dedicated CI branch on GitHub first. Merge to `main` and push all remotes
    only after the builds pass.
  - D4: Commit messages follow Conventional Commits and carry no assistant attribution.
    Confirm its absence before every push.
  - D5: Use sub-agents where they speed up the work.
- User decisions on 2026-11-25:
  - D6: Build and test on GitHub-hosted runners only. Run no build, compile or test on the
    local machine. Local checks are limited to reading files and static parsing.
  - D7: Use four `pi` worker processes for the review. Use no Claude Code sub-agents.
  - D8: Push task progress and project progress to GitHub. Check every branch,
    then merge it into `main`.

## Migration execution overrides (2026-11-27)

The approved `11-26-github-workspace-migration` task consumes this work.
Its execution rules supersede historical D3 where they differ: publish only to
GitHub through the gate, never fan out through source origin. Publish the reviewed
main candidate first; require exact-SHA hosted acceptance before completion.
All checksums/package-content verification run on hosted runners; do not download
full packages locally. The migration's hosted analyzer/test gates also apply.
Signing/device limits and independent platform acceptance remain unchanged.

## Requirements

- R1: Use GitHub-hosted runners only. Add no self-hosted runner.
- R2: Produce one package set per platform:

  | Platform | Package | Signing state |
  | --- | --- | --- |
  | Android | release APK with three ABIs | debug key, installable |
  | OHOS | release HAP, arm64-v8a | unsigned, needs signing before install |
  | Linux | `.deb` and `.tar.gz`, x64 | unsigned |
  | Windows | setup `.exe` and portable `.zip`, x64 | unsigned |
  | macOS | `.dmg` | ad-hoc, not notarized |
  | iOS | `.ipa` | unsigned, needs re-signing before install |

- R3: Build every platform with the pinned Flutter OHOS SDK `3.41.10-ohos-1.0.1`
  and a pinned commit of `qflistudio-core`.
- R4: Each artifact carries the package, `SHA256SUMS`, `BUILD_INFO.txt`, `LICENSE`
  and `LICENSE-MicroPython`. `BUILD_INFO.txt` names the app commit, core commit,
  Flutter version, toolchain versions and signing state. Retention is 14 days.
- R5: Each job inspects its package before upload. A failed inspection uploads nothing.
- R6: Workflows use `contents: read`, bounded timeouts and no repository secrets.
  Pin the third-party OHOS action to a commit SHA and assert the installed API level.
- R7: Workflows run on push and pull request for relevant paths, and on manual dispatch.
- R8: Keep the three existing native workflows and the app's runtime behavior unchanged.
  Build-system fixes needed for a hosted build are in scope. Native ABI changes are not.
- R9: Document where to download each package, its signing state and its limits.
- R10: Deliver per D3 and D4.
- R11: Run the repository's automated tests on GitHub-hosted runners in their own workflow.
  List each test that needs a device, a signing key or a local tool, and the reason it stays out.
- R12: Before the merge, list every local file that GitHub does not hold.
  State whether the user can delete the local copy without loss.

## Acceptance Criteria

- [ ] GitHub records a successful run of each platform job for the final commit.
- [ ] Each of the six artifacts is downloadable and contains the files named in R4.
- [ ] Hosted package verification confirms payloads match `SHA256SUMS`.
- [ ] The APK contains `libqfli_py.so` for three ABIs and passes signature verification.
- [ ] The HAP contains `libs/arm64-v8a/libqfli_py.so` and the Flutter engine library.
- [ ] The Linux and Windows packages contain the app binary and the `qfli_py_ffi` library.
- [ ] The DMG holds a universal `.app`. The IPA holds an arm64 `Payload/*.app`.
- [ ] No workflow references a secret. The OHOS action reference is a 40-character SHA.
- [ ] No commit pushed by this task contains assistant attribution.
- [ ] The coordinator uses the available unified migration push gate for main-first exploratory
      validation. No direct push, mirror publication, branch/ref deletion or file deletion is allowed.
- [ ] Exact-SHA hosted acceptance is recorded before completion: the final hosted package,
      analyzer and test results identify the exact submitted app SHA and full lowercase core SHA.
- [ ] A platform that cannot pass is reported with its failing step and evidence.
      It is not reported as delivered.

## Out of Scope

- Signing secrets, store-ready signing, notarization, AAB and App Store packages.
- GitHub Releases, version tagging and store upload.
- Device or emulator installation and runtime acceptance.
- Local `flutter analyze`. The approved migration task adds a hosted analyzer gate.
- Changes to the native runtime ABI or to `qflistudio-core`.
- Deleting local build outputs.
