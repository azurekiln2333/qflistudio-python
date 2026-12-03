# Release integration boundary

Read-only source mapping at Python `e870a71265b90bb1b01679c3f681bbf4e40cb5e9`, against Next contract amendment `a22773e89f6a04bfcb3006342c10da84fd1217cb` (`.trellis/tasks/12-02-cross-app-toolchains/release-gate/next-gate-contract-draft.md` and `next-gate-records.schema.json`). This records available component data and unmet release prerequisites; it does not create release records or change the frozen schema.

## Required prerequisite: APK payload classifier

The contract draft §4, lines 284–293, defines `apk-entry-inventory/1` as sorted canonical `{path,size,sha256}` entries for every non-signature regular APK member. It explicitly requires an exact, `apksigner`-verified signature-member classifier and negative vectors to be frozen before inventory implementation. Its rules exclude only verified JAR-signature members at exact signature paths and the APK signing block; they do not exclude all `META-INF` entries.

The frozen release-gate directory at the cited Next SHA contains the draft, JSON Schema, and synthetic provenance/receipt/promotion examples. The draft and schema specify the inventory name and payload fields, but provide no exact signature-member classifier or negative vectors. **This is unresolved. Do not begin Python payload-inventory generation until the contract owners freeze and provide that classifier and vectors.** Do not infer signature paths or exclusions from existing APKs.

## Python-owned inputs already staged

- `tool/ci/toolchain_package.py:315–341` extracts the two runtime members from the same-run app APK and records their sizes and hashes in staging metadata. `:404–424` creates the final six-member native inventory. `:698–762` checks packaged member bytes, runtime equality, approved assets, and unexpected members. This is component inventory, not the required whole-APK payload inventory.
- `:450–458` records the prepared manifest digest, capability digest, and native inventory. These correspond to schema provenance fields `manifestSha256` and `capabilitiesSha256` and support part of gate `payloadInvariant` (`next-gate-records.schema.json:360–387, 314–325`). The future `payloadSha256`, candidate/test payload inventories, source/runtime records, signing record, and pins are not currently emitted.
- `.github/workflows/app-android.yml:220–312` builds and inspects an APK in runner temporary diagnostic staging. `tool/ci/toolchain_package.py:783–825` emits only an explicitly blocked diagnostic report and diagnostic checksum file. The workflow uploads the ordinary app artifact, not a toolchain candidate (`app-android.yml:335–343`).
- `.github/release-artifacts.json:10–14` already declares the frozen four-field `androidToolchain` selector. Keep that entry shape unchanged.

## Producer and external-owner gates

- The schema requires `branch: main` and exact source, workflow, repository, run, attempt, and numeric identity fields (`next-gate-records.schema.json:60–83, 360–387`). Current reviewed source SHA `e870a71265b90bb1b01679c3f681bbf4e40cb5e9` is on `feat/cross-app-toolchains-20261202`; it is not eligible main-branch producer provenance. Generate any candidate only from a fresh qualifying hosted main run after merge and hosted validation.
- Core S3 implementation/API and green immutable revision remain pending by owner status; see `.trellis/tasks/12-02-cross-app-toolchains/research/hosted-progress.md:106–109`.
- Next still must supply reviewed immutable reusable-gate, test-generator/catalog, upload-wrapper, and verifier implementations, plus approved `coreSha`, `nextSha`, and the frozen contract pin. The contract defines candidate/gate/promotion output bindings and exact-attempt artifact evidence in draft §§2–4 and schema `:202–234, 391–478`. Do not fabricate identities or substitute the synthetic examples for receipts.
- After those inputs exist, Python-owned work can map the approved source/runtime descriptors into provenance, add the frozen payload classifier/inventory and checksum generation, and wire candidate upload to the reviewed direct-output wrapper. Next owns package checks, test-plan generation, API 29 and actual x86_64 16 KiB Next-UID probes, and gate evidence. Promotion must preserve the three original candidate members unchanged.

Current status: diagnostic component only; release candidate generation is blocked by both the unfrozen payload classifier and the pending Core/Next owner implementations and pins.
