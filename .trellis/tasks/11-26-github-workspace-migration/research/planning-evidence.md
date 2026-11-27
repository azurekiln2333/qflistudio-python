# Planning evidence, 2026-11-26

## Direct repository inventory

- Source root: `D:\MyNewProjects\qfli_python`; current branch
  `ci/app-packages-20261117`; initial commit
  `a2f9e759c5cfeb431fb25649432e5a7c55235511`.
- Target: `E:\MyNewProjects\QFLIProjects\qflistudio-python`; initial clean
  `main` at the same commit. The singular parent path does not exist.
- Source has 18 initial status entries: three changed native workflows,
  `.gitattributes`, `native/CI.md`, desktop CMake/port changes, and untracked
  app workflows, composite action, package task, CI helpers, MSVC inputs and installer.
- Source fetch remotes: GitHub, Gitee, GitLab, GitCode and CNB. Source `origin`
  pushes to all five; target `origin` fetches/pushes GitHub only.
- Existing remote-tracking refs all initially resolve to the baseline. They are
  cached evidence only, not live proof of every remote's current head.
- `.gitignore` excludes `.agents`, Trellis specs/scripts/workflow/workspace and
  runtime state. Inspect tracked inventory before concluding any is absent.
- `native/third_party/micropython` gitlink:
  `ecfdd5d6f9be971852003c2049600dc7b3e2a838`; initially uninitialized.

## Herdr coordination

Caller environment confirms `HERDR_ENV=1`, workspace `w50`, pane `w50:p1`.
Four pi panes in the same source cwd were idle before dispatch. Their visible
status confirmed `gpt-6.1-sol` after `/model gpt-6.1-sol`. Read-only assignments:

| Pane | Responsibility |
| --- | --- |
| `w50:p2` | Live remote heads, branches, generated/tracked hazards |
| `w50:p3` | Portable Trellis and agent instructions |
| `w50:p4` | Hosted native/Flutter/test/package delivery |
| `w50:p5` | Target comparison and scoped cleanup inventory |

Destination `w6T:p1` was verified as Codex in the target cwd and received a
read-only waiting notice. It was explicitly told this was not final handoff.
Core `w63:p1` was verified before dependency coordination.

## Core coordinator reply

The core coordinator reported through Herdr:

- Canonical repo: `azurekiln2333/qflistudio-core`.
- Canonical destination sibling name: `qflistudio-core`.
- Dart package/import name remains `qfli_studio_core`.
- App dependency: `../qflistudio-core`; vendor overrides use its tracked
  `vendor/re_editor`, and `vendor/xterm` when required.
- Existing CI checkout alias `qfli_studio_core` must be reconciled explicitly.
- Available published baseline: `476a30acee21dc486ee2849dd8064a7be665e4d5`.
- Reported successful core-check run: `45656065902` on that SHA.
- Current Python pin `573d1b6eecf1c2b392ad753264a5a09f62f8335e` is its ancestor.
- This baseline is not a final core migration SHA or Python-compatibility proof.
- Core migration is still planning. No global WSL cleanup owner was established.

## Existing packaging decisions

The existing `11-17-github-app-packages/prd.md` records hosted-only builds/tests,
no signing secrets, unsigned iOS/OHOS packages, macOS ad-hoc signing, an Android
debug-key-signed APK, and checksums/provenance for each package. It requires cloud
success before main integration. Keep these limitations explicit and move any
old local download/verification steps to hosted jobs for the current request.

## Destination acknowledgement

Destination Codex `w6T:p1` acknowledged the exact baseline commit, clean `main`,
and sole GitHub `origin`. It is holding the target unchanged until explicit
ready-to-pull evidence. It reports no task creation, edit, pull, build, test,
installation, package download, or generated output.

## Branch worker findings

Worker `w50:p2` reports fresh bounded `ls-remote` queries on 2026-11-26:

- All five HTTPS remotes advertise only `main` at the baseline commit above.
- Credential-free GitLab SSH probing failed with `Permission denied (publickey)`.
  The repository's heads were independently visible over HTTPS. Write access to
  the SSH transport was not established; no mirror push is required by this task.
- Exactly two source local branches exist, both at baseline. Ancestry comparison
  is `0/0`, so there is no currently committed feature branch to merge.
- No tags, stashes, notes or replacement refs were found. One source worktree.
- The packaging work is uncommitted and must be preserved before branch cleanup.
- Baseline has 41 image/icon binaries plus the tracked compiled native output
  `ohos/entry/libs/arm64-v8a/libqfli_py.so` (2,553,760 bytes).
  An ignore entry does not untrack this file. A hosted replacement path must
  precede its removal from the source tree.
- `git fsck --full --no-reflogs --unreachable --no-progress` reported no
  unreachable commits and 70 unreachable blobs. Blob content was not read.
  Keep the original `.git` until preservation and handoff are complete.
- The source MicroPython path contains a clean detached shallow repository at
  the pinned commit but lacks superproject submodule registration. Target lacks
  MicroPython Git metadata. Do not misreport either as recursively initialized.

## Portable Trellis worker findings

Worker `w50:p3` reports:

- A fresh clone lacks `workflow.md`, `config.yaml`, 28 non-cache script files,
  two runtime-agent definitions, three spec guides and 46 shared skill files.
