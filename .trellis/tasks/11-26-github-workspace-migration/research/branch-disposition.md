# Branch disposition, 2026-11-27

## Live branch inventory

Read-only live GitHub query returned only `refs/heads/main` at
`a2f9e759c5cfeb431fb25649432e5a7c55235511`. The previous implementation fetched
all five HTTPS remotes into isolated `refs/migration-audit/<remote>/*` namespaces.
Each advertised only `main` at the same SHA, and `B...remote/main` was `0/0`.
Reverify live heads before the publication gate.

| Ref or branch | Snapshot | Disposition |
| --- | --- | --- |
| Local `main` | `a2f9e75`, equal to GitHub main | Fast-forward to reviewed candidate before gate publication; require hosted evidence before final acceptance. |
| Local `ci/app-packages-20261117` | `a2f9e75`; current dirty source edits are uncommitted | Keep while reviewing. Fast-forward local `main` after candidate commit. Retain branch until destination comparison. |
| GitHub `main` | `a2f9e75` at live-query time | Publication target. Push through the orchestra gate only. |
| Gitee `main` | `a2f9e75` at live-query time | No unique commits. Do not push. |
| GitLab `main` | `a2f9e75` at live-query time | No unique commits over HTTPS. Do not push. SSH write/auth was not verified and is not required. |
| GitCode `main` | `a2f9e75` at live-query time | No unique commits. Do not push. |
| CNB `main` | `a2f9e75` at live-query time | No unique commits. Do not push. |
| Submodule gitlink | MicroPython `ecfdd5d6f9be971852003c2049600dc7b3e2a838` | Preserve exact revision. This is not a superproject branch. |

## Commit comparison

At inventory time the only local branches were `main` and
`ci/app-packages-20261117`; both pointed at the same base commit. There are no
committed application commits to merge. The package and migration changes exist
in the dirty source worktree and must be explicitly reviewed and committed.
No tags, stashes, notes, replacement refs, or unreachable commits were reported
by the read-only audit. Preserve the source `.git` until the migration closes.

This is a time-bounded disposition, not a permanent assertion about remote
branches. If a live remote advertises a new head, fetch it into its isolated
namespace and review ancestry and file changes before continuing.

## Publication update

On 2026-11-27 the coordinator committed the 214 reviewed source/progress paths
as `0bf2f3805966d2c4381612dd17250b17d7a94237` on the preserved candidate branch,
then fast-forwarded local main. The gate published that exact commit to GitHub
main. Both local branches contain the initial migration work; no unique branch
work was discarded. Follow-up repairs proceed on main. Preserve the candidate
branch as an ancestor reference; do not force-update or delete remote branches.
The five-remote live recheck before this publication still showed only baseline
main on the four non-GitHub remotes. They remain read-only audit inputs.

The repair-cycle live recheck on 2026-11-27 again reached all five HTTPS
endpoints. GitHub advertised only main at `0bf2f38`; Gitee, GitLab, GitCode and
CNB each advertised only main at `a2f9e75`. Local main and the retained candidate
branch both pointed to `0bf2f38` before the repair commit. Every advertised head
is already an ancestor of local main; there is no additional branch to merge.
