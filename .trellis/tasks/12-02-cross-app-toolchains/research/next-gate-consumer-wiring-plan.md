# Next-gate consumer wiring — proposed diff map

Status: **DRAFT preparation.** This document is not adoption, implementation,
green evidence, or permission to change any API, workflow, record or schema.
Records, members and interface names below are the **frozen contract shapes**;
the missing items are implementation pins, not contract text. Source evidence is
Python main `ed1136d7889300c8f3c4a948b43f9fb2a6c88da0`. No hosted run was
dispatched or re-queried, and no artifact was downloaded, for this document.

## 1. Contract objects read for this draft

| Object | Immutable identity | Lines used here |
| --- | --- | --- |
| Contract draft (amendment 1) | Next `67b384e0be946af43796852ceb920f15ee0b5c42`, blob `63d5e5dc721ffe712c5d24d4488fe153bf89f51d` | C3-20, 32-36, 44-59, 97-129, 147-166, 197-204, 297-307, 392-401, 445-454, 467-478, 503-513 |
| Record schema | same commit, blob `6a26e4ee516724c7555665e7a5e58bef126e1a20` | S12-21, 60-84, 130-139, 191-213, 238-262, 360-422, 435-478 |

Both were read with `git show <commit>:<path>` from the read-only contract
checkout. Local sibling copies were not used as authorities. Citation style:
`C<n>` = contract draft line, `S<n>` = schema line.

Frozen and therefore **not** open questions:

- Caller job graph `toolchain_candidate` → `toolchain_gate` → `toolchain_promote`,
  where the middle job is a job-level reusable workflow call to
  `azurekiln2333/qflistudio-next/.github/workflows/android-toolchain-gate.yml@<full40>`
  equal to `nextSha` (`C83-95`, `S265-274`).
- Artifact names and member sets for candidate, package, both probes, gate,
  final and promotion (`C44-59`).
- The thirteen required reusable inputs and their only permitted sources
  (`C100-114`), the five `upload_candidate` outputs (`C116-129`, `S191-213`) and
  the five `upload_gate_evidence` outputs (`C161-166`).
- Record shapes: `$defs/provenance`, `$defs/gateReceipt`, `$defs/promotionReceipt`,
  plus `$defs/candidate`, `$defs/finalReference`, `$defs/gateReference`,
  `$defs/oidcIdentity` (`S360-422`, `S435-478`, `S238-262`).
- The authenticated-writer and independently-hashed rules (`C392-454`,
  `C122-127`, `C197-204`).

Still missing and blocking (implementation, not contract): §7.

## 2. Current state of the one Python workflow that must change

`qfli_python/.github/workflows/app-android.yml`, currently job key `android`
(`:52-55`), with `working-directory: qfli_python` (`:46-49`) and
workflow-level `permissions: contents: read` (`:39-40`). The candidate graph
must use the frozen job key `toolchain_candidate`; implementation must rename
this existing job key while preserving its ordinary build and upload chain.

| # | Step (lines) | Role today |
| --- | --- | --- |
| 1-2 | `Check out app` (`:66-70`), `Set up Flutter and shared core` (`:72-75`) | checkout; Core default `476a30ac…` unchanged |
| 3-6 | JDK/SDK (`:78-128`), `Build release APK` (`:130-137`), signature/ABI inspection (`:140-208`), ELF/16 KiB inspection (`:211-251`) | ordinary app production |
| 7 | `Stage exact application runtime and leased Python data` (`:254-272`) | `toolchain_package.py stage`; exports the three `QFLI_TOOLCHAIN_*` values |
| 8 | `Build and inspect diagnostic-only Python toolchain APK` (`:274-355`) | CMake/strip `:283-313`, `prepare` `:314-317`, `:toolchain:assembleRelease` `:318-327`, exactly-one-APK guard `:328-333`, copy `:338-341`, `inspect` `:342-345`, ZIP profile `:346-348`, main-push classifier fetch `:349-353`, `diagnostics` `:354-355` |
| 9-13 | `Stage Android artifact` (`:357-376`), `Upload Android package` (`:378-386`), conclusion (`:388-392`), `Upload Android inspection evidence` (`:394-401`), summary (`:403-419`) | ordinary app delivery; preserve this existing chain when renaming the job |

