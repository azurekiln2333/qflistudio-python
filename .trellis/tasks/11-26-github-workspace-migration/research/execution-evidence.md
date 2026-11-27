# Migration execution evidence

## Approval and coordination

The user approved execution on 2026-11-27. Task status is `in_progress`.
Source coordinator is Codex `w50:p1` per the user's orchestration directive.
Destination Codex `w6T:p1` has been reverified idle at the target path, clean on
main, and is waiting for ready-to-pull evidence. Core coordinator `w63:p1`
previously reported canonical sibling `qflistudio-core`; no core edits are owned
by this task. Claude `w50:p6` is not being awakened.

Four Pi workers were reset with `/new`, set to `gpt-6.1-sol`, and dispatched via
ASCII-English Herdr prompts with these non-overlapping implementation scopes:

| Pane | Scope |
| --- | --- |
| w50:p2 | AGENTS, ignores, portable Trellis/skills, existing package task and authored-progress inventory |
| w50:p3 | Core path, lock/pubspec references, audit helpers and READMEs |
| w50:p4 | App workflows/actions, CI tools and Windows installer |
| w50:p5 | Native workflows, native artifact handoff tools, native CI/CMake/port integration |

Herdr confirmed all four workers working in the source cwd with `gpt-6.1-sol`.
Workers do not stage, commit, change branches, fetch, merge, push, pull, or
dispatch CI. Only the coordinator stages, commits, changes branches, and uses
the push gate. The coordinator handles hosted run observation.
Local build/test/install/emulator/package-download prohibitions remain in effect.

## Source and branch baseline

At takeover, source branch `ci/app-packages-20261117` still resolved to
`a2f9e759c5cfeb431fb25649432e5a7c55235511`. The initial dirty package work
remained present. Existing local main and candidate have no committed divergence.
No reset, clean, branch deletion or authored-file removal was performed.

## Branch disposition

See `branch-disposition.md`. Local `main`, candidate branch, and all five live
remote `main` refs were at the same base SHA during the audited snapshot. No
committed app branch work requires merge; source changes are uncommitted.

## Live remote reconciliation

2026-11-27 03:24:58–03:25:10 UTC+08: bounded noninteractive Git fetches used:

```text
git -c credential.helper= -c credential.interactive=never -c core.askPass= \
  -c http.lowSpeedLimit=1 -c http.lowSpeedTime=15 \
  -c fetch.writeCommitGraph=false -c gc.auto=0 fetch \
  --no-auto-maintenance --no-tags --no-write-fetch-head <HTTPS URL> \
  +refs/heads/*:refs/migration-audit/<remote>/*
```

All five requests exited 0 within a 30-second per-process bound. Each produced
only `main` at `a2f9e759c5cfeb431fb25649432e5a7c55235511`:

- github: https://github.com/azurekiln2333/qflistudio-python.git
- gitee: https://gitee.com/azurekiln/qflistudio-python.git
- gitlab: https://gitlab.com/azurekiln-team/qflistudio-python.git
- gitcode: https://gitcode.com/azurekiln/qflistudio-python.git
- cnb: https://cnb.cool/azurekiln/qflistudio-python

`rev-list --left-right --count B...refs/migration-audit/<remote>/main` returned
`0/0` for every remote. No remote application commit requires integration.
The earlier credential-free GitLab SSH denial remains a transport-authentication
unknown, not an unresolved unique-history gate; its repository was read over HTTPS.
No mirror push is required or permitted by the GitHub-only publication contract.

## GitHub capability inventory

Read-only `gh api` confirmed Python repository default branch `main`, baseline
SHA above, `protected=false`, and authenticated `push=true`. No credential was
printed or read directly. Three native workflows were registered at takeover.
The CLI is available as GitHub CLI 2.93.0.

Published core commit `476a30acee21dc486ee2849dd8064a7be665e4d5` exists with tree
`356cc7e32077f58f7a8a0448910f0de988ba90e5`. This confirms availability only,
not final core migration or Python compatibility. CI must establish the latter.

## Open execution gates

- Review and preserve dirty/ignored authored source with explicit staging.
- Complete policy, dependency contract, hosted tests and six-platform delivery.
- Review candidate changes and commit messages before GitHub-only push.
- Record exact tested commits, jobs and artifacts; do not reuse old green runs.
- Prove hosted replacement before removing the tracked OHOS native binary.
- Reverify destination capability before Phase 3 handoff; stop if unavailable.
- No source cleanup or WSL/global-cache deletion is authorized by current evidence.

## Cross-review and repairs, 2026-11-27

