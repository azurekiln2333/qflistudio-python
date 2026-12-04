# PR 3 component merge and main acquisition receipt

## Immutable source identities

PR 3 merged at 2026-12-04T06:17:22Z as
`e22bff3a8d3dd002a09f1f0a6d6d1d716869c626`.
Its reviewed head was `efba90f8e2992381ee392a13df635603a3e28841`.
The merge tree equals the reviewed PR tree. The component merge is accepted;
the cross-app task remains in progress for the integration gates below.

## Final PR validation

All nine workflows and all 16 jobs succeeded at the reviewed PR head, attempt 1.

| Workflow | Run ID |
| --- | --- |
| App hosted checks | `47273155001` |
| App Android package | `47273154540` |
| App Apple packages | `47273154729` |
| App Linux package | `47273154920` |
| App Windows package | `47273154632` |
| App OHOS package | `47273154532` |
| Native Android build | `47273154531` |
| Native Apple build | `47273154646` |
| Native OHOS build | `47273154891` |

## Merge-push validation checkpoint

The following runs are bound to merge SHA
`e22bff3a8d3dd002a09f1f0a6d6d1d716869c626`, event `push`, branch `main`,
attempt 1. This is a fixed observation while preparing this receipt, not a live
status display for later documentation commits.

| Workflow | Run ID | Observed conclusion |
| --- | --- | --- |
| App hosted checks | `47280159437` | success |
| App Android package | `47280159393` | success |
| App Apple packages | `47280159497` | queued at checkpoint |
| App Linux package | `47280159367` | success |
| App Windows package | `47280159412` | success |
| App OHOS package | `47280159509` | success |
| Native Android build | `47280159408` | success |
| Native Apple build | `47280159415` | queued at checkpoint |
| Native OHOS build | `47280159378` | success |

Final main checks are selected by exact `head_sha` from the repository Actions
API after the documentation closeout. Documentation paths are filtered out of
push triggers, so root dispatches all nine existing workflows on that final
main revision. A manual Android run skips the main-push-only acquisition block;
it does not replace the successful acquisition evidence below.

## Main-only public classifier acquisition

App Android run `47280159393`, attempt 1, job `144863516205`
(`Android release APK`) succeeded. Step 9 succeeded and reported at
2026-12-04T06:40:20Z:

> Fetched 2 frozen classifier source files at a41ff44c81426da2fd8f0ace5d152984e6bbad8c

The source implementation verifies repository/owner identity, exact commit,
Git blob identity, size and SHA-256 before writing the two approved files.
The emitted metadata path is
`build/reports/app-android/public-classifier-source.json`.
The files stay under runner temporary storage and are not executed or uploaded.

Step 13, `Upload Android inspection evidence`, succeeded. GitHub artifact
`app-android-evidence` has ID `15817080110`, size 16166 bytes and digest
`sha256:1d8b05e77e9a50e349c30230b1e63397743626a89a9304e5c62c7d37720e92ad`.
The API binds it to the same run and merge SHA. The successful fetch and upload
logs were read; archive members were not downloaded or independently inspected.

The same step 9 inspected the diagnostic unsigned AGP toolchain APK and logged
27 ZIP entries, size 814556 bytes and full APK SHA-256
`881c877b81a76ff244ba8cbb2a62a8dad6ddf4475cad2fb835f4c9b5bd2aafef`.
The profile checks the same open APK before and after inspection. It records
raw central/local fields without canonical inventory conversion.

The separate app artifact `app-android` is ID `15815923377`, size 41465145
bytes, digest
`sha256:fc0bb8446791254318e67185740c6473affc933a2ce4a402f9ec0d3823cea20d`.
Artifact archive digests are distinct from the standalone toolchain APK hash.
The app APK is debug-key signed; the diagnostic toolchain APK is not a published
release candidate.

## Integration gates retained

- Core's accepted source is available at
  `97cad7ed134f6f9f3f1dae00a1a4a51586b4a524`; see
  [Core source delivery](core-source-delivery-receipt.md).
  Python adoption, receiver synchronization and runtime/Ability integration
  remain pending, and `core_implementation_sha` stays null.
- Next UID execution, immutable harness/uploader/verifier pins, signer and
  device acceptance remain open.
- Public classifier acquisition does not adopt the canonical ZIP adapter.
  No candidate, gate, promotion or final toolchain upload was emitted.
- OHOS interop remains unavailable. Packaging success is not device acceptance.
- Builds and tests ran only on GitHub-hosted runners. No artifacts, SDKs,
  installations or build caches were downloaded to the workspace.