All described existing workflow steps and their commands remain unchanged except
for the required job-key rename and later summary wording. Candidate record and
upload steps are new and are appended after the existing ordinary app uploads.
The existing diagnostic toolchain build still runs before ordinary app staging;
its pre-existing failure ordering is not changed by this draft.

## 3. Target graph in this repository

The existing job key `android` must be renamed to the frozen caller key
`toolchain_candidate`, retaining its current steps and dependencies. Candidate
provenance/staging/upload steps are appended only after its existing ordinary
app package and evidence upload steps (`:378-401`); step names are not aliases
for workflow job keys. The other two frozen caller jobs are separate jobs:

```text
toolchain_candidate   needs: none; renamed existing android producer job
  └ preserves the app build/runtime/ordinary uploads, then emits 5 candidate outputs
toolchain_gate        needs: [toolchain_candidate]
  └ job-level uses: azurekiln2333/qflistudio-next/.github/workflows/android-toolchain-gate.yml@<nextSha>
  └ with: all thirteen inputs bound exactly (C116-119); emits 5 outputs
toolchain_promote     needs: [toolchain_candidate, toolchain_gate]  (C155-157)
  └ re-verifies, uploads the three unchanged members, emits final id/digest,
    creates/signs/uploads the promotion receipt (C467-478)
```

Two structural constraints follow from that graph.

**Independence from new gate-path failures.** The current job performs diagnostic
toolchain build/inspection before ordinary app staging (`:274-355`), so an
existing failure in that work can already skip ordinary app upload. This draft
does not claim to change that behavior. To prevent **new candidate-provenance,
candidate-upload, gate or promotion failures** from suppressing ordinary app
delivery, rename the current producer job to `toolchain_candidate` and append
candidate record/stage/upload steps only after its existing ordinary artifact and
evidence uploads (`:378-401`). Keep `toolchain_gate` and `toolchain_promote` as
separate jobs. Their failures cannot retroactively suppress the uploaded
`app-android` or `app-android-evidence`; do not retag or alter either artifact.

**Per-job permissions.** Workflow-level `contents: read` (`:39-40`) stays. The
attestation permission is granted only on the reviewed writer job
(`C445-454`): a job-scoped `permissions:` block with `id-token: write` and
`attestations: write` on the signing job, and nothing added to
`toolchain_candidate`'s native-executing steps. Attestation OIDC permissions are
not needed on any job that executes candidate or packaged code. Whether the
caller can grant these to a reusable-workflow invocation is a reviewed-caller-YAML
item (`C167-179`), not a contract gap.

## 4. Candidate job: additive diff map

| New step (proposed id) | Frozen requirement | Existing anchor it must reuse |
| --- | --- | --- |
| `write_candidate_provenance` | Closed `$defs/provenance` record. Use the authoritative complete required/property lists in schema `S360-388`; key identity includes `schema:1`, `recordType:"qfli-toolchain-provenance"`, `toolchainId`, repository/repositoryId/repositoryOwnerId, workflowPath/workflowId, sourceSha, `branch:"main"`, `event` ∈ {push, workflow_dispatch}, runId, runAttempt, version, applicationId, longVersionCode, abis, apk, manifestSha256, capabilitiesSha256, payloadSha256, runtimeInputs, signing and pins. This summary is not a substitute for the closed schema. | `prepared.json` manifest/capability/native records (`toolchain_package.py:465-473`), `stage.json` runtime records (`:344-356`), and canonical/hash/file helpers (`:55,94,112,120`). |
| `stage_candidate_artifact` | exactly `packages/qfli-toolchain-pyflow-<version>-android-arm64-x64.apk`, `toolchain-provenance.json`, `SHA256SUMS` (`C44-47`) | subject path already built at `app-android.yml:338-341` |
| `upload_candidate` | the reviewed upload wrapper; emits exactly `artifact-id`, `artifact-digest`, `subject-sha256`, `job-id`, `run-attempt` (`C119-129`) | new wrapper; see §7 I1 |

