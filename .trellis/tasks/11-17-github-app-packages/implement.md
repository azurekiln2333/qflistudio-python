# Execution plan

## Current execution authority

The approved `11-26-github-workspace-migration` plan supersedes conflicting
historical steps below. Source Codex `w50:p1` serializes Git operations.
Use the unified migration push gate, hosted package verification, and the
current four-Pi disjoint ownership map under source Codex w50:p1. Keep source
branches and rollback refs. The brain corrected the pause report on 2026-11-27:
only the scheduler loop stopped; the gate processes exact-SHA requests. Proceed
with the authorized source commit and gate request. Never push directly.
No local artifact download, build, test, dependency install or emulator is allowed.

## Order

1. Create branch `ci/app-packages-20261117` from `main`.
2. Main session: write the shared pieces from `design.md`.
   `.github/actions/app-setup/action.yml`, `tool/ci/setup_flutter.sh`, `tool/ci/stage_artifact.sh`.
3. Dispatch five `trellis-implement` sub-agents in parallel. Each owns its own files only.

   | Agent | Owns |
   | --- | --- |
   | android | `.github/workflows/app-android.yml` |
   | ohos | `.github/workflows/app-ohos.yml`, `tool/ci/strip_ohos_signing.py` |
   | linux | `.github/workflows/app-linux.yml`, `tool/ci/package_linux.sh` |
   | windows | `.github/workflows/app-windows.yml`, `windows/installer/qfli_python.iss` |
   | apple | `.github/workflows/app-apple.yml` |

   No agent edits a shared file. An agent that needs a shared change reports it instead.
4. Main session: write `tool/ci/README.md` and update the installer statement in `native/CI.md`.
5. Read-only/static local review and hosted checks, listed under Verification.
6. Dispatch `trellis-check` for the complete change.
7. Commit explicit reviewed paths with Conventional Commits
   and no attribution. Fast-forward local main and submit its full SHA through
   the orchestra gate only. Never push directly or to a mirror.
8. Watch exact-SHA hosted runs. Fix failures with new commits through the gate.
   Use one worker per failing scope; preserve other agents' edits.
9. Verify the six package sets, checksums and package contents on hosted runners.
10. Record run URLs and evidence in `research/cloud-validation.md`.
11. Add `.trellis/spec/backend/app-ci.md` and link it from the backend index.
12. Require green final-SHA acceptance after publication. Record evidence before
    destination pull/comparison and final handoff; publication alone is not completion.

## Verification

D6 (2026-11-25) and the approved migration policy forbid local builds,
compilation, tests, analyzers, formatters, dependency setup and package downloads.
Keep local review read-only except for owned source edits. The coordinator owns
Git mutations and hosted-run dispatch. Follow the current disjoint worker map.

- Run `actionlint` and `bash -n` only on GitHub-hosted runners. Do not run
  `py_compile`, project scripts or application/tool imports as a local check.
- Locally permit only small YAML/JSON/text checks with `python -B`, read-only
  file/Git inventory and hashes. Create no reports, caches or output files.
- Review `tool/ci/strip_ohos_signing.py` by reading it. The runner executes it.
- Use `git diff --check` during review; the coordinator repeats it before commits.
- The coordinator scans outgoing commit messages before each push for
  `co-authored-by|claude|anthropic|generated with` (case-insensitive).
- Cloud evidence: exact tested commit, run ID, job conclusions, artifact metadata,
  hosted checksum/package inspection, and explicit signing/device limits.
- Use `python -B scripts/ste-lint-zh.py <file>` for edited Chinese technical text.

## Review gates and rollback points

- Gate A, before the first push: permitted static review and `trellis-check`
  source review pass. Record hosted checks as pending until their runs complete.
- Gate B, before final migration acceptance: every criterion in `prd.md` is met,
  or the user has accepted a reported gap. The unified directive publishes a
  statically reviewed main candidate through the gate before hosted validation.
- A platform that stays red after build-system fixes stops at Gate B. Report it to the user.
  Do not change the native ABI or `qflistudio-core` to make it pass.
- Preserve the CI branch before merge. After publication, revert with a new commit.

## Risky files

- `ohos/build-profile.json5`: the approved migration removes tracked machine signing
  material while preserving SDK/product configuration. Hosted unsigned packaging remains explicit.
- `pubspec.lock`: must stay as tracked unless a hosted build requires a change.
- `native/**`: a change here also triggers the three native workflows.