The four Pi sessions were restarted for independent read-only review. P2 owned
app workflows/actions/shell helpers; P3 owned native workflows/handoff/provenance
and CMake/MSVC/port changes; P4 owned policy/privacy/recovery; P5 owned dependency
paths/vendor/native-source closure. A supplementary Trellis check agent reviewed
candidate parsing, forbidden-file inventory and dependency closure.

- Native review passed statically. Handoff source has 25 test methods and native
  provenance source has 29, wired to hosted jobs. No tests ran locally.
- App review found missing Linux libsecret build/runtime dependencies and missing
  Android trigger paths in app-check. P3 repaired the three files and P2 verified
  both findings resolved using bounded read-only static checks.
- Dependency review confirmed the core path, both vendors and immutable qfli_git
  pin. Pinned core uses CLI Git on desktop; mobile prebuilts exist in its pinned
  dependency tree. No speculative platform rewrite is required.
- P3 added an independent unchanged-lock gate after app-check setup. Restore
  still retains its resolved lock and diff. Runner-rewritten graphs cannot pass
  final acceptance without a reviewed committed lock update.
- The previous SDK assumption relied on locally modified engine/update files.
  That cache cannot establish clean-runner compatibility. Published core-check
  uses Flutter OHOS 3.41.10-ohos-1.0.1 at
  adaf911c35c9136a7d18fc424d714c9ec7724e60. Python setup is being aligned to this
  tested dependency baseline; Python package/runtime compatibility stays open.
- Coordinator synchronized source roles, gate-first publication ordering and
  inventory-only cleanup with the newer unified directive. New app-ci.md and
  updated native-ci.md preserve executable contracts for future agents.
- A bounded static scan of 183 candidate paths parsed Python and JSON/JSONL
  without importing project modules; context references resolved. Candidate
  sizes were below 5 MB. Diff whitespace checks passed. The supplementary
  credential-signature and conflict-marker scan found no hits.
- A live five-remote heads recheck still advertised only baseline main at
  a2f9e759c5cfeb431fb25649432e5a7c55235511. Local main/candidate have no unique
  committed divergence. Source origin now has only the canonical GitHub push
  URL; other remotes remain read-only inventory inputs.

All results above are static evidence. No current Python candidate has been
committed or hosted-validated at this snapshot. Old baseline native runs
44010791495 (OHOS), 44010791481 (Android) and 44010791418 (Apple), attempt 1,
are historical only. Do not remove the tracked OHOS library based on them.

## Prepared source checkpoint and publication hold

- P3 completed the SDK tag/SHA/cache/version alignment. P5 independently passed
  the pin and unchanged-lock gate at static-review level. The actual Dart
  version emitted by a current Python hosted run remains unverified.
- P4 removed the old audit's local developer identity/timestamp without opening
  the identity file, marked its cleanup claims historical/superseded, exposed
  exactly 26 reviewed authored archive helpers, and corrected skill auto-commit
  claims. Private/runtime/JSON/bytecode exclusions remain.
- Three additional root-build authored files were copied into recovery source,
  with byte/hash equality; ten authored recovery files are now preserved there.
  The 53 known external preservation holds total 13,244,515 bytes and have a
  verified external backup manifest. Originals were not moved or deleted.
- The user paused the push-gate scheduler. The core coordinator relayed the
  explicit rule: no request file and no direct push until a gate-resume directive.
  No candidate was staged, committed, published or dispatched in this checkpoint.
- Destination Codex acknowledged continued hold at clean main
  a2f9e759c5cfeb431fb25649432e5a7c55235511. It will perform no pull, gate request,
  push, build, test, install or generated output until ready-to-pull evidence.
  This is a hold acknowledgement, not final handoff or source/target equality.
- Final permitted syntax/context/conflict/credential-pattern/forbidden-output
  scan covered 214 candidate paths with no findings. Scoped SDK/lock/spec and
  ten-copy recovery checks passed. The native README Chinese mechanical scan
  still reports its pre-existing 24 hard and 10 advisory findings; it is not
  claimed clean. Changed hosted-only instructions add no reported findings.
  Whitespace checking passed after correcting the appended journal line ending.
- P2 completed the five-file documentation follow-up: native README now routes
  host tests to GitHub, active package docs use the new immutable SDK and lock
  gate, old local-cache findings are historical, and active package plans use
  paused gate-only publication followed by exact-SHA hosted acceptance.
  Coordinator read-back confirmed these contracts and corrected the description
  of the gate: it publishes the candidate; hosted workflows perform validation.

