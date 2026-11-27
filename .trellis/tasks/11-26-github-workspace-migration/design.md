# Migration design

## Target continuation after accepted handoff

The target accepted the `7fe56e7` snapshot and prepared an interrupted repair.
The 2026-11-27 21:25 brain ruling makes the source the only writer and gate
checkout. The target saved a binary patch and untracked copies without changing
its worktree. Source applies and completes that bounded repair, reviews and
commits it on main, then submits the normal exact-SHA request. No target gate
route or target commit is permitted. See
[Windows repair](research/target-windows-repair.md) for byte identity, canonical
containment and hosted acceptance. After gate PASS, target preserves its repair
in a retained stash, pulls fast-forward-only and acknowledges the new SHA/tree.
Cleanup remains inventory-only.

## Scope and coordination

This task owns the Python repository and its two verified copies. It coordinates
the migration gate and consumes the existing `11-17-github-app-packages` work.
That task retains its independent platform acceptance evidence. No sibling task
is silently completed or reparented. Herdr is the only inter-agent transport.

Source coordinator: Codex `w50:p1`, `D:\MyNewProjects\qfli_python`.
Source implementation/review workers: Pi `w50:p2` through `w50:p5`.
Destination coordinator: `w6T:p1`, `E:\MyNewProjects\QFLIProjects\qflistudio-python`.
Core coordinator: `w63:p1`.

The user approved execution on 2026-11-27. The unified migration directive
restored source coordination to Codex and authorizes migration-required CI
repairs. Destination Codex acknowledged its clean baseline and is holding until
ready-to-pull evidence. Select core inputs from published GitHub refs without
editing its workspace. Recheck destination availability before Phase 3 handoff.

## Source preservation

Use Git's tracked, untracked, and ignored inventories as distinct inputs.
Classify files by purpose, not extension alone. Generated embedding headers can
be required source inputs; compiled DLL/SO/archive/package outputs are delivery
artifacts. Remove a tracked binary only after a hosted regeneration path exists.

Portable Trellis content includes project specs, task records and research,
workflow instructions, authored journals, and the helpers needed by agents.
Session pointers, raw private conversations, credentials, runtime channels,
bytecode and machine caches remain local. Narrow ignore rules must expose new
portable files without indiscriminately adding all hidden directories.

All workers inspect explicit ownership boundaries. The source coordinator owns
staging, commits, branch changes, remote writes, and destination pulls. Existing
dirty work must be reviewed and preserved before any branch operation.

## Git reconciliation

1. Inventory local refs, worktrees, stashes, submodules, remotes and push URLs.
2. Query every remote's live heads with noninteractive bounded requests.
3. During implementation, fetch required remote heads to distinct namespaces.
4. Compare ancestry and file diffs. Integrate reviewed unique work without
   replacing one branch's content with another wholesale.
5. Commit the reviewed candidate and fast-forward local `main`. Submit its full
   SHA through the orchestra push-gate file only. Source `origin` now has one
   explicit GitHub push URL because the gate resolves a remote name. Recheck
   both fetch and push URLs before every gate request. Never run a direct push.
6. The gate publishes `main` before hosted validation, as required by the newer
   unified directive. Validate that exact SHA using GitHub-hosted workflows.
   Repair failures with new commits through the same gate. Publication alone
   does not establish CI acceptance. Under the ci-decoupled ruling, synchronize
   and acknowledge the published target snapshot without waiting for CI.

Unreachable remote heads remain an explicit incomplete audit. No remote branch
deletion or force push is permitted. Preserve refs while integrating reviewed work.

## Clone and dependency contract

The canonical E-drive sibling is `qflistudio-core`. The Dart package name stays
`qfli_studio_core`. Update the app dependency and required vendor overrides,
CI checkout locations, helper paths, and docs as one contract. Do not create a
machine-only junction to conceal an unresolved path mismatch.

Core coordination reports published baseline
`476a30acee21dc486ee2849dd8064a7be665e4d5` with a successful core-check run
`45656065902`. This is not the final core migration SHA or Python compatibility
proof. Select a published immutable core commit and validate it in Python CI.
Do not derive a pin from another repository's uncommitted working tree.

Record every Git submodule URL and exact gitlink revision. A source-only clone
may initialize required submodules without running dependency installers or
build tools. Explain whether tracked embedding inputs remove that requirement
for a particular workflow; do not equate it with an initialized submodule.

## Hosted delivery and validation

The runner owns dependency restoration, native compilation, Flutter compilation,
test execution, package inspection, checksums, and artifact publication.
Keep platform jobs separate so failures are attributable. Use hosted runners,
bounded timeouts, least-privilege permissions and explicit artifact retention.

Verify Windows installer/portable archive, Linux package/archive, macOS image,
iOS package, Android APK, and OHOS HAP separately. Retain existing decisions:
iOS/OHOS unsigned outputs require signing, macOS ad-hoc output is not notarized,
and Android debug-key signing is not store release signing.

Native/Flutter intermediate files are produced on runners. Publish the reusable
native libraries and diagnostic evidence needed by downstream steps; use bounded
caches or same-run handoff for bulky intermediate trees. Do not commit them or
download full package sets to this PC. Put checksum/package inspection into
cloud jobs and retrieve only small evidence metadata locally.

A YAML definition is not successful CI evidence. Record exact head SHA, run ID,
job conclusion, artifact presence, package checks, and signing state. A cancelled,
expired, unrelated, or older run cannot establish final-commit acceptance.

## Agent policy

Persist a rule in `AGENTS.md` and relevant Trellis guidelines: no local builds,
tests, analyzers requiring SDK caches, dependency installation, emulator launch,
or generated output. Git operations, source edits, read-only inventory, hashes,
and small syntax/text checks are allowed. Do not introduce a bootstrap action
that silently executes Flutter, Gradle, CMake, Hvigor, or package managers.

## Migration comparison and handoff

Recheck target status before pulling. If clean and ancestry permits, use a
fast-forward-only update from its GitHub-only remote. Compare commit and tree
IDs, tracked content including line-ending policy, portable Trellis inventory,
submodule metadata, and Git status. Separate expected local ignored caches from
missing authored files; byte-for-byte equality of `.git` or caches is not a goal.

Send the destination Codex the commit/tree IDs, comparison result, run evidence,
agent policy, active-task states and cleanup manifest through Herdr. Obtain a
read-only acknowledgement before declaring control transferred. The source
coordinator stops making code changes once the destination owns finishing work.

## Cleanup and rollback

Inventory only known repository output roots and WSL registration metadata.
Current authorization covers cleanup inventory and instructions only. Do not
delete files or unregister WSL during this migration. Any later cleanup follows
verified source preservation, handoff and an explicit owner decision.
Resolve absolute paths and prove containment before any recursive operation.
Check tracked files and authored ignored files before removing directories.
The existing root `build` contains recovery scripts, patches and content evidence.
Move reviewed unique authored material into an appropriate tracked location
before deleting output trees. Preserve no private monitor/session dump in Git.

WSL distributions and global SDK/package caches may serve other products.
This coordinator does not own global deletion. A named owner must establish
preservation and scope before unregistering a distribution or removing an image.
Do not terminate shared agents or running WSL processes as a cleanup shortcut.

Preserve branch refs while integrating. Revert a bad published change with a
new commit. Keep the original workspace until destination comparison succeeds.
Deletion of a WSL distribution has no Git-based rollback; it is a separate gate.
