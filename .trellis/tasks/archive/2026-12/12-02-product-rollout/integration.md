# Product rollout integration

PR #1 published the Android release APK and unsigned OHOS HAP and APP contract,
along with the workspace rules and user-facing wording. All 20 PR checks passed
at `d31ec79ebdcd409f49eb9015cfab9ddf52b50248`. The merge commit was
`a10f7409f55ba7a7bad6943924bbab5b33d0eecc`. The [OHOS package record](ohos-acceptance.md)
includes package and upload hashes. The [README record](readme-acceptance.md)
lists the individual commits for all three languages and the developer guide.

On the integrated README commit `d485789c0cd1cc9a0e9fcea5d4aa3ffbbfdc2963`,
eight of nine workflows passed. Linux checks job `143170891851` in run
`46796231416` observed exit 0 after an immediate cancellation. Worker dispatch
could run the script before the caller received its cancellation handle.

PR #2 queues dispatch in a microtask. The regression still checks exit 130 and
the absence of the sentinel file. Both hosted checks runs passed on attempt 1.

| Event | Checks run | Linux job | Windows job | Checkout |
| --- | ---: | ---: | ---: | --- |
| Push | 46803518682 | 143195663975 | 143195663994 | `e619d335d0b011758ec154e1c180528af9ea8afd` |
| PR #2 | 46803974715 | 143197213437 | 143197214131 | `f0ce61711ce328113d591328d0aa62217f2de124` |

Both checkouts used tree `c0ea098c30f7f7d47aaf9f5bde5e22046c314a4b` and
core `476a30acee21dc486ee2849dd8064a7be665e4d5`. Linux logged the named
regression and passed 254 Flutter tests with 11 skips. Windows passed 265 with
zero skips. Each platform passed 46 CI helper, 30 debugger, 38 Python VM/audit
and 4 vendor checks. Both analyzers passed. All 15 push, PR and standalone runs
and all 20 PR checks were successful before merge into `adf0132149c02a10cdc03e07fc2cf68b17319673`.

| Merged branch removed locally and on GitHub | Preserved tip in main |
| --- | --- |
| `feat/product-rollout-20261202` | `d31ec79ebdcd409f49eb9015cfab9ddf52b50248` |
| `docs/user-readmes` | `8ac116bd438d5d894d2fc761748bad59665e445b` |
| `fix/cancel-prestart-20261202` | `e619d335d0b011758ec154e1c180528af9ea8afd` |

Each branch tip was an ancestor of `origin/main`. The cleanup retained the
detached README worktree in `Temp/ARecyclerBin`, both migration stashes and the
user's untracked `icon/QFLIPyFlow.png`. The inventory showed one branch and
zero open PRs. No archive tag was needed. GitHub remains the sole remote.

Android uses debug signing. OHOS HAP/APP, Windows and iOS are unsigned. macOS
uses ad-hoc signing. Distribution signing, GUI and device acceptance are
separate follow-ups. The [cross-app research](research/cross-app-toolchain-recon.md)
describes the baseline pending the coordinator's contract freeze.

All nine workflows and all 16 jobs passed on the main merge commit on attempt 1.
The [run and job ledger](merged-ci.json) gives the IDs. The [package report](merged-release.md)
records the APK, HAP and APP. The [native report](merged-native.md) covers all seven native archives.
For the archive commit itself, query `gh run list --branch main --commit <archive-commit>`.
