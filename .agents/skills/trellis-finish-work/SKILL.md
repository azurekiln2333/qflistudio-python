---
name: trellis-finish-work
description: "Wrap up the current session: review acceptance gates and all dirty portable paths, hand off explicit coordinator commits, and record authored progress or archive accepted tasks only with coordinator authorization. Use when ready to end the session."
---

# Finish Work

Read `AGENTS.md` and `.trellis/spec/guides/portable-workspace.md` first.
Project policy governs every wrap-up step.
`session_auto_commit: false` disables helper auto-commits, not filesystem writes
or lifecycle hooks. Workers return an ASCII handoff without running lifecycle
helpers, staging, committing, archiving, or changing task status. The coordinator
records authored summaries and archives only after the acceptance gates pass.
The coordinator must explicitly review and commit portable task/archive and
workspace/journal changes; no helper auto-commit will preserve them.
Missing hosted coverage or device/signing proof keeps a task open. Never read
raw private dialogue for a wrap-up or copy runtime/session state into journals.

Wrap up only accepted tasks authorized for archival. Code commits belong to
workflow Phase 3.4 before this skill. Any later archive or journal edits require
an explicit coordinator commit after path-by-path review.

## Step 1: Survey current state

Read the active task's metadata and plans, `.trellis/config.yaml`, and the
relevant authored progress directly. Do not invoke `get_context.py` or lifecycle
helpers as local static checks; they may write runtime state or trigger hooks.
Use only read-only Git status, diff, and recent-commit metadata needed for handoff.

Record:

- **Task acceptance** — confirm code publication and required hosted evidence at
  the exact tested commit. Do not infer completion from a task's name or age.
- **Git status** — include portable task and workspace changes, not only code.
- **Work commits** — record published work hashes for the session summary.

Ask once before including other completed tasks in archival. Default is no.
The current task is not automatically archived: it also needs satisfied
acceptance gates and coordinator authorization.

## Step 2: Sanity check — classify dirty paths

Run:

```bash
git status --porcelain=v1 --untracked-files=all
```

Include `.trellis/tasks/` and `.trellis/workspace/` in dirty-path review. Reviewed
metadata, plans, research, archive moves, indexes, and authored journals are
portable source, not automatically managed or committed state. Keep private and
runtime files ignored under project policy; do not expose them for this review.

For each dirty path, decide whether it belongs to **the current task** or to
**other parallel work** (e.g., another terminal editing the same repo). Heuristics:

- Paths referenced in the current task's `prd.md` / `implement.jsonl` / `check.jsonl` → current task
- Paths in code areas matching the task's stated scope, or that you remember editing this session → current task
- Paths in unrelated areas you have no recollection of touching this session → other parallel work

Then route:

- **Any dirty path belongs to the current task** — stop before archival and report:
  > "Task-owned source or portable progress remains uncommitted: `<list>`. The coordinator must review these explicit paths and commit them in workflow Phase 3.4."

  Workers hand off the exact paths without staging or committing. Only the
  coordinator may commit a reviewed explicit path list. Never force-add hidden
  tool trees or rely on helper auto-commits.
- **All dirty paths belong to parallel work** — report them once and leave them untouched:
  > "Dirty files outside this task's scope remain owned by parallel work: `<list>`."
- **Ownership is uncertain** — ask the coordinator once whether each path belongs
  to this task or parallel work. Do not discard, stage, or ignore it by assumption.

## Step 3: Archive task(s) — coordinator only

Archive only tasks with satisfied acceptance gates and explicit archival
authorization. Skip the current task if any required hosted, device, or signing
gate remains open. Workers do not run `task.py archive` or change task status.

Before any authorized lifecycle operation, the coordinator reviews its hooks
and execution policy. Do not use a helper as local validation or allow hooks to
run local builds, tests, installs, or forbidden Git operations.
`session_auto_commit: false` leaves archive moves and metadata edits uncommitted.
The coordinator reviews those explicit paths and commits them deliberately;
archival itself does not create a `chore(task): archive ...` commit.

If no accepted task is authorized for archival, skip this step.

## Step 4: Record session journal — coordinator only

Record a deliberately authored summary of decisions, changes, blockers, next
actions, work-commit hashes, and exact hosted evidence. Keep new links
repository-relative. Exclude raw dialogue, credentials, and runtime/session state.
Workers supply this summary in their ASCII handoff without running `add_session.py`.

With `session_auto_commit: false`, a journal helper does not create a
`chore: record journal` commit. The coordinator explicitly reviews and commits
the authored journal and affected indexes, together with any reviewed archive
changes. Do not include parallel work or assume an automatic Git log order.

Recheck task/workspace dirty paths after these edits. Report remaining paths and
ownership accurately; do not claim a clean handoff until the coordinator's
explicit commits preserve all reviewed task-owned portable progress.
