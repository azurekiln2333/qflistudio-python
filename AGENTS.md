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

## 协作规则（用户 2026-12-02 批准）

- 回答先给结论，再给证据（file:line、命令输出、SHA、run ID）。不写防御性、含糊的话。真不知道的事只说一句，并写明用什么检查解决。
- 界面文案直接陈述事实和数据范围，例如“统计从 {date} 开始”。不写“可能未包含……”这类提醒。
- 每完成一处改动就提交。每次提交后立即推送。提交信息用 Conventional Commits，英文祈使句。不加 AI 署名。
- 临时 worktree、仓库副本和临时文件只建在 `E:\MyNewProjects\Temp\<仓库>-<用途>-<YYYYMMDD>` 下。
- 通过校验并合入 main 后，把临时文件和副本移到 `E:\MyNewProjects\Temp\ARecyclerBin\`。worktree 用 `git worktree move` 移入回收目录。不要删除任何文件，由用户清空回收目录。
- 只在 main 上执行最终分支和 worktree 清理。把已合并分支对应的 worktree 移入回收目录。
- 不在仓库和工作区目录放临时文件。不提交缓存、日志、下载产物和密钥。
- 本机不跑构建、测试、分析和依赖安装。全部在 GitHub Actions 跑。gh 已登录，直接读 run 状态和日志。
- 每次推送后修到 CI 全绿再汇报。
- 仓库不放签名密钥。正式签名由私有仓 `qflistudio-release` 统一完成。仓库 CI 只产出未签名或 debug 签名的包。
- 改代码或工作流：先推到分支并开 PR。PR 上的 CI 全部 success 后才能合入 main。只改文档和 Trellis 记录可以直接推 main。
- 构建和测试工作流必须有 `pull_request` 触发，保证 PR 上能跑 CI。
- 只保留 `main` 一个分支。分支合入 main 后，删除本地分支和远端分支，把对应的 worktree 移到 `E:\MyNewProjects\Temp\ARecyclerBin\`。
- 过时且未合入的分支先打 `archive/<分支名>` 标签。推送标签后再删除分支。在 Trellis 记录保留的 SHA。
- 最终执行 `gh pr list`。结果必须为空。
- CI 状态用 gh 读：`gh run list --branch main`。main 最新提交的全部工作流都要是 success。
- 在 Git Bash 里用 herdr 发 `/new`、`/model`、`/thinking` 这类斜杠命令时，先设 `MSYS_NO_PATHCONV=1`，或改用 PowerShell。否则 Git Bash 会把 `/new` 改写成 `D:/ProgramFiles/Git/new`。
- 主 agent 使用 `gpt-6-astra`，推理强度设为 `ultra` 或 `xhigh`。Pi worker 使用 `newapi/gpt-6.1-sol`，推理强度设为 `max`。
- Pi 遇到断流、429、断开或超过 100 轮时，发送 `/new`。随后完整重派任务。
- Pi 因并发限制重派三次仍失败时，切到 `newapi/deepseek-v4.1-flash`。然后完整重派。新任务先切回 `newapi/gpt-6.1-sol`。
- 给 Pi 派任务时，写清仓库、目标、验收条件和本节规则。
- README 只写给用户：英文 README.md，简繁中文放 docs/。构建、测试、CI、签名和验收记录写进 docs/development.md。
