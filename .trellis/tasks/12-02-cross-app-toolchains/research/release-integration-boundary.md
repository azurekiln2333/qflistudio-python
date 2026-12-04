# Release integration boundary

## Accepted classifier delivery — 2026-12-03

Release owner delivery is accepted at immutable release main commit
`3ae0f5b7648df0f3585cbdbb6fb2243b135383d2`. The classifier source blobs are
`e67af3ffe94ace80e3a53cfe587f4355929f9ec0`
(`scripts/android_signing.py`) and
`9303eae8579e2c4beab91a93c64c49a9612d5e15`
(`scripts/VerifiedJarMetadata.java`). Main run `47044240514`, attempt 1, passed
`sdk-tools`, `acquisition-smoke` and `lint-and-tests` at that exact SHA. PR 3
run `47042094440`, attempt 1, passed all three checks at head
`cb00cf1d1fb2e5e3b5f0d34662ba454d369d6fad`; the PR merged as main commit above.
The classifier source and result were reviewed through GitHub API. The official
receipt is now committed at release
`98ebe86568be3e99476e64060d5a5e8abf1b1217`, path
`.trellis/tasks/12-02-toolchain-signing/research/classifier-accepted-api.md`,
blob `956f916f1ded48b20a14929fe6d071b06ac1d9f7`. Root read that exact Git object.
It records 171 passing tests in both runs and separates forged/malformed mocked
unit cases from real API-23 signed fixtures. Real fixtures retain ignored,
mixed-case and lowercase metadata, reject added/removed metadata, and reject
same-name byte changes for lowercase/mixed-case members. The receipt does not
authorize public source redistribution or hosted access to the private repo.

The supported surface is CLI only. Do not import or call private Python helpers.

```text
python3 scripts/android_signing.py inventory --apk APK --output inventory.json
python3 scripts/android_signing.py compare-inventory --before inventory.json --after SIGNED_APK --output signed-inventory.json
```

The CLI emits sorted `{name, size, sha256}` member records and includes
directories. This is not canonical `apk-entry-inventory/1`, whose records use `path`
and include regular payload members. Do not relabel `name` as `path`, filter
records by assumption, or reinterpret the CLI JSON or its digest as canonical
inventory evidence. A separately reviewed adapter must validate the actual APK
ZIP's safety, member type and regular-file set, then prove canonical name-to-path
mapping before emitting contract-format records. Both that adapter and the
mapping acceptance remain open.

The classifier omits only the exact manifest and signature files proved to
belong to verifier-used JAR signers; ignored, unpaired, unproved and case-variant
entries remain. `compare-inventory` requires exact inventory equality and writes
its output only on equality. It compares payload, not signer identity or device
acceptance.

Classification needs Java 17 source-file launch, `apksigner` on `PATH`, and the
exact `build-tools/35.0.0/lib/apksigner.jar`. Set `ANDROID_SDK_ROOT` or
`ANDROID_HOME` to the SDK root; if both are set, they must resolve to the same
path. The JAR must exist at its canonical path. `VerifiedJarMetadata.java` must
sit beside `android_signing.py`. No signature-looking `META-INF/` names means
inventory proceeds without signature verification and retains every ZIP member.
Signature-looking entries trigger API-23 v1 verification. Missing, unsigned,
v2-only, malformed or otherwise unverifiable v1 metadata fails closed; it never
permits guessed exclusions. CLI errors return nonzero. Keep JSON outputs at a
separate runner-temp path: the CLI does not reject output paths that alias its
APK inputs.

Python's workflow copies the candidate APK to runner staging and calls
`toolchain_package.py inspect`. Public source transport is now approved at the
immutable receipt below. The CLI alone still cannot generate canonical contract
records. First use the separately reviewed
adapter to validate actual-ZIP safety, member type, regular-file membership and
canonical name-to-path mapping. Then connect the accepted CLI classification to
that adapter and inspect the same staged APK; do not reinterpret raw CLI JSON or
its digest as `apk-entry-inventory/1`.
`tool/ci/toolchain_package.py:702–795` is the inspector; it currently accepts
all `META-INF/` entries at `:776–777`. Replace that blanket allowance only when
the approved adapter can validate classifier-backed canonical records against
the same APK, preserving every unexcluded regular payload member. The current
workflow has no signing/repacking transform, so it has no `compare-inventory`
callsite today. If a future flow transforms the APK, run `compare-inventory`
against the exact before/after files; separately validate its result through the
adapter. Do not set internal `--aligned-intermediate` from the app workflow.
Do not add broader metadata exclusions.

