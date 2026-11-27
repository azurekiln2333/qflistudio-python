# Target Windows validation repair

## Authority and frozen handoff

The 2026-11-27 21:25 brain ruling supersedes target-publication plans.
Source is unfrozen for this repair only and remains the sole writer and gate
checkout. The target saved its interrupted tracked diff and three untracked
files under the migration backup, with a file/hash manifest. Source verified
and applied that patch before completing tests and review. Target remains
dirty and makes no commit. These are migration-caused failures under the
ci-decoupled ruling; the fix is required before final CI acceptance.
Do not run lifecycle helpers, local tests, analyzers, builds, installers or
downloads. Cleanup remains inventory-only. Use only the normal exact-SHA gate.

Accepted handoff: commit `7fe56e7b0574d113cc8839ec667108c70d4f3a77`, tree
`13ca36761b242c108646a580e161d01314e72336`. Both copies were clean at handoff.
The comparison covered 994 index entries, 993 regular files and 339 Trellis
files. These are snapshot facts; later target edits do not change that record.
Core remains `476a30acee21dc486ee2849dd8064a7be665e4d5`, tree
`356cc7e32077f58f7a8a0448910f0de988ba90e5`. A future core bump is separate.

## Current result and classification

All nine workflows concluded: eight succeeded and app-check failed. Fifteen
of sixteen jobs succeeded. All six app packages passed their hosted inspections.
Windows long-path restoration, fresh native build, debugger, FFI and analyzer
passed. Windows Flutter tests reported 208 passes and 50 failures; Python
reported 38 tests with one error. Linux compiler coverage executed and passed.
Windows compiler coverage executed but failed before native compilation.

No transient rerun is appropriate. Baseline `a2f9e759` had no app-check workflow.
Unchanged source does not establish equivalent pre-migration hosted failure.
Keep CI acceptance open and repair the exposed portable-checkout contracts.

### Asset byte contract

The stdlib tree, package service and Python verifier are identical between
baseline and handoff. Both verifiers hash raw bytes. All ten manifest-listed
published asset blobs match their manifest digests. The clean target checkout
has CRLF conversions in all ten assets; every raw hash differs from the manifest.
For base64.py, the published blob is 3440 bytes with SHA256
`f55699fa8b79318c74910747a7d13b88a269bef77910d6637905f4feae289e16`.
Its CRLF checkout is 3558 bytes with SHA256
`cd83f5d491557369e02dbbda5eeec7cf5bb3c2145b46ede6f9957fe4c36408b1`.
System Git uses core.autocrlf=true and neither revision specifies stdlib EOL.
This proves a local checkout hazard. The failed runner did not print its actual
digest, so its exact byte cause remains a hypothesis pending new diagnostics.

Repair in `.gitattributes`: require LF for digest-verified stdlib Python sources.
Keep manifest hashes and strict verification unchanged. Add `.gitattributes`
to app workflow path filters. Add a shared hosted preflight before package
restoration/builds to print expected/actual hashes, byte lengths and EOL counts
for every declared asset, and fail on mismatches. Cover corruption rejection
with meaningful hosted tests; do not run the preflight or tests locally.

### Compiler path contract

Package `_locked` canonicalizes the existing project directory. Its syntax
callback receives a canonical entry while caller code supplies the original
project path. `checkSource` only lexical-normalizes those paths, then rejects
the entry before acquiring the runtime. Production tools use the same pattern.
The runner and package-service blobs are unchanged from baseline. The actual
failed runner path spellings remain unobserved; do not name a specific Windows
alias mechanism as proven.

Repair `checkSource` containment in one canonical filesystem namespace. Resolve
the nearest existing ancestor for unsaved/nonexistent entries and append their
missing suffix. Resolve failures must return unavailable before native work.
Reject resolved outside-project locations, including outward links. Preserve
the caller-visible filename and exact unsaved source passed to native code,
because analyzer diagnostics match that filename. Do not create files, weaken
package locking/link protection, or modify ABI, core, and package semantics.

Hosted tests must cover both alias directions, missing nested entries, outside
and sibling-prefix rejection, outward links, resolution failure and unchanged
CRLF/Unicode source/filename. Existing real compiler/no-execution/rollback
coverage must execute with the current hosted library on Windows and Linux.

## Execution and validation

1. Implement asset policy/preflight and runner containment in disjoint scopes.
2. Review full changes against package, runtime and cloud execution contracts.
3. Update portable handoff, artifact and cleanup records without changing history.
4. Source commits reviewed explicit paths on main and submits
   `{repo, commit, allow: []}` through the existing gate. No direct push, target
   commit, target gate-route override or scheduler restart is permitted.
5. After gate PASS, target runs `git stash push -u -m "python pre-ff repair copy"`,
   retains the stash, pulls ff-only, compares HEAD/tree and acknowledges it.
6. One observer records exact-SHA hosted checks, six packages and native runs.
   Keep artifacts on GitHub. Record immutable archive metadata and signing limits.
7. Publish portable final evidence through the source gate. Keep missing
   acceptance visible; migration parity does not imply passing CI.

No local tests, analyzers, builds, dependency operations or generated outputs.
No deletion, WSL startup/unregister, target commit or core bump.

## Source completion and review

Source completed the interrupted patch with seven focused runner regressions
and hosted discovery of ten asset-verifier regressions before shared setup.
The existing real compiler package test remains required on both hosts. The
prior exact-SHA ledger now exists at `hosted-7fe56e7.json`; it records historical
failure and package evidence only. No new hosted result is implied.

Independent source review found no concrete blocker in containment, raw-byte
verification, workflow ordering or evidence authority. Static diff/attribute,
Python syntax and JSON/link checks are the permitted local checks. Dynamic
tests, analyzer, builds and native execution remain hosted gates. Link fixtures
explicitly skip only when the host cannot create them; those skips must remain
visible in the new evidence.

All app workflows are covered by this repair's workflow/action paths. The
standalone native workflows still need exact-candidate coverage: after gate
PASS, query runs once and dispatch any of the three native workflows missing
that SHA. Keep `main` at the candidate and verify every returned `head_sha`.
