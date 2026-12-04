# Hosted unsigned AGP ZIP diagnostic receipt

The diagnostic implementation is committed at
`b60212a440efc034de3c21a1cb79f5b92e715f25` in
`azurekiln2333/qflistudio-python`. This is component PR evidence, not main-only
producer provenance, canonical inventory acceptance or release eligibility.

| Source | Git blob |
| --- | --- |
| `tool/ci/apk_zip_profile.py` | `48c3894f6e7eb8668cca377180df39599c8fe140` |
| `tool/ci/apk_zip_profile_test.py` | `ce68ebff625b88f470451f8567ef20731fc584e7` |

The workflow `.github/workflows/app-android.yml` profiles the same unsigned
toolchain APK immediately after package inspection. App Android package run
`47231307539`, attempt 1, event `pull_request`, used the exact source above.
Job `144698816468`, `Android release APK`, succeeded. Step 9, `Build and inspect
diagnostic-only Python toolchain APK`, succeeded at `2026-12-04T00:01:04Z`.

The hosted log reports 27 entries, 814376 APK bytes and SHA-256
`8e970ef14afc5a80d783e90b13237f42350291a2f69412bda5854a90b3b92772`.
The helper hashes the same open APK before and after reading metadata and fails
if size, hash, file identity or timestamps differ. Its JSON stores both hashes.
Successful completion establishes equality for this runner-produced APK.

The output is `build/reports/app-android/toolchain-apk-zip-profile.json`, uploaded
as `toolchain-apk-zip-profile.json` in `app-android-evidence`, artifact ID
`15786398614`. The artifact archive is 15529 bytes with digest
`sha256:0fd93146610865f32b4567b26a4df3c88db797567dfe171768e9ab361a211b84`.
Retention is 14 days. The evidence archive also contains the job's existing
inspection records; its digest is distinct from the APK hash above.

The report preserves all central entries by ordinal, including duplicate names,
directory records and META-INF observations. It records central/local raw name
and extra bytes, parsed central names, creator and external attributes, flags,
compression fields, offsets, alignment and field differences. It does not
decompress payloads, classify signatures or emit `apk-entry-inventory/1`.
The actual APK remains runner-temporary diagnostic staging. No APK download,
repack or rerun was used to produce this receipt.

Hosted helper tests at the same source passed App hosted checks run
`47231307418` on Linux and Windows. Synthetic tests and this real AGP observation
are separate evidence. The public classifier fetch is main-push-only and was
not executed by this PR job. Canonical adapter adoption, signed compatibility,
Core S3 and Next UID/uploader/verifier green pins remain separate open gates.