The `toolchain_candidate` job exposes the frozen five outputs by direct mapping:
`candidate_artifact_id` ← `steps.upload_candidate.outputs.artifact-id`,
`candidate_artifact_sha256` ← `.outputs.artifact-digest`,
`candidate_apk_sha256` ← `.outputs.subject-sha256`,
`candidate_job_id` ← `.outputs.job-id`, and
`candidate_run_attempt` ← `.outputs.run-attempt` (`C106-121`). These are the
job-output names consumed by the gate; they do not replace the upload step's
frozen output names.

Existing step `diagnostics` (`toolchain_package.py:800-842`) stays as-is and is
not an input to any of these steps. Its report is not release authority
(`C122-127`): it writes `releaseEligible:false` and `publication:"blocked"`
(`:818-819`), and its `stagedApk.sha256` (`:828-831`) is a convenience hash, not
a contract claim. The candidate subject hash must be recomputed by the wrapper
over the exact APK path, not copied from that report.

`payloadSha256` is the SHA-256 digest of the `apk-entry-inventory/1` array's
canonical UTF-8 JSON bytes, with no BOM or terminal LF (`C216-223`, `C234`,
`C284-293`; `S362`, `S384`). The array itself contains every non-signature
regular APK member. The producer cannot fill the digest today:
`toolchain_package.py` contains no inventory emitter, and the accepted release
classifier CLI is not canonical inventory (see `release-integration-boundary.md`).
This is §7 I4, not a schema question.

## 5. Gate and promotion: what the caller must and must not do

**Gate inputs.** The thirteen frozen inputs have three distinct source classes
(`C97-114`):

- `producer_repository`, `producer_sha`, `producer_run_id`,
  `producer_run_attempt` come from the active caller context
  (`github.repository`, `github.sha`, `github.run_id`, `github.run_attempt`).
  They must equal those active values; no previous-run or caller-overridden
  identity is valid.
- `candidate_artifact_id`, `candidate_artifact_sha256`,
  `candidate_apk_sha256`, `candidate_job_id`, `candidate_run_attempt` come
  directly from the corresponding `needs.toolchain_candidate.outputs.*` fields.
  The workflow expressions must be exact and have no fallback (`C106-110`,
  `C116-121`).
- `contract_sha`, `core_sha`, `next_sha` come from the reviewed immutable trust
  policy, and `toolchain_id` comes from the frozen catalog (`C111-114`). These
  are reviewed constant/configuration values, not candidate outputs. A literal
  is acceptable only when it is the approved immutable value; a workflow
  dispatch, repository-variable override or unreviewed fallback is not.

N4 tests wrong source class, previous run/attempt and fallback substitutions;
it does not forbid reviewed immutable pin constants or the catalog value.

**Gate outputs.** `receipt_artifact_id`, `receipt_artifact_sha256`,
`receipt_subject_sha256`, `receipt_writer_job_id`, `receipt_run_attempt`, mapped
through `jobs.receipt.outputs` ← `steps.upload_gate_evidence.outputs`
(`C147-148`, `C161-166`). Failure yields no usable outputs (`C165-166`).

**Promotion.** `needs.toolchain_gate.result == 'success'`, then: download the
gate evidence artifact by output ID; verify its exact closed member set and
checksums, the receipt subject/attestation and the gate archive digest; re-download the candidate by ID/hash and verify all three
original members; upload those three unchanged members once under
`qfli-toolchain-pyflow-android`; then create, sign and upload
`toolchain-promotion.json` + `toolchain-promotion.sigstore.json` + `SHA256SUMS`
(`C44-59`, `C467-478`, `S447-458`). Only `upload_final` may supply final
artifact ID/digest (`C475`, `S455`).

