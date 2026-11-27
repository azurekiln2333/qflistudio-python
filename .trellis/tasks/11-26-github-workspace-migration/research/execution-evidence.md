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

## Accepted target handoff and final CI conclusions, 2026-11-27

The gate published `7fe56e7b0574d113cc8839ec667108c70d4f3a77`, tree
`13ca36761b242c108646a580e161d01314e72336`. The coordinator completed a
fast-forward-only pull from the target's sole GitHub origin. Source and target
were clean at the exact revision. The target explicitly accepted the SHA/tree,
cloud-only validation, inventory-only cleanup and remaining closure ownership.
Source was frozen at that handoff. The target then saved interrupted repair
work. The 21:25 ruling unfreezes source for these two migration-caused failures
only; source completes and publishes the patch through the unchanged gate.
That repair does not alter the historical clean parity record.

The comparison covered 994 index entries, 993 regular files and 339 Trellis
files. It combined the prior full comparison with complete current index
equality and content checks of seven changed files. One changed file was raw
identical and six differed only by EOL conversion. A current whole-tree count
of EOL-only differences was not measured; do not reuse the earlier 899 count.
The gitlink remains `ecfdd5d6f9be971852003c2049600dc7b3e2a838`, and the target
submodule remains uninitialized. No local build/test output was required.

The final sole-observer reports conclude all nine attempt-1 workflows: eight
succeeded and app-check failed. Fifteen of sixteen jobs succeeded. All six
app-package platforms passed inspection. Standalone Android, Apple and OHOS
native workflows also passed. The reported app/core trees are respectively
`13ca36761b242c108646a580e161d01314e72336` and
`356cc7e32077f58f7a8a0448910f0de988ba90e5`, with core pinned to
`476a30acee21dc486ee2849dd8064a7be665e4d5`.

See [hosted-7fe56e7.json](hosted-7fe56e7.json) for exact runs, jobs, primary
package/check/native artifact IDs and upload-archive digests. Those digests
identify GitHub upload archives, not individual packages or archive members.
The evidence writer used delivered metadata; no artifact was downloaded or
independently rehashed. Five package-evidence archive digests and two app-OHOS
producer digests were absent from the delivered ledger. Standalone OHOS
archives cannot substitute for the same-run app-OHOS producer artifacts.

Windows job `140475310700` passed setup, unchanged-lockfile, fresh native build,
30 debugger tests, FFI and analyzer, then failed Flutter and Python regressions.
Flutter reported 208 passes and 50 failures; Python reported 38 tests with one
error. The bundled base64.py digest check failed. The real compiler case did
execute, but rejected `lib/native_demo.py` before native compilation. Linux job
`140475310276` passed, including the executed compiler case; its Flutter result
was 247 passes and 11 skips. These are deterministic source/checkout/path
failures, not another long-path infrastructure failure. No transient retry is
recommended and no runs remain to watch for this revision.

The published LF base64.py blob matches its manifest. LF-to-CRLF conversion
produces a different digest. Package locking canonicalizes the project root,
whereas the runner's preflight compares lexical spellings. These are leading
explanations, not proof of the failed runner's exact bytes or alias spelling.
Assets, package logic and runner logic being unchanged does not establish
pre-migration hosted equivalence. Target repair and new exact-SHA validation
remain required under the ci-decoupled ruling; this is not an all-green gate.

Package inspection does not establish GUI/device/store readiness. Android uses
a debug key. Windows is unsigned, with SmartScreen limits. macOS is ad-hoc
signed without notarization. iOS and OHOS remain unsigned and need signing
material before installation. Windows silent per-user installation and Linux
Debian installation passed on hosted runners; app launch/device acceptance
remain unvalidated. A future core bump is separate.

The source coordinator owns this repair, portable records and gate request.
The current migration task and independent app-packages task remain open for
required hosted acceptance. After gate PASS, the target retains its repair
stash, pulls ff-only, compares HEAD/tree and acknowledges the changed SHA.
Backups, branches, root build contents and WSL holds remain preserved.
No cleanup deletion is authorized.

## Source repair resumption under the 21:25 ruling

The target exported its interrupted work as a binary patch at base `7fe56e7`,
plus three untracked-file copies. Patch SHA256
`fe4276d74490a7ddfc185f6ad70b027d272af463b0634f6a4866f197ff36fa09`
and the copied-file manifest were verified before source application.
`git apply --check` and `git apply` succeeded. No target work was reset,
cleaned, committed or deleted. The interrupted patch lacked runner regressions
and the portable hosted ledger; source completes those and hosted verifier
test wiring before review and explicit-path commit. The old blocked receipt
was archived as blocked-2 per the ruling. Python still counts as migrated for
core release. Exact repaired-SHA hosted acceptance remains open.

## Published source repair and changed-SHA handoff

The source committed the 25 reviewed paths as
`dd2b0dbb2a79cf3cdb54bd19bf092f9ec1fa54cb`, tree
`5a2ece9455474078923e687554865ba9b1d64e56`. The gate passed on
2026-11-27 at 23:24:36 +08:00 with no problems or warnings. GitHub main
independently matched. Source stayed clean through the target handoff.

Target retained stash `6eb824ccd666b77707445b0773c83e26158b8bc3`, pulled
ff-only and acknowledged the exact commit/tree, clean main and sole GitHub
origin. Full read-only parity covered 998 identical index entries, 997 regular
files and 341 Trellis files: 94 raw-identical files and 903 EOL-only files,
with no missing files or normalized differences. Ten unchanged target stdlib
files still had CRLF checkout bytes despite the new LF attributes. Their raw
manifest equality is false; source assets all match. Normalized parity must
not imply byte identity. The target remains untouched pending a bounded ruling.

