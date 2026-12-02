# Rollout review and continuation

The continuation steps recorded below describe earlier snapshots. Both PRs have
merged. See the [integration record](integration.md) for the accepted commits,
the cancellation regression, and the branch and worktree inventory.

## Source review

All nine workflows already declare pull_request and workflow_dispatch. The
manifest uses app-android/app-ohos and com.azurekiln.qfli.pyflow. Android already
builds a release APK with debug signing and signature/ABI/alignment inspections.
No additional PR trigger was needed; manifest paths now trigger both consumers.

UI audit covered lib Dart and OHOS ETS/string resources. Five status strings now
state unsupported operations or absent API listings directly. Existing terminal
regression assertions were updated. There are no matching English ARB entries.
Technical compatibility limits and specific runtime errors remain intact.

OHOS review found that direct Hvigor invocations do not inherit Flutter's target
ABI or icon subsetting parameters. The implementation repeats ARM64, target file,
icon subsetting, widget tracking and obfuscation settings. APP inspection compares
every HAP payload file; pack.info replacement has separate identity/equality
checks. Existing HAP ELF and same-run native LOAD-segment inspections remain.
The eleven new negative/positive test methods are discovered by existing hosted
Python test discovery. No local tests or builds were run.

The tracked Trellis public marker is 0.6.17. Template hashes and runtime identity
remain excluded. Both migration stashes and user icon files are preserved.

## Hosted evidence observed before network interruption

PR head 9689aa50fd8cd066fc0db657160219ff34cf518e had the following outcomes when
last read through gh. This head does not contain the new APP implementation.

| Workflow | Run ID | Last observed conclusion |
| --- | --- | --- |
| App hosted checks | 46730097975 | success |
| App Android package | 46730098088 | success |
| App Windows package | 46730098000 | success |
| App Linux package | 46730098177 | success |
| App OHOS package | 46730098267 | success |
| App Apple packages | 46730098305 | queued |

Three standalone dispatch requests returned IDs 46735189124, 46735194846 and
46735203003 before the APP commit could be pushed. Their exact head and outcomes
still need gh verification. Do not treat them as APP-candidate evidence.

The completed APP implementation commit is f26627d. Publication attempts failed
with Git getaddrinfo thread errors and gh ENOBUFS socket-bind errors. The PR must
remain open until the final published head has all checks successful. Resume by
pushing the retained commits, verifying remote SHA, and dispatching missing
standalone native workflows for that exact revision.

## README extension

English, Simplified and Taiwan Traditional user guides are authored in the
approved README worktree. The product name is QFLIPyFlow in Android and OHOS.
The app profile selects StudioProductCatalog.pyFlow. Original root Traditional
and English READMEs were moved with git mv to docs/README.zh-TW.md and
docs/development.md respectively. All user guides contain 40-100 lines and the
same facts/sections; local relative-link inventory found no missing target.
No existing workflow ran Chinese README lint, so no old lint target needed repair.

After review, commit each file separately, push, and integrate documentation.
Update native/PLATFORMS.md to point to developer evidence. Preserve historical
Trellis recovery records unchanged. Recycle the detached README worktree only
after validation and integration. Keep the two retained migration stashes.

## Queued follow-up

The user approved cross-app toolchains after rollout and README work. The next
coordinator must send an explicit contract-frozen notice before implementation.
Python owns a pure Android toolchain APK, OHOS receiver integration and matching
capabilities. Expected Android identity is com.azurekiln.qfli.pyflow.toolchain.
Read the sibling next cross-app-toolchains PRD/design before creating its plan.
No protocol fields, receiver implementation or toolchain source were changed.

## Remaining acceptance

1. Publish all retained source and documentation commits.
2. Obtain successful PR checks at the final feature head, then merge.
3. Commit reviewed task evidence and finish README integration.
4. Run all nine workflows against the final main SHA and inspect every job.
5. Remove merged branch refs, recycle owned temporary worktrees, and verify
   main/origin/main only with no open PRs.
6. Report exact final SHA, workflow run IDs and actual conclusions.
