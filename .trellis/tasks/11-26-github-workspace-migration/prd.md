# GitHub source reconciliation and clean workspace migration

## Current migration checkpoint, November 28

The gate-published d55fc12 snapshot has successful nine-workflow / sixteen-job
hosted results and clean exact-SHA target parity. The current source follow-up
only adds LF/hash comments to string.py and textwrap.py, their manifest digests,
and provenance/evidence documentation so the target can pull new blobs. ASTs
and assertions are unchanged. Source remains sole author/gate, target only
pulls ff-only, both repair stashes remain retained, and cleanup is inventory-only.

Before completion, require the new exact SHA's gate PASS, target clean SHA/tree
ACK, all ten actual asset hashes and hosted nine-workflow artifact evidence.
Record final status externally without changing the already validated SHA.
The following sections retain historical decisions and checklist snapshots;
current evidence is in research/execution-evidence.md and the external receipts.

## Goal

Preserve authored source and portable Trellis progress in GitHub `main`.
Migrate the Python product to its verified E-drive clone.
Run all future builds and tests on GitHub-hosted runners.

## Current authority after accepted handoff

The target accepted commit `7fe56e7b0574d113cc8839ec667108c70d4f3a77`, tree
`13ca36761b242c108646a580e161d01314e72336`, after the fast-forward-only pull
and clean two-copy comparison. The target prepared the two Windows repairs.
The 21:25 brain ruling classifies them as migration-caused and unfreezes source
for this repair only. Source is the sole writer and gate checkout: apply the
saved target patch, complete review, commit main and submit the exact SHA.
Target keeps its dirty repair copy until gate PASS, then retains a named stash,
pulls ff-only and acknowledges the new SHA/tree. Earlier ownership and freeze
notices below describe historical stages. Python still counts as migrated for
the core-release decision; repaired hosted acceptance remains open.

All nine workflows concluded, with eight successes and one failed checks
workflow. Fifteen of sixteen jobs succeeded. All six package inspections passed.
Windows checks failed asset-digest and compiler-path preflight cases after the
long-path restore repair. CI acceptance and final task closure remain open.
See [the exact-SHA ledger](research/hosted-7fe56e7.json) and
[the target repair plan](research/target-windows-repair.md).

Retain core `476a30acee21dc486ee2849dd8064a7be665e4d5`; a future core bump is
a separate task. All validation stays cloud-only. Cleanup remains inventory-only.

## Confirmed Background

- The user approved task creation and planning on 2026-11-26.
- The user approved implementation on 2026-11-27.
- Source: `D:\MyNewProjects\qfli_python`.
- Destination: `E:\MyNewProjects\QFLIProjects\qflistudio-python`.
- The singular path `E:\MyNewProjects\QFLIProject` does not exist.
- GitHub repository: `azurekiln2333/qflistudio-python`.
- Both clones initially resolve to `a2f9e759c5cfeb431fb25649432e5a7c55235511`.
- The source initially has 18 dirty status entries on `ci/app-packages-20261117`.
- The destination initially has clean `main` and GitHub-only `origin`.
- Source `origin` has five push URLs. Plain `git push origin` is unsuitable.
- Existing task `11-17-github-app-packages` owns incomplete packaging work.
- `pubspec.yaml` uses sibling `../qfli_studio_core`. The E-drive sibling is
  named `qflistudio-core`; clone completeness must resolve this contract.
- Four Herdr workers completed read-only audits. Evidence is recorded in
  `research/planning-evidence.md`; mutable facts must be rechecked before writes.

## Requirements

- R1: Audit every local branch and every configured remote's advertised heads.
  Review unique work before integrating valid changes into GitHub `main`.
  Record unreachable remotes and unresolved branches as incomplete gates.
- R2: Preserve authored code and portable project instructions, tasks, research,
  specs, workflow, and progress journals. Exclude credentials, private sessions,
  machine state, caches, generated files, and build/test outputs.