Resume from the reviewed candidate and preservation manifest. Recheck all
remote heads and worker ownership; review/stage explicit paths, commit with
Conventional Commits, fast-forward local main, and use the resumed gate only.
Then obtain exact Python app/native/Windows/Linux/macOS/iOS/Android/OHOS hosted
evidence, repair failures and validate the final source SHA. Replace the tracked
OHOS binary only after proven hosted regeneration and backup. Finally pull and
compare the destination, obtain final handoff acknowledgement, and write done.

## Brain correction and publication resumption, 2026-11-27

The brain corrected the reported gate pause: only the low-memory scheduler loop
stopped. The gate remains available and processes each request. The user explicitly
directed source commit on main and the exact-commit gate request. The previous
blocked status was renamed to qflistudio-python.blocked-1.json, without overwrite.
All 214 candidate paths still matched the reviewed snapshot before these current
authority/documentation corrections. Four Pi were idle/done. Source origin still
has exactly one canonical GitHub fetch and push URL. No active Git hook or custom
hooksPath was found. Continue the approved gate/hosted-validation sequence; older
pause paragraphs above are historical and superseded by this correction.

## Published baseline and hosted repair cycle

The reviewed 214 paths were committed as
`0bf2f3805966d2c4381612dd17250b17d7a94237` and local main fast-forwarded.
The orchestra gate passed with no warnings/problems and published that exact
SHA to GitHub. Source was clean; tree was
`67ca6cae1cf6688f4fb77ef3f7e62ffcffedd6c9`. All nine workflows ran on push.
See [exact hosted evidence](hosted-0bf2f38.md) for final jobs and artifact IDs.

Native targets and four app platforms passed; app-check, Windows and iOS
exposed concrete source/contract failures. Minimal repairs preserve assertions
and lock/provenance gates. The core owner confirmed example 117 is CPython,
not a shipped pricing package; package VM coverage uses an explicit test-owned
fixture. The 17:00 core-last ruling retains published core 476a30a and defers
the final CORE_REF bump to a later wave, without blocking this migration.

Hosted OHOS replacement passed before inherited SO untracking. Its original
and independent hash-verified backup remain; the next commit must prove clean
hosted regeneration with no tracked SO. Destination still waits for final
exact-SHA acceptance. No local build, test, package download or deletion ran.

### Repair review before second publication

The four Pi scopes completed bounded static review of the minimal repairs,
documentation and workflow triggers. The final content test uses a distinct
test-owned ID and topic 9001. Its injected bundle follows the immutable core
schema, while shipped 008/117 checks still read real assets. Both FFI cases
assert exit 0, empty stderr, exact stdout and imported-file digests. There is
no new unconditional skip or expected failure. Hosted jobs must confirm both
cases execute with the fresh library rather than skip.

The committed lock candidate SHA256 is
`cd825fceb44a7d01d2c3096118fa9e78c8699474e1c8fd73bbe1fd1f811b623e`, matching
the prior Linux resolver evidence. Static diff/JSON/path and credential-pattern
checks found no blocker. Native path changes trigger all nine workflows; the
next published SHA, not this static review, must pass every required job.

## Published repair and decoupled migration snapshot

The gate published `57c50fab2a2193cb35ed601be7d11b73f5b4d1f9`, tree
`84cd310bb159e3cb6b8b9bb17883169e7f1cdf3f`, at 18:18:37 +08:00. All standalone
native workflows and five platform packages passed. Linux app-check passed,
including the two real content FFI cases and the unchanged-lock gate. Windows
checks/package restoration failed while Git checked out pinned qfli_git source
with long paths. The one permitted failed-job retry also failed on attempt 2.
See [hosted ledger](hosted-57c50fa.json). The next repair enables Windows Git
long paths and binds the real package-compiler test to the fresh host library.

Under the 18:50 ci-decoupled ruling, the coordinator pulled the target using
fast-forward-only semantics without waiting for CI. Source and target were clean
at this exact SHA/tree. All 993 index entries, 992 regular files and 338 Trellis
files matched after CRLF normalization; 899 differences were line endings only.
The MicroPython gitlink matched; the target submodule remains uninitialized.
Target origin has only the canonical GitHub fetch/push URL. The committed agent
policy matches the parent cloud-only policy. Destination Codex acknowledged the
SHA/tree, hosted-only work, inventory-only cleanup and separate future core bump.

The orchestra migrated.json records this snapshot separately from unfinished
CI acceptance. At snapshot time two future repair files were explicitly held in
stash `ebe6c85d16af409dc2d421c58619c0dcb95aaf06`; both were then restored for the
next reviewed source commit. No pending source was discarded or represented as
already published. Repeat target synchronization/ack only when the SHA changes.