A missing or failed post-upload promotion leaves the final artifact ineligible
(`C477-478`). That is a release-state property, not a framework rewrite of the
promotion step.

## 6. Digest, member and independent-verification chain

The uploader, gate and promotion writer must each hash what they actually
received. Copying a bound claim from a caller-supplied value is a hard failure
(`C122-127`, `C168-188`, `C467-474`).

| Value | Declared domain | Existing producer anchor |
| --- | --- | --- |
| artifact `sha256` | downloaded Actions archive bytes, equal to API `digest` suffix (`C227`) | none today; new in the upload wrapper |
| APK / member `sha256` | exact uncompressed bytes, never a reserialization (`C228`) | `sha256_file` (`toolchain_package.py:112`), `sha256` (`:108`) |
| `manifestSha256` | raw `assets/qfli-toolchain/manifest.json` member (`C229`) | `prepared.json` (`:465-473`), rechecked `:711-714` |
| `capabilitiesSha256` | frozen canonical dual-profile document (`C230`) | `validate_capabilities` (`:136-228`) |
| candidate ↔ final members | three members byte-identical; archive digest may differ (`C76-79`, `S478`) | `inspect` already enforces member equality (`:728-746`) |
| promotion receipt subject | signed over canonical promotion bytes (`C474-478`) | new |

Existing evidence that the member chain already works at the Python layer:
`inspect` fails when the packaged runtime is not byte-identical to the same-run
app APK (`toolchain_package.py:740-744`), when native records differ
(`:728-739`), and when lease assets differ (`:747-769`). The gate additionally
requires `apk-entry-inventory/1` equality, which is a separate domain (§7 I4).

**Scratch copies are allowed.** Next may copy the candidate APK to runner
scratch, align and sign that copy with an ephemeral debug key, and record both
the original and test-signed hashes (`C297-307`). What is forbidden is promoting
that signed copy, rebuilding the extension as a substitute, or changing the
closed candidate/final member sets (`C47-55`, `C542`). A global "no second copy"
rule would contradict `C299-301`; only the closed sets are constrained.

**Authentication, not TTL.** The gate receipt signer must be the reusable Next
workflow at `nextSha`, with caller identity at `producerSha`, verified from the
same cryptographically verified subject/certificate result, including
`RunInvocationURI` with the exact attempt (`C392-443`, `S238-256`). Validity is
authentication plus exact run/attempt plus artifact availability: metadata
expiry and unavailability fail (`C503-513`, `S391-445`), and a rerun requires a
fresh candidate/gate/promotion (`C519-531`). No standalone receipt lifetime or
grace window is frozen; none may be invented here.

## 7. Missing implementation pins, with owners

| ID | Missing item | Owner | Blocks |
| --- | --- | --- | --- |
| I1 | Reviewed upload wrapper implementing `upload_candidate` with the five outputs, plus its exact action pins (`C119-129`) | Python + root review | §4 candidate upload, §5 promotion download |
| I2 | Green `android-toolchain-gate.yml` at the pinned `nextSha`, including `package_checks`, `probe_api29`, `probe_16k`, `receipt` and hosted two-APK Next-UID, signer-set, API 29 and 16 KiB evidence | Next | `toolchain_gate` job |
| I3 | Reviewed caller-side gate invocation YAML: job key `toolchain_gate`, name `Next toolchain gate`, the thirteen exact input expressions, and the `needs`/permission block (`C116-119`, `S265-274`) | Python + root review | gate job shape |
| I4 | Canonical `apk-entry-inventory/1` emitter owned by Next implementation, with Release owner review/acceptance of the independent actual-ZIP safety/type scan and exact name-to-path mapping. The accepted classifier CLI is not this emitter. | Next implementation + Release review/acceptance | `payloadSha256`, `payloadInvariant` |
| I5 | Producer repository numeric identity (`repositoryId`, `repositoryOwnerId`) inside the workflow. Today the only numeric-identity checks are `fetch_public_classifier.py:23-24,141-161` for a different repository; no producer self-identity check exists | Python + root | `$defs/provenance` and `$defs/producer` required fields (`S62-73`, `S362`) |
| I6 | Verifier profile: pinned verifier/trust root and the eligibility blocker proving reusable signer commit, caller config/source and attempt invocation survive verification (`C445-463`) | Next + release owner | promotion verification |
| I7 | Reviewed publish/retention trigger for promotion: the frozen selector name is single (`C51`, `C527-531`), so a second promoted upload must not overwrite or duplicate it | Root decision | when `toolchain_promote` may run |
| I8 | Core receiver adoption notice | Root user decision | `core_implementation_sha`; default stays `476a30ac…` |

