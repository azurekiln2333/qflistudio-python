<!-- TRELLIS:START -->
# Trellis Instructions

These instructions are for AI assistants working in this project.

This project is managed by Trellis. The working knowledge you need lives under `.trellis/`:

- `.trellis/workflow.md` — development phases, when to create tasks, skill routing
- `.trellis/spec/` — package- and layer-scoped coding guidelines (read before writing code in a given layer)
- `.trellis/workspace/` — per-developer journals and session traces
- `.trellis/tasks/` — active and archived tasks (PRDs, research, jsonl context)

If a Trellis command is available on your platform (e.g. `/trellis:finish-work`, `/trellis:continue`), prefer it over manual steps. Not every platform exposes every command.

If you're using Codex or another agent-capable tool, additional project-scoped helpers may live in:
- `.agents/skills/` — reusable Trellis skills
- `.codex/agents/` — optional custom subagents

Managed by Trellis. Edits outside this block are preserved; edits inside may be overwritten by a future `trellis update`.

<!-- TRELLIS:END -->

## QFLI product workspace rules

These rules apply to every agent and every repository under this directory.
The user requires all builds and tests to run on GitHub-hosted runners.

- Do not run local builds, tests, benchmarks, emulators, or native compilation.
- Do not run dependency installation, SDK installation, or dependency restore.
- Do not download build artifacts, installers, SDKs, or build caches to this workspace.
- Do not run Flutter, Dart, Gradle, CMake, Ninja, Xcode, Hvigor, or package-manager commands that generate output.
- Read and edit source locally. Inspect Git metadata and text without creating build or test outputs.
- Run validation through the repository's GitHub Actions workflows. Read results through GitHub API or log output.
- Keep artifacts on GitHub. Record immutable source revisions, run IDs, job conclusions, checksums, and signing limitations in Trellis.
- Keep durable Trellis tasks, specs, research, journals, and project instructions in version control. Keep local runtime/session state and secrets ignored.
- Use GitHub as the sole remote for migrated clones. Check both fetch and push URLs.
- Preserve another agent's work. Coordinate repository ownership and handoff through Herdr.
- Do not delete shared WSL distributions or old source workspaces without the owning coordinators' preservation decision.
- Folder names follow GitHub repository names. Shared core is `qflistudio-core`; its Dart package name remains `qfli_studio_core`.

Each repository must also commit these restrictions in its own AGENTS.md or project policy so fresh clones on another PC retain the rules. This parent file is a convenience copy, not a substitute for versioned repository policy.

The rules above are copied verbatim from the parent workspace policy. The
repository-specific boundaries below also apply.

## Execution policy

- Run builds, compilation, tests, analyzers, formatters, code generators, SDK setup,
  dependency installation, and package downloads only on GitHub-hosted runners.
  Do not run Flutter, Dart, Gradle, CMake, Hvigor, package managers, emulators, or
  device operations on this PC, even when a guideline shows an executable example.
- Local work is limited to source edits, Git operations within the assigned role,
  read-only file/cloud inventory and hashes, and small static YAML/JSON/text checks.
  Use `python -B` for permitted static checks. Chinese `ste-lint-zh.py` is allowed.
  Do not import application/tool modules or run build/test entry points as a check.
- Report the exact hosted run, tested commit, result, artifacts, and signing limits.
  Missing hosted coverage remains an open gate. Old local evidence is historical,
  not permission to repeat it. Device acceptance remains separate and pending.
- A worker must not stage, commit, change branches, fetch, merge, push, or update
  another clone. The coordinator owns Git mutations and hosted-run dispatch.
  Preserve other workers' edits and respect the assigned file allowlist.

## Portable workspace

- The canonical sibling checkout is `../qflistudio-core`. The Dart package/import
  name stays `qfli_studio_core`. Use a published immutable core revision in hosted
  validation; do not depend on another workspace's uncommitted files.
- Preserve workflow/configuration, helper source, specs, skills, task plans and
  research, and deliberately written progress journals. Use repository-relative
  links for new progress. A journal is a summary, not a raw conversation export.
- Keep credentials, private transcripts, channel logs, runtime/session pointers,
  developer identity, template hashes, caches, and generated outputs untracked.
  Do not open private agent session logs or credentials for migration work.
  Do not use `trellis mem` without explicit authorization for a private-history task.
- Read `.trellis/.gitignore` before adding portable files. Stage only reviewed
  explicit paths; never force-add `.trellis/` or hidden tool directories wholesale.
  On a new PC, create local identity/trust/session state rather than copying it.
- Project policy overrides bundled skill recipes. Refreshing Trellis must preserve
  these rules. See `.trellis/spec/guides/portable-workspace.md` for the audit contract.

改写中文技术文本时套用受控中文规则：一句一动作、主动语态、一词一义（同一概念全篇同一个词）、不用分号连接动作、句长（指令 ≤ 25 字、说明 ≤ 40 字）、去掉虚动词（进行 / 加以 + 名词）、套话（需要注意的是、在一定程度上）、营销形容词（无缝、强大、赋能、闭环）与含糊词（若干、一些、相关）； 不得改动情态（可能 / 也许）：置信度是内容。机械首查用 python <repo>/scripts/ste-lint-zh.py <文件>。