# Historical source recovery inventory

These files preserve reviewed authored work found in ignored output roots.
They are historical research source, not active implementation or current
compatibility evidence. Do not run them locally. Some contain old absolute
paths, mutate shared-core content, or perform device/process operations.
Preservation grants no permission to execute or reapply them.

## Copies retained from root build

The original files remain untouched. Copies under `build-source/` match the
original bytes and SHA-256 values. No build, test, script execution or cleanup
was performed to create this inventory.

| Filename | Bytes | SHA-256 |
| --- | ---: | --- |
| repair_advanced.py | 68608 | cf1ea3ded4be152c52b8263fb14fec561491173671d735b916717d5ec443c742 |
| content-drift-analyze.py | 4273 | 85c9bafe9e4b3e4341f0f40e3baa34c342f94d15e1038e9f539bd0dc151ff8c3 |
| content-import-device.ps1 | 2600 | af31037c89efa60990c463532ef140e1ef0023142982454814a07c6abab827ea |
| startup-capture.ps1 | 2420 | 6fc1d5575acd9aab5b31e75f693c3cc98ce34d656771ae731c3eb819626af943 |
| startup-inspect.ps1 | 1841 | 0a38336ace3858304066151723cd3df4f57b57f1f98ff30b382ef2688c5ba504 |
| readme_link_check.py | 2014 | 8f8398fc89577ab4a2eedfae0bcfbbabee00afd30a02951f70cb5e792a42bba6 |
| readme_tw_check.py | 1184 | c5843c4a8203c838aa05b2a2e44fa9a1b12701fbf215346dc9f54f93c61475d5 |
| run-python-focused-window.py | 4132 | 8e2b1b2f749adaab330ec6bdb94591ea02aa30b78645159e687e6eac22ab751a |
| pubspec-zh-prose.md | 351 | 6798545e280b973fb22a9d8254428392e24b968bd33eced00d81d53775d77c3e |
| python-highlighting-zh-prose.md | 186 | 302c30e3fcd9a43476dde1e692f796bd149fe6c8f522d7ea14aa0dff1039e3af |

The initial worker classified seven as authored source distinct from inspected
tracked app files. Independent policy reviewer P4 found three additional authored
files and confirmed the original seven copy hashes. All ten copies match their
originals. A bounded literal scan flagged no credential patterns. That is not
a complete secret-history audit. The staged source receives a further review.

`build/startup-entry-staged.patch` is not reapplied: its startup-progress
implementation is already present in tracked EntryAbility.ets. Retain the
original pending final historical-evidence disposition.

## Archived curriculum research

The reviewed retention allowlist exposes historical delivery/boundary notes,
`probe-features.py`, `probe-modules.py`, advanced probe scripts, the extraction
and answer-checking scripts, `struct_check.py` and authored `b.json` probe input
in the archived curriculum task. Their statements describe October research,
not current runtime acceptance. No historical semantic conflict is silently
resolved by this migration.

The independent review also classified the 26 underscore Python tools under
the archive's research/review-tools as authored probe/parser/answer/semantics
source. Their exact filenames are exposed by narrow archive ignore negations.
They retain historical paths and dependencies; preservation does not authorize
execution. Private review-msg dialogue and generated JSON snapshots remain
excluded. The seven non-underscore review-tools files were already tracked.

## Preservation holds and cleanup exclusion

The coordinator copied 53 known held files (13,244,515 bytes) to the external
backup root `D:/MyNewProjects/_migration-backup/qflistudio-python-20261127`.
Its `preservation-manifest.json` records exact relative paths, lengths and
SHA-256 values. Every copied hash matched. Copies include the known content
JSON snapshots, archive baselines/snapshots/runtime results, cited logs and
private monitor/dialogue files. Private contents were copied opaquely without
display or interpretation and remain outside Git. Originals were retained.
This bounded backup does not certify unclassified build trees disposable.

The following are not yet publication-approved or deletion-approved:

- root build content JSON snapshots, release-evidence/reports and unreviewed files;
- archive Dart/JSON snapshots and review-snapshots with unproven recoverability;
- cited old test logs whose contents have not been reviewed for publication;
- historical patches and remaining unclassified authored recovery material.

Private monitor/session exports and `review-msg-*` dialogue are excluded and
remain unopened. They must not enter Git. Their exclusion is not permission to
publish them later.

Keep the original workspace, output roots and `.git` until all preservation,
GitHub/destination comparison and handoff gates pass. Do not recursively delete
`build`, archived research or `ohos/entry/libs`. WSL/global caches belong to
separate product owners and are outside this task's deletion authority.