- 23 spec files and two developer journal/index files are already tracked.
  Broad ignore rules still hide newly authored files in those areas.
- `.trellis/.gitignore` is itself ignored by root `.gitignore:86`. A clone
  therefore lacks its private runtime/session exclusions. Preserve equivalent
  exclusion rules before exposing portable Trellis paths.
- 75 non-cache ignored task files need a retention review. Some contain
  authored delivery notes; others appear to be reproducible probes or scratch
  messages. Their names alone do not establish safe publication or deletion.
- `AGENTS.md` has no cloud-only execution rule. Add it and reconcile contradictory
  local execution guidance before handing off to new agents.
- `.codex/hooks/inject-workflow-state.py:218,238-243` references missing
  Trellis dependencies. Shared hooks use relative commands; user trust stays local.

## Hosted CI worker findings

Worker `w50:p4` queried GitHub read-only and reports:

- Exactly three workflows are currently registered: Native Android, Native OHOS
  and Native Apple. Five app workflow files exist only in the dirty source tree.
- Native runs for baseline `a2f9e759c5cfeb431fb25649432e5a7c55235511` succeeded
  on 2026-11-17: Android `44010791481`, OHOS `44010791495`, Apple `44010791418`.
  Job metadata confirms successful build/inspection/upload steps.
- Seven artifacts belong to that SHA: Android x3, OHOS x2, iOS XCFramework and
  macOS universal dylib. Metadata reports expiry on 2026-12-01. No package
  contents were downloaded or independently checked in this planning pass.
- No app-package artifacts or separate hosted-test workflow are registered.
  The latter is already required by the existing package task's R11.
- The existing green native runs do not validate the three modified native
  workflows or other uncommitted source. New final-commit evidence is required.
- App OHOS packaging currently consumes the tracked native SO instead of
  compiling it (`app-ohos.yml:65-67`). Remove that dependency only after hosted
  native production and exact provenance handoff are verified.
- Package definitions inspect binaries and packaging, but do not establish
  application/device runtime acceptance (`tool/ci/README.md:39-46`).
- Current `app-setup/action.yml:24-25,41` uses the old sibling alias and core pin.
  Native, Flutter, and package stages need an explicit aligned source contract.

## Destination and cleanup worker findings

Worker `w50:p5` confirms both committed baseline trees equal
`5bdbe4fafe92e419621af3d3470365550e533d5a`. This equality excludes the dirty
source and ignored portable material, so it is not migration completion.

Dependency references requiring review include `pubspec.yaml:14,32`,
`pubspec.lock:378,385`, `tool/build_python_ohos_audit.ps1:32`,
`tool/prepare_python_content_audit.py:70`,
`tool/prepare_python_debugger_audit.py:92`,
`tool/prepare_python_module_audit.py:81`, `tool/python_audit_inputs.py:81`,
and the three README variants.

Known source cleanup candidates include `.dart_tool`, `android/.gradle`,
`native/build`, OHOS `.hvigor`/`oh_modules`/`node_modules`/build directories,
platform Flutter ephemeral directories, Python bytecode, and local build logs.
These are candidates, not an approved recursive deletion list.

The root `build` directory also contains potentially authored recovery work:
`repair_advanced.py`, `content-drift-analyze.py`, `startup-entry-staged.patch`,
content snapshots and release evidence. Review and preserve unique source
before removing that directory. Exclude private monitoring/session exports.
The tracked ARM64 SO in `ohos/entry/libs` also forbids blanket deletion there.

Read-only WSL listing found five stopped WSL2 distributions. Known image lengths:

| Distribution | Owner/location | Image bytes |
| --- | --- | ---: |
| Ubuntu | `D:\WindowsExt\Subsystem\Ubuntu\Ubuntu_2204.1.7.0_x64`; actual image unresolved | unknown |
| qfli-terminal-test | `D:\MyNewProjects\qflistudio\.artifacts\terminal-runtime-test\ubuntu\ext4.vhdx` | 19723714560 |
| qfli-terminal-al3-clean | Same terminal-runtime-test parent, `al3-clean\ext4.vhdx` | 13742637056 |
| qfli-terminal-al3-test | Same parent, `al3\ext4.vhdx` | 7114588160 |
| qfli-java-build | `D:\MyNewProjects\qfli_java\build\wsl\qfli-java-build\ext4.vhdx` | 84817215488 |

These file lengths are not measured reclaimable space. No distribution was
started and no WSL filesystem contents were read. All identified images are
outside the Python repository. Coordinate owners through Herdr; Python sync
alone cannot establish those products' source-preservation gates.

## Planning outcome

The four research scopes are complete. Technical implementation gates remain:
portable ignored-file review, cloud-only rules, dependency aliases/pins, hosted
tests, six package workflows, native-to-app artifact provenance, final GitHub
validation, source/target comparison, and owner-confirmed cleanup.
At the close of planning, no implementation, push, pull, merge, local build,
test suite or cleanup had occurred. The user subsequently approved execution
on 2026-11-27. Current execution evidence is in `execution-evidence.md`.
Source coordinator pi `w50:p2` replaced the unavailable Codex. Destination/core
Codex must be reverified before handoff; their earlier acknowledgements are
historical, not proof of current capability.
