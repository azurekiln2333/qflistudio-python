# Python product rollout

## Authorization and scope

The user approved sections 0, 1 and 2 of the sibling qflistudio-next product
rollout plan on 2026-12-02, including later PR, branch and recycling rules.
This task owns only qflistudio-python. Central signing belongs to
qflistudio-release. The completed migration is historical context.

## Requirements

- Preserve the global/project execution rules in AGENTS.md, including
  Conventional Commits, per-change pushes, cloud-only validation, PR acceptance,
  main-only closure, and PowerShell or MSYS_NO_PATHCONV=1 for Herdr slash commands.
- Use gpt-6-astra with ultra/xhigh for the coordinator and newapi/gpt-6.1-sol
  with max thinking for workspace Pi workers.
- Review existing Trellis 0.6.17 metadata and publish only portable source.
  Keep template hashes, identity, sessions, secrets and runtime state private.
- Audit user-visible defensive wording. State actual status/coverage directly,
  keep technical facts, and change both language resources when applicable.
- Produce one unsigned OHOS HAP and one unsigned APP through assembleApp.
  Preserve empty signingConfigs and com.azurekiln.qfli.pyflow.
- Preserve the release Android APK, using debug or no signing locally in CI.
- Publish .github/release-artifacts.json using schema 1 and the plan's exact
  Android/OHOS workflow, artifact and file-glob fields.
- Every build/test workflow has pull_request coverage. Code/workflow changes
  require a branch and a PR with all CI successful before merge.
- End with main/origin/main only, zero open PRs and all nine current-main
  workflows successful. Record immutable revisions, run IDs and job results.

## Preservation

Preserve icon/, both migration stashes and all migration backups/receipts.
Temporary worktrees, copies and files belong below the approved Temp tree.
After acceptance move owned temporary files/worktrees to ARecyclerBin;
the user empties it. Do not delete files or modify another checkout.

## Acceptance

1. Repository policy contains all approved collaboration rules.
2. Portable Trellis metadata and the UI audit have reviewed outcomes.
3. Hosted OHOS output includes HAP and APP with inspection and hash evidence.
4. Hosted Android output includes a release APK and existing inspections pass.
5. The release manifest matches the actual uploaded artifact contents.
6. PR CI passes before merge; final main workflows and jobs all pass.
7. Branch/PR/worktree inventory is closed and evidence is recorded here.

Device/GUI acceptance, distribution signing and any new core revision are
separate tasks. Artifacts remain on GitHub.

## Approved README extension

The user additionally approved rollout section 5. Publish user-facing English
README.md, Simplified docs/README.zh-CN.md and Taiwan Traditional
docs/README.zh-TW.md. Match sections and facts across all three, use the displayed
product name, and keep each document at 40-100 lines. Preserve developer material
in docs/development.md or existing spec links. Use the ste-zh Chinese-smooth
profile. Commit each README and the developer document separately.