- R3: Compare final commits, trees, tracked file content, portable progress,
  and submodule revisions across GitHub and both clones. Both clones must have
  empty normal Git status at final handoff.
- R4: Audit and complete hosted native, Flutter, automated-test, and six-platform
  packaging workflows. Record run IDs, exact tested commits, artifacts, signing
  state, and any device-validation limits.
- R5: Run no local build, compilation, dependency installation, test suite,
  emulator, or package download. Permit Git reads, file/hash comparison, and
  small static text checks. Persist this policy in agent instructions.
- R6: Keep only GitHub remotes in the destination. Pull after source review.
  Document a reproducible shared-core and submodule checkout contract.
- R7: Use the four source pi panes through Herdr. Prefer `gpt-6.1-sol`.
  Inspect and retry concurrency failures, then compact or restart sessions
  for turn limits. Fall back to `deepseek-v4.1-flash` only after recovery fails.
- R8: Hand off through Herdr to the verified destination Codex after the pull
  and comparison. Include evidence, unresolved gates, and cleanup steps.
- R9: Inventory generated directories and WSL images before cleanup. Prove
  source preservation first. Establish ownership before deleting shared WSL
  data or caches. Deliver exact scoped cleanup steps.
- R10: Own only this Python repository. Coordinate shared dependencies through
  Herdr. Preserve sibling repositories and other agents' edits.

## Acceptance Criteria

Completed migration criteria below refer to the accepted `7fe56e7` snapshot,
not later target work. R2 records the bounded candidate and publication-gate
review; it does not claim an exhaustive secret audit of all Git history.
The unfinished packaging task keeps its independent acceptance requirements.

- [x] R1: A remote/branch inventory records live heads, reachability, and unique work.
- [x] R1/R2: Reviewed source and portable progress are reachable from GitHub main.
- [x] R2: Staged and committed files contain no build outputs or secrets.
- [x] R3: Source main, GitHub main, and destination main agreed with clean status at the accepted handoff.
- [x] R3/R6: File, progress, and submodule checks are recorded for both clones.
- [ ] R4: Every claimed deliverable has successful cloud-run and artifact evidence.
- [x] R4: Signing, device, remote, and failed-CI limits remain explicit.
- [x] R5: Agent rules forbid local builds/tests; no such commands ran in this task.
- [x] R6: Destination fetch/push URLs point only to GitHub.
- [x] R7/R8: Herdr worker findings and destination acknowledgement are recorded.
- [x] R9: Cleanup identifies exact paths, prerequisites, ownership, and exclusions.

## Out of Scope

- Editing other products or shared-core implementation; changing the native ABI.
- Force pushes, loss of unique commits, and unreviewed branch deletion.
- Committing outputs, credentials, private session logs, or WSL disks.
- Store publication or claims of signed/device readiness without evidence.

## Decisions and Implementation Gates

- GitHub is the publication target. Audit other remotes for unique work.
- The canonical sibling is `qflistudio-core`; the Dart package name is unchanged.
- Preserve prior no-signing-secret decisions. Unsigned iOS/OHOS packages and
  macOS ad-hoc signing remain explicit delivery limits.
- The root `build` directory contains potentially authored recovery material.
  Classify and preserve it before deleting generated output.
- Identified WSL images belong to other products. Coordinate their owners
  through Herdr before deletion; this task cannot infer their preservation.
- New hosted tests and package runs must validate the actual final source.
  Existing native green runs do not validate uncommitted work.
- Implementation is approved and the task is `in_progress`.
- Source coordinator Codex `w50:p1` owns serialized Git operations. Four Pi
  workers `w50:p2` through `w50:p5` use disjoint implementation/review scopes.
  Destination Codex `w6T:p1` acknowledged clean-baseline hold; core `w63:p1`
  coordinates the shared dependency independently.
- The brain corrected the earlier pause report on 2026-11-27: only the scheduler
  loop stopped. The push gate remains available per request. Commit the reviewed
  candidate on main and request exact-SHA publication. Direct push and cleanup
  deletion remain forbidden; destination pull still requires published evidence.