## 8. Negative scenario matrix

Condition → required rejection point. "Existing anchor" means the concept
already has code in this repository; "new" means it must be written against the
contract line.

| ID | Condition | Reject at | Anchor |
| --- | --- | --- | --- |
| N1 | Record `sourceSha` ≠ checkout `GITHUB_SHA` | before any uploader call | `native_handoff.py:56-58` binds SHA to HEAD; `S245` |
| N2 | `branch` ≠ `main` or `event` ∉ {push, workflow_dispatch} | before record creation | `app-android.yml:3-36`; `S70-71` |
| N3 | PR run attempts a release record | before record creation | `app-android.yml:18-31`; `C492-495` |
| N4 | Active-caller identity, direct candidate output, or reviewed-pin/catalog value is sourced from the wrong class, previous run/attempt, or an unreviewed fallback/override | gate input construction | `C100-121`, `C130-137` (verify exact mapping; reviewed immutable pins/catalog are allowed) |
| N5 | `candidate_run_attempt` ≠ active attempt, or partial-rerun inherited `needs` | gate input construction | `C135-137`, `C519-524` |
| N6 | Artifact or subject output differs from the reviewed `needs` chain | gate writer and promotion writer | `C167-188` (new guard) |
| N7 | Downloaded archive digest ≠ API digest, or restored member ≠ archive member | after each download | `C503-510` (new guard; `app-ohos.yml:83-89` shows the fail-closed download form) |
| N8 | Candidate members changed on final upload, or the test-signed APK promoted | promotion | `C473-474`, `C542`; `S478` |
| N9 | Promotion created before the final uploader output exists | promotion | `C475-477`; `S455` |
| N10 | Stale `stage.json`/`prepared.json` or APK is reused across source/run/attempt | candidate provenance/staging before upload (new guard) | `toolchain_package.py:304-318` creates a fresh stage directory; `inspect` (`:711-714,800-813`) checks internal manifest/member consistency but does not bind records to active workflow source/run/attempt. Bind those identities in the new producer/wrapper before candidate upload, per `C102-110,131-137`. |
| N11 | Extra APK placed beside the subject | `diagnostics` and the wrapper's closed set | `toolchain_package.py:807-810`; `C47-55` |
| N12 | Native or lease member added, removed or re-hashed | `inspect` and gate inventory | `toolchain_package.py:728-746`, `:747-769`; `C284-293` |
| N13 | Diagnostic report presented as a contract record | test | `toolchain_package_test.py:424-451`; `C122-127` |
| N14 | Gate receipt signed by the wrong workflow, without the exact attempt, or by claims unioned across verification results | verifier | `C403-443` (new guard) |
| N15 | Expired or missing artifact/attestation, or a receipt whose subject is unreachable | verifier | `C503-513`, `C477-478` |
| N16 | Second attempt re-uses the frozen final name | promotion start | `C527-531` (new guard, I7) |
| N17 | A failure in a new candidate-provenance/upload, gate or promotion step suppresses or alters already-uploaded `app-android` or `app-android-evidence` | ordering review | Append new candidate steps after ordinary uploads in renamed `toolchain_candidate`; keep gate/promote separate jobs. Existing toolchain build failures before ordinary staging retain today's behavior (`app-android.yml:274-401`). |

