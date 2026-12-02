# Implementation and acceptance plan

1. Read rules and specs; verify model, workspace ownership and inventory.
2. Configure all four Pi workers and verify their footers.
3. Commit task planning. Review and commit AGENTS rules and portable metadata.
4. Branch for delivery changes. Delegate OHOS assembly, manifest/trigger review,
   and UI audit into disjoint scopes. Review each completed change and commit it
   separately with an immediate push.
5. Open a PR. Inspect gh run list and gh run view --log-failed. Repair source
   failures through reviewed commits. Run all nine workflows for the candidate.
6. Merge only when PR checks and the complete candidate workflow suite pass.
   Delete merged local/remote branches. Recycle owned temporary files/worktrees.
7. Commit portable review/evidence and dispatch any workflows needed for the
   latest main SHA. Report final immutable SHA, run IDs and job conclusions.

## Work ownership

- Coordinator: task/spec decisions, explicit-path commits, PR/merge/dispatch,
  branch inventory and final acceptance.
- Pi policy: AGENTS.md and reviewed Trellis portability metadata/spec wording.
- Pi OHOS: app-ohos.yml and new bounded APP inspection helper/hosted tests.
- Pi manifest: release-artifacts.json and missing PR triggers outside app-ohos.
- Pi UI: read-only UI audit first; edit only identified UI strings after scope ACK.
- Independent reviewer: read-only cross-layer correctness/acceptance review.

## Initial inventory

HEAD/origin/main fa3d94c5433fc1cea1d63fe0d1bc923caea3f6c8; sole GitHub origin.
Only main exists, one primary worktree, zero open PRs.
Existing dirty paths: .trellis/.gitignore, .trellis/.version and user-owned icon/.
Retained stashes: c74ed424491c84f9e7ed9d278f322fa322b33675 and
6eb824ccd666b77707445b0773c83e26158b8bc3.

## README extension ownership

Pi documentation owns the three user READMEs and docs/development.md in the
approved temporary README worktree. The coordinator reviews source facts and
relative links, commits each file separately and merges documentation after the
delivery PR. Recycle the detached worktree after acceptance. Final main hosted
validation follows all documentation commits.