The private release repository is ID `1479726844`. Its earlier transport gap
is superseded by the approved public two-file source pin below; no private
repository credential is required. APK canonical inventory integration remains
blocked on the ZIP safety/type and regular-member adapter and canonical
name-to-path mapping acceptance. Classifier transport does not supply Core/Next
implementation pins or amend the protocol. The current contract is amendment 5
at `67b384e0be946af43796852ceb920f15ee0b5c42`. Those integration gates remain open.

## Adapter review and approved transport — 2026-12-04

Release review commit `ddc8f3941921f8f45d4c0d84f5d2c987a551ca3c`, path
`.trellis/tasks/12-02-toolchain-signing/research/classifier-canonical-adapter-proposal.md`,
reviews Next draft `610bb3a282fc2e1d5c23238952e9a16a490eca62` without a
source-level join blocker. Canonical adaptation is not adopted. The independent
actual-ZIP safety/type scan, exact same-APK join with fresh classifier output,
synthetic negatives and real AGP/zipalign/apksigner compatibility remain required.
Explicit structural directories can be removed only after that independent
validation; zero-byte regular members remain payload. Preserve distinct case and
Unicode spellings. This proposal does not authorize filtering raw CLI records.

The approved public transport is recorded at release receipt
`e0c0a6df8ae179d497943aab9cf7881677101232`, with public source repository
`azurekiln2333/qflistudio-signing-tools` and immutable main
`a41ff44c81426da2fd8f0ace5d152984e6bbad8c`. It permits only the two pinned
execution files. Python fetches the public Contents API pair on a trusted
`refs/heads/main` push, then verifies repository/owner IDs, commit SHA, Git blob
SHA-1, byte size and SHA-256 before writing mode0600 files under runner temp.
It writes transport metadata to the existing evidence directory and never
uploads the source files. The classifier remains a CLI dependency only. The
canonical adapter, signed compatibility and release gates remain separate.
The two accepted files retain the release implementation bytes:

| Public path | Bytes | SHA-256 |
| --- | ---: | --- |
| `scripts/android_signing.py` | 32241 | `0676d17520a6b9bb292baaf865cc42d60fea7dacdf5f37dd46ff6903d88de595` |
| `scripts/VerifiedJarMetadata.java` | 7273 | `dfcac1891adde25a6fadcbe26e27863fa3f9429cba325132d7aaf790336ec037` |

The public repository ID is `1482418527`, with owner ID `43383580`. The durable
transport receipt is `.trellis/tasks/12-02-toolchain-signing/research/public-classifier-transport-receipt.md`
at the release commit above. Documentation main
`faa8f501992469467b38a23f7a8d6203f7db71a2` passed run `47213773775`, attempt 1,
all three jobs, 186 tests and real signer fixtures against fetched public bytes.
These are release-owned transport results. Python's mocked transport tests and
actual main-push acquisition require their own exact-source hosted results.
The workflow currently acquires source only; it does not invoke the classifier.

Python now adds a bounded diagnostic profile of the real unsigned AGP toolchain
APK, after existing package inspection in the same job. It records raw ZIP
central/local metadata and retains every entry by ordinal, bound to an unchanged
full-APK SHA256. The JSON goes into the existing `app-android-evidence` upload;
the APK stays in runner-temporary diagnostic staging. Synthetic helper tests and
the actual hosted profile are separate evidence. The profile does not classify
signature members, decompress payloads or produce `apk-entry-inventory/1`.
Signed compatibility, canonical-adapter acceptance and publication remain open.

## Historical pre-acceptance source mapping

The following initial mapping records the state before the accepted delivery
above. Its classifier-unresolved statements are historical and superseded by
the dated acceptance section.

