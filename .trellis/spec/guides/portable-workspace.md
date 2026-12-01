# Portable workspace and hosted execution

## Scope

Apply to agent instructions, Trellis helpers, specs, skills, and progress in this
repository. `AGENTS.md` is the project policy and overrides bundled recipes.
This contract does not authorize task activation, Git mutations, CI dispatch,
private-history access, or edits outside a worker's assigned scope.

## Execution boundary

- Run compilation, builds, tests, analyzers, formatters, code generation, SDK
  setup, dependency installation, and package downloads on GitHub-hosted runners.
  Do not invoke Flutter, Dart, Gradle, CMake, Hvigor, package managers, emulators,
  or device operations locally. A cached SDK or a previous grant is no exception.
- Local work may read/edit source, inventory files/cloud metadata, compare hashes,
  and inspect Git within the assigned role. The coordinator owns Git mutations
  and hosted-run dispatch when workers share the checkout.
- Small static YAML/JSON/text checks and Chinese `ste-lint-zh.py` are allowed.
  Use `python -B`; do not import project code or execute build/test entry points.
  Static review must not create caches, reports, or build/test output locally.
  Read task/workflow/configuration source directly instead of invoking Trellis
  context or lifecycle helpers as static checks. Those helpers can write runtime
  markers, invoke installed CLIs, run hooks, or mutate task/journal state.
- Treat command blocks in older guides as hosted-runner recipes or historical
  evidence. Do not repeat historical local checks. Keep their original results.
- Report exact tested commit, run ID, job conclusion, artifact evidence, and
  signing limits. A static parse or old green run is not current runtime proof.
  Unavailable device/signing coverage stays open; do not claim installation.

## Portable source allowlist

| Path | Portable content |
| --- | --- |
| `AGENTS.md`, `.gitignore`, `.trellis/.gitignore` | Shared policy and privacy exclusions |
| `.trellis/.version` | Reviewed public Trellis version marker only; never runtime state |
| `.trellis/workflow.md`, `config.yaml` | Reviewed workflow and project configuration |
| `.trellis/scripts/**/*.py` | Local helper source and its local/standard-library dependencies |
| `.trellis/spec/**/*.md` | Project conventions, contracts, and thinking guides |
| `.trellis/agents/{check,implement}.md` | Runtime-agent instructions |
| `.agents/skills/**/*.md` | Shared skill entry points and required Markdown references |
| `.trellis/tasks/` | Reviewed metadata, plans, context manifests, and authored research |
| `.trellis/workspace/index.md` | Shared progress index |
| `.trellis/workspace/*/{index,journal-*}.md` | Deliberately authored progress summaries |
| `.codex/` tracked configuration/hooks/agents | Existing repository-relative integration source |

An allowed extension does not prove safe content. Review each candidate for
credentials, private dialogue, machine paths, external dependencies, and unique
source value. Do not expose additional platform scaffolding merely to bootstrap
one agent. Keep task-local scratch exclusions until their owner reviews them. Shared
skills are source, not authorization: project policy overrides bundled commands,
private-history triggers, lifecycle helpers, and auto-commit recipes. Review the
publication list path by path; visibility alone is not publication approval.

## Local-only state

Keep `.trellis/.template-hashes.json`, template hashes, `.trellis/.developer`, `.current-task`,
`.runtime/`, runtime caches, agent/session IDs and logs, channel stores, raw private
conversations, credentials, SDK/package caches, bytecode, backups, and generated output
ignored. `.trellis/.version` is the reviewed public Trellis version marker and may be
published. This exception does not authorize publishing runtime state or caches.
Do not read private transcripts or credentials during a portability audit.
Do not use `trellis mem` without explicit authorization for private-history work.
A journal records decisions, outcomes, commits, blockers, and next actions; it
must not embed raw dialogue, tokens, signing material, or a credential dump.

## Cross-PC bootstrap and progress

1. Clone reviewed source and required submodule revisions without running an
   installer, generator, SDK bootstrap, build, analyzer, or test locally.
2. Use the canonical sibling `../qflistudio-core`. The Dart package/import name
   remains `qfli_studio_core`. Hosted validation pins a published immutable core
   revision; another checkout's dirty files are not dependency provenance.
3. Recreate local identity, project trust, and session pointers on the new PC.
   Never copy another machine's runtime state to resume a task. Read its portable
   `task.json` and plans; activate only when the coordinator authorizes it.
4. Keep new progress links repository-relative. Mark external paths as historical
   evidence rather than active configuration. Preserve true task status.
5. Compare tracked source/progress inventories, commit/tree IDs, gitlinks, and
   clean normal Git status. Cache and `.git` byte equality is not a migration goal.
6. Review explicit paths before staging. Never force-add a hidden tool tree.
   `session_auto_commit: false` keeps journal/archive helpers from auto-committing;
   it does not make those helpers read-only or authorize their execution.

## Static review gates

- Use read-only `git status`, `git ls-files`, `git check-ignore --no-index -v`, and
  `git diff --check` to distinguish tracked source, new progress, and local state.
- Confirm representative portable files are visible and representative private,
  credential, cache, and output paths remain ignored, without opening those files.
- Scan only the portable candidate allowlist for suspicious literals and missing
  local dependencies. A clean scan is not a full secret audit of Git history.
- Preserve workflow tag blocks and existing hooks. Validate dynamic behavior only
  in hosted CI. Record missing hosted coverage rather than substituting a local run.