The single observer reported all nine attempt-1 workflows complete: eight
successes and Windows app-check failure. App runs: checks `46024657025`,
Android `46024656761`, Apple `46024656827`, Linux `46024656659`, OHOS
`46024656991` and Windows `46024656892`. The coordinator dispatched only the
missing standalone native workflows: Android `46025600900`, Apple
`46025616131`, OHOS `46025625353`; each is bound to this exact commit.

Windows job `140592812466` passed strict asset-byte preflight, unchanged lock,
fresh native build, 30 debugger cases, 34 FFI smoke cases, analyzer, 38 Python
regressions and four overlay checks. The seven new runner containment cases
executed and passed. Both hosts passed 35 early CI negative tests. The printed
base64 asset was 3440 bytes with its expected digest and zero CRLF sequences.
Linux job `140592812564` passed its Flutter suite with 254 passes and 11 skips.

Windows Flutter reported 262 passes and three failures: the debugger audit
pending Stop/dispose case, the local package compiled-path expectation, and
the module audit's `statistics.singleton` assertion. The first two source
traces expose canonical-path mismatches in test expectations/doubles. They
are deterministic contract failures, not infrastructure retries. Statistics
source triage and detailed artifact evidence remain in progress. All six
packages and standalone native workflows succeeded; those results do not
override failing app-check. No device, GUI or signing acceptance is implied.

## Canonical test repair and measured numeric failure

Gate-published `4504f01ad5414e9108ca397b02a003b37fd3546f`, tree
`69264e83e835429c9c245c05ea151a259fa62127`, completed all nine attempt-1
workflows: eight passed, app-check failed, and 15 of 16 jobs passed. All six
packages passed. The observer matched all 23 upload-archive IDs/digests to
GitHub metadata. See [the portable ledger](hosted-4504f01.json). Artifacts
were not downloaded; device, GUI and distribution-signing gates remain open.

Windows checks run `46048011873`, job `140672031327`, passed setup, strict
asset/lock guards, fresh native compilation, 30 debugger tests, 34 FFI cases,
analyzer, 38 Python regressions, 35 CI negatives and four overlays. Flutter
reported 264 passes and one failure. The pending Stop/dispose case explicitly
executed without failure. The package path assertion no longer failed, but
the bounded concurrent log did not independently identify its execution line.
Linux job `140672030700` passed with 254 Flutter passes and 11 skips.

The sole failure was the real module audit: `statistics.singleton.geometric_mean`
returned `4.999999999999999` instead of `5`. The diagnostic was reported before
the 02:26 +08:00 investigation deadline on November 28. No pre-migration
Windows runtime evidence was found, so section 3's baseline exemption is not
claimed. The source repair returns the already validated singleton as a float,
preserving every smoke assertion, domain check and multi-value formula. Both
manifest digest declarations change with the authored LF asset. Independent
static AST/hash/diff review passed; exact repaired-SHA hosted evidence is pending.

Target remains independently governed by the November 28 target-clean ruling.
The prior bounded blob refresh stopped after seven exact-byte writes and
before statistics.py, with index/refs/config/stash unchanged. It was not
accepted. The target owner must preserve its binary patch and named retained
stash, then pull the gate-passed source with `--ff-only` and acknowledge SHA,
tree and clean status. No additional target byte refresh is authorized.

## All-green source repair and remaining target byte materialization

`d55fc12531c936a6e8d21c8598770997d930e67a`, tree
`fa5888be0a72334e186432d9706c069d429cdb94`, passed the ordinary gate and all
nine workflows / sixteen jobs at attempt 1. Windows app-check run `46056531500`,
job `140700262718`, passed all 265 Flutter tests, including the real module
and package audit. Linux passed 254 tests with 11 reported skips. Exact
singleton equality and every existing assertion were retained. All six package
jobs passed. See [d55fc12 evidence](hosted-d55fc12.json).

All 23 expected artifacts were present at the exact SHA. Twenty-one archive
digests matched upload logs. Two app-iOS comparisons remained metadata-only
after two log-storage EOF failures, although build, inspection, staging and
both uploads succeeded. This is an evidence retrieval limit, not a failed job
or a verified checksum mismatch. No archives were downloaded.

Target acknowledged a clean ff-only pull at the same SHA/tree, with sole
GitHub origin and both retained repair stashes. Full parity covered 999 equal
index entries, 998 regular files and 342 Trellis files: 102 raw-identical and
896 EOL-only, with zero missing or normalized differences. Eight strict stdlib
assets matched their pinned blobs and manifest; string.py and textwrap.py
still retained inherited CRLF bytes. Clean Git status did not prove those
raw hashes. No further target byte overwrite or index normalization was used.

The source-only follow-up adds one LF/raw-manifest comment to each unchanged
asset and updates its two digest declarations. The string provenance table
records the comment-only local addition. Complete ASTs and docstrings remain
identical; no runtime, test assertion or license changes. This creates changed
source blobs for the normal gate and target ff-only pull under existing LF
attributes. Independent static AST/hash/JSON/whitespace review passed. Final
candidate publication, raw-byte read-back and exact-SHA CI remain required.

Keep core476a30a, source/backup/stash preservation, and inventory-only cleanup.
The final external migrated/done receipt binds final SHA, target acknowledgment,
parity and hosted evidence without a later evidence-only source commit changing
that accepted SHA. Device, GUI, signing and the later core-bump wave stay separate.