Read-only source mapping at Python `e870a71265b90bb1b01679c3f681bbf4e40cb5e9`, against Next contract amendment `a22773e89f6a04bfcb3006342c10da84fd1217cb` (`.trellis/tasks/12-02-cross-app-toolchains/release-gate/next-gate-contract-draft.md` and `next-gate-records.schema.json`). This records available component data and unmet release prerequisites; it does not create release records or change the frozen schema.

## Historical payload-classifier prerequisite

The contract draft §4, lines 284–293, defines `apk-entry-inventory/1` as sorted canonical `{path,size,sha256}` entries for every non-signature regular APK member. It explicitly requires an exact, `apksigner`-verified signature-member classifier and negative vectors to be frozen before inventory implementation. Its rules exclude only verified JAR-signature members at exact signature paths and the APK signing block; they do not exclude all `META-INF` entries.

The frozen release-gate directory at the cited Next SHA contains the draft, JSON Schema, and synthetic provenance/receipt/promotion examples. The draft and schema specify the inventory name and payload fields, but provide no exact signature-member classifier or negative vectors. **Historical status at that mapping:** the exact classifier and negative vectors were then unavailable. This blocker is superseded by the accepted classifier delivery recorded above. Do not infer signature paths or exclusions from APK samples.

## Python-owned inputs already staged

- `tool/ci/toolchain_package.py:315–341` extracts the two runtime members from the same-run app APK and records their sizes and hashes in staging metadata. `:404–424` creates the final six-member native inventory. `:698–762` checks packaged member bytes, runtime equality, approved assets, and unexpected members. This is component inventory, not the required whole-APK payload inventory.
- `:450–458` records the prepared manifest digest, capability digest, and native inventory. These correspond to schema provenance fields `manifestSha256` and `capabilitiesSha256` and support part of gate `payloadInvariant` (`next-gate-records.schema.json:360–387, 314–325`). The future `payloadSha256`, candidate/test payload inventories, source/runtime records, signing record, and pins are not currently emitted.
- `.github/workflows/app-android.yml:220–312` builds and inspects an APK in runner temporary diagnostic staging. `tool/ci/toolchain_package.py:783–825` emits only an explicitly blocked diagnostic report and diagnostic checksum file. The workflow uploads the ordinary app artifact, not a toolchain candidate (`app-android.yml:335–343`).
- `.github/release-artifacts.json:10–14` already declares the frozen four-field `androidToolchain` selector. Keep that entry shape unchanged.

## Producer and external-owner gates

- The Next schema requires `branch: main` and exact source, workflow, repository, run, attempt, and numeric identity fields (`next-gate-records.schema.json:60–83, 360–387`). Current reviewed source SHA `e870a71265b90bb1b01679c3f681bbf4e40cb5e9` is on `feat/cross-app-toolchains-20261202`; it is not eligible main-branch producer provenance. Generate any candidate only from a fresh qualifying hosted main run after merge and hosted validation.
- Core S3 implementation/API and green immutable revision remain pending by owner status; see `.trellis/tasks/12-02-cross-app-toolchains/research/hosted-progress.md:106–109`.
- Next still must supply reviewed immutable reusable-gate, test-generator/catalog, upload-wrapper, and verifier implementations, plus approved `coreSha`, `nextSha`, and the frozen contract pin. The contract defines candidate/gate/promotion output bindings and exact-attempt artifact evidence in draft §§2–4 and schema `:202–234, 391–478`. Do not fabricate identities or substitute the synthetic examples for receipts.
- After those inputs exist, Python-owned work can map the approved source/runtime descriptors into provenance and checksums, implement the separately reviewed ZIP safety/type and canonical mapping adapter, and wire candidate upload to the reviewed direct-output wrapper. The accepted release classifier is a CLI dependency only after owner-approved source transport. Next owns package checks, test-plan generation, API 29 and actual x86_64 16 KiB Next-UID probes, and gate evidence. Promotion must preserve the three original candidate members unchanged.

Current status at the time of that source mapping was diagnostic component only; the classifier blocker recorded there is superseded by the accepted delivery above. Core/Next implementation and pins, and release producer gates, remain separate pending requirements.
