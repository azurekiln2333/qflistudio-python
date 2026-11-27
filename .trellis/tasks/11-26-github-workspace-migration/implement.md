# Execution plan

## Current execution checkpoint, November 28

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

## Target continuation, 2026-11-27

The accepted handoff is `7fe56e7b0574d113cc8839ec667108c70d4f3a77`, tree
`13ca36761b242c108646a580e161d01314e72336`. Migration parity and handoff are
complete for that snapshot. The 21:25 brain ruling unfreezes source only for
this repair and restores it as the sole writer and gate checkout. Target keeps
its original patch and waits for gate PASS before a retained stash and ff-only
pull. Target commits and gate routing to the target are forbidden.
The final result is eight of nine workflows and fifteen of sixteen jobs passing.
Windows checks fail. All six package inspections passed; CI acceptance is open.

- [x] Read the final receipts and bounded source/history triage.
- [x] Define the repair in [target-windows-repair.md](research/target-windows-repair.md).
- [x] Repair stdlib checkout bytes and hosted diagnostics; runtime proof pending.
- [x] Repair canonical compiler-path comparison with unsaved-source regressions.
- [x] Complete bounded static review and update portable evidence/contracts.
- [ ] Commit reviewed source paths on main and request exact-SHA gate publication.
- [ ] After gate PASS, target stashes with `python pre-ff repair copy`, retains
  the stash, pulls ff-only, compares HEAD/tree and acknowledges the new snapshot.
- [ ] Record hosted validation at the repaired revision and any remaining limits.
- [ ] Complete portable closure and done evidence when acceptance permits it.

Keep core at the published pin. No local dynamic validation or cleanup deletion.

## Current execution authority, 2026-11-27

The brain corrected the earlier pause report: only the low-memory scheduler
loop stopped; the push gate remains available and is processed per request.
The user explicitly directed source commit on main and an exact-SHA gate request.
The old blocked status is archived. Proceed with reviewed source publication
through the gate, hosted validation and destination comparison. Direct pushes
and cleanup deletion remain forbidden. Publication alone is not acceptance.

The 18:50 ci-decoupled ruling supersedes the ordering below: synchronize the
published snapshot, compare clean copies and obtain destination acknowledgment
without waiting for CI. Record migrated.json separately from done.json. One Pi
observes CI; retry infrastructure-only failed jobs once, then repair repeated
configuration failures. Migration-caused code/dependency failures still require
source fixes and a new gate request. Never interpret migrated.json as CI PASS.

## Phase 1: review gate

- [x] Confirm source/destination paths and Herdr identities.
- [x] Obtain task-creation consent and create planning artifacts.
- [x] Dispatch four read-only pi audits using `gpt-6.1-sol`.
- [x] Consolidate worker evidence and state all unresolved external gates.
- [x] Complete PRD convergence and curate both context manifests.
- [x] Present final planning summary and receive implementation approval (user, 2026-11-27).
- [x] Run `task.py start` only after that approval.

## Phase 2: source and workflow implementation

1. [x] Recheck worker/pane identities and Git status. Assign disjoint files before
   dispatching implementers; tell every worker to preserve other agents' work.
2. [x] Preserve the current dirty source set and all portable progress. Review
   ignored files, tracked binaries and sensitive configuration explicitly.
3. [x] Write the cloud-only agent policy. Narrow ignore rules and add portable
   instructions/specs/progress/helpers. Exclude runtime and private session state.
4. [x] Reconcile the canonical shared-core path with every CI and helper reference.
   Coordinate a published core SHA and pin it for hosted validation.
5. [ ] Complete the existing six-platform packaging work and missing hosted-test
   gates. Move checksum/package verification onto runners. Prove generated
   binary replacement before removing any tracked native delivery output.
6. [x] Fetch live remote heads into isolated remote namespaces. Review unique
   commits and merge reviewed work onto the candidate branch without force.
7. [x] Run read-only diff, static syntax, sensitive-file and staged-inventory checks.
   Review complete changes with the pi workers. No local build or tests.
8. [x] Commit explicit reviewed paths using Conventional Commits without assistant
   attribution. Inspect outgoing commit messages before each push.
9. [x] Fast-forward local main and submit its SHA through the orchestra push gate.
   Recheck the sole GitHub origin push URL first. Observe hosted runs, fix actual
   failures within scope, and repeat cloud validation when changes require it.
10. [ ] Record exact run/commit/artifact evidence. Do not substitute workflow presence
    for passing native, Flutter, package or test jobs.

## Phase 3: integration and comparison

First publication `0bf2f3805966d2c4381612dd17250b17d7a94237` passed the gate.
Its initial hosted failures are recorded in `research/hosted-0bf2f38.md`;
corrective source and exact-new-SHA validation remain in progress. Core-last
authority requires retaining published core 476a30a for this consumer wave.

1. [ ] Verify all available local/remote branch work is included or record a concrete
   blocked branch. Do not claim all remotes inspected while one is unreachable.
2. [ ] Verify the gate-published main ref and exact-SHA hosted acceptance. The
   newer unified directive requires publication before hosted runs. Any new
   tested-code SHA requires its own validation before destination handoff.
3. [ ] Commit final portable progress and evidence. Confirm source status is clean.
4. [ ] Confirm destination has no new authored changes and only GitHub remotes.
5. [ ] Pull destination using fast-forward-only semantics. Do not reset local work.
6. [ ] Compare both heads/trees, tracked file inventory/content, portable Trellis
   inventory, and gitlink metadata. Record expected line-ending differences.
7. [ ] Recheck that no new build/test outputs appeared in the destination.
8. [ ] Send a Herdr handoff to the verified destination Codex. Require its read-only
   acknowledgement before transferring finishing responsibility.
9. [ ] Deliver scoped source-output cleanup instructions and preservation holds.
   Inventory only: do not delete source/output files or unregister WSL. Leave
   later WSL/global-cache decisions to the named product-wide coordinator.

## Local validation allowed

- `git status --porcelain=v1 --untracked-files=all`
- `git diff --check`, `git diff --cached --stat`, explicit staged file inventory
- Read-only ref, ancestry, tree, gitlink, file-hash and ignore-rule checks
- Small static YAML/JSON/text parsing with Python bytecode disabled
- `python scripts/ste-lint-zh.py <edited-Chinese-file>` when applicable
- Read-only `gh` status/run/job/artifact metadata; no full package downloads

Never run `flutter test`, `flutter analyze`, native tests, `cmake`, `gradle`,
`hvigor`, build scripts, dependency installers, or emulator/device operations
locally. All dynamic validation is dispatched to GitHub-hosted workflows.

## Stop and recovery conditions

- Unreachable remote: record exact endpoint and error, retry boundedly, preserve
  refs and do not mark complete.
- Concurrent authored changes: coordinate through Herdr; do not overwrite.
- Pi concurrency limit: inspect, retry, then compact/new session for turn limits;
  switch to `deepseek-v4.1-flash` only when requested recovery is exhausted.
- CI/signing limitation: preserve failing-step evidence and obtain any genuinely
  missing credential/user decision. Do not weaken runtime/ABI acceptance.
- Destination divergence: retain both histories and review before integration.
- WSL/shared cache: no deletion without an identified owner and preservation proof.

## Completion evidence

Record branch coverage, GitHub/source/destination commit/tree IDs, clean status,
portable-progress inventory, submodule contract, cloud deliverables and remaining
device/signing gates, worker reviews, Herdr acknowledgement, and cleanup boundaries.
The destination coordinator owns final wrap-up after handoff; unfinished product
tasks retain their true status.