A pull request validates the edited source through the existing `pull_request`
workflow paths, including hosted app-check tests and Android packaging. Candidate
provenance/upload/gate/promotion work is skipped on PR events; PR validation does
not produce a candidate or promote a final artifact. Main-run candidate and
promotion eligibility remain governed by the frozen producer event and run
checks.

## 9. Narrow change set when the pins arrive

Paths are relative to the `qfli_python` checkout root (`app-android.yml:47-49`).

- `qfli_python/.github/workflows/app-android.yml` — rename the existing job
  key `android` to the frozen caller key `toolchain_candidate`, preserving its
  existing build, runtime staging and ordinary app upload chain; append new
  candidate record/stage/upload steps only after ordinary artifact/evidence
  uploads (`:378-401`). Add separate `toolchain_gate` and `toolchain_promote`
  jobs with the frozen `needs`/call graph. Candidate steps do not run for PR
  events; PR source validation remains in PR CI and never promotes a candidate.
  The existing pre-upload diagnostic toolchain build still gates ordinary app
  staging as it does today. The frozen four-field `release-artifacts.json:10-14`
  selector remains unchanged.
- `qfli_python/tool/ci/toolchain_provenance.py` (proposed new module) —
  canonical provenance assembly and candidate-member staging, importing
  `load_json`, `canonical_json`, `sha256_file` and `require_regular` from
  `toolchain_package.py` rather than duplicating them.
- `qfli_python/tool/ci/toolchain_package.py` — additive only; `diagnostics`
  stays (`:800-842`), plus optionally one new subcommand if `payloadSha256`
  cannot be produced elsewhere.
- `qfli_python/tool/ci/*_test.py` — synthetic cases for N1-N17 and
  wrapper-specific archive/subject failures once I1 exists. N10 freshness
  binding and N17 upload ordering must be covered explicitly.
- `qfli_python/.trellis/spec/backend/app-ci.md` §8 — extend the
  "Keep the output diagnostic-only until…" bullet once wiring exists.

Not in scope: `lib/**`, capability JSON semantics, OHOS manifests, the Core
default pin, the release metadata field count (`C32-36`), and `app-check.yml`.

## 10. Open owner decisions

1. Root: confirm the implementation renames existing job `android` to the
   frozen key `toolchain_candidate`, retaining ordinary app steps and placing
   candidate upload after ordinary app/evidence uploads. There is no alternative
   `android`-job alias for the candidate job.
2. Root + release owner: verifier pin and the `C445-463` eligibility blocker (I6).
3. Root: the publish/retention trigger for `toolchain_promote` (I7).
4. Next: gate workflow source at `nextSha` and its test-catalog/plan paths.
5. Next implementation + Release review/acceptance: canonical inventory emitter (I4).
6. Root user: Core receiver adoption notice (I8); default stays
   `476a30acee21dc486ee2849dd8064a7be665e4d5`.

## 11. Verification of this revision (static only)

- Contract and schema were read with `git show
  67b384e0be946af43796852ceb920f15ee0b5c42:<path>`; the draft is 586 lines and
  the schema 481 lines. Blob IDs are listed in §1.
- Every Python `file:line` reference was re-read from the working tree after
  the rewrite: `app-android.yml` (line anchors 3-55, 66-75, 78-137, 140-208,
  211-251, 254-272, 274-355, 357-401, 403-419), `tool/ci/toolchain_package.py`
  (55, 94, 108, 112, 120, 136-228, 304-356, 385-473, 702-769, 800-842),
  `tool/ci/toolchain_package_test.py` (424-451), `tool/ci/native_handoff.py`
  (56-58, 64-71), `tool/ci/fetch_public_classifier.py` (23-24, 141-161),
  and `.github/release-artifacts.json` (3, 10-14).
- Contract-line citations were checked one by one against the file content
  shown above; where the user-supplied range and the file disagreed, the file
  line was used.
- No build, test, analyzer, formatter, install, download or CI dispatch ran.
