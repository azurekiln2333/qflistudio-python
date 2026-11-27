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

## Accepted handoff and retained repair stash

The accepted migration snapshot is
`7fe56e7b0574d113cc8839ec667108c70d4f3a77`, tree
`13ca36761b242c108646a580e161d01314e72336`. The gate published the revision,
and the target completed a fast-forward-only GitHub pull. Source and target
were clean at handoff. The later target repair remains uncommitted and was
saved as a binary patch with hashed untracked copies. The 21:25 ruling allows
only source to complete and commit it. Target keeps the original work until
gate PASS, then retains the `python pre-ff repair copy` stash before ff-only
pull. No target commit or gate-route override is authorized.

Stash `ebe6c85d16af409dc2d421c58619c0dcb95aaf06` preserved the interim repairs
to `.github/actions/app-setup/action.yml` and `test/python_packages_test.dart`.
Both repair paths were subsequently published in `7fe56e7`; the source
coordinator recorded an empty difference for those paths. Retain the stash as
preservation evidence. It is not pending unpublished repair work, and its
redundancy does not authorize deletion. No source branch, stash, mirror branch
or worktree is deleted by this task update.

All five HTTPS repositories were reached during the documented audit. Mirror
heads were baseline ancestors, so no unresolved unique-history gate remains
for that snapshot. GitLab SSH authentication was not established; its HTTPS
history was audited independently. No mirror publication is authorized.
