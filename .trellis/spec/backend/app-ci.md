# Hosted app delivery contract

## 1. Scope / Trigger

Apply to app workflows, composite setup actions, package helpers, dependency
pins and native handoff. All execution and package inspection use GitHub-hosted
runners. Local review is restricted by AGENTS.md.

## 2. Signatures

```text
app-setup: core-ref=<empty|40 lowercase hexadecimal SHA>, cache-scope=<platform>
bash tool/ci/run_logged.sh <label> <command> [arguments...]
bash tool/ci/stage_artifact.sh <platform> <package> [packages...]
bash tool/ci/package_conclusion.sh <platform> <job.status>
native-ohos workflow_call output: arm64-artifact-id
python3 -B tool/ci/inspect_ohos_app.py <APP> <HAP> <bundleName> --report <path>
```

Six package targets use five workflows: android, apple (independent ios/macos
matrix jobs), linux, ohos and windows. app-check owns workflow/Bash lint and
Linux/Windows analyzer, Flutter, Python and fresh-native regression checks.

## 3. Contracts

- Empty core-ref selects the committed pin. Nonempty input must be a full
  lowercase immutable SHA; verify checked-out HEAD equals it. Canonical adjacent
  directory is qflistudio-core; Dart package/import remains qfli_studio_core.
- Flutter setup pins tag 3.41.10-ohos-1.0.1 to immutable SDK commit
  adaf911c35c9136a7d18fc424d714c9ec7724e60. Cache identity and exported version
  must agree with that pin. A locally patched SDK cache is not clean-runner
  evidence. Record the actual hosted Dart version independently of pin metadata.
- App overrides for re_editor and xterm resolve to tracked core vendor paths.
  CI checkout aliases and patch callers must agree with the app path dependency.
- Retain resolved-pubspec.lock and pubspec-lock.diff after restore, including
  failures. Setup warns on drift; app-check must fail an independent
  `git diff --exit-code -- pubspec.lock` gate after successful restore. Resolve
  and review lock changes on hosted runners, then validate the committed graph.
- Hash-verified `assets/python_stdlib/**/*.py` files require `text eol=lf` in
  `.gitattributes`. Preserve their published bytes and manifest hashes; do not
  normalize bytes in verification or change hashes to conceal checkout drift.
  All app workflow push and pull_request filters must include `.gitattributes`.
- Imported Core receiver files under `interop/shared/core/ohos/receiver/v1`
  retain their exact accepted bytes with `-text`. App-check filters include
  `interop/**` and run `tool/ci/verify_core_receiver.py` on Linux and Windows.
  Verify the independently pinned manifest digest, its LF-terminated digest
  file, exact regular-file inventory, and every source length/hash. Do not
  regenerate metadata to hide source drift. This source-only check does not
  adopt the app dependency pin or enable the OHOS receiver.
- Shared app setup verifies bundled Python asset bytes on the hosted runner
  before Flutter SDK setup and package restore. Missing, modified, linked or
  unlisted Python assets fail setup. Retain bounded diagnostics with each
  declared path, expected/actual SHA256, byte count and line-ending counts;
  unavailable file data stays explicit rather than implying verification.
- Every native real-VM consumer receives the newly compiled job-local library
  through QFLI_PY_CONTENT_TEST_LIBRARY, QFLI_PYTHON_TEST_LIBRARY and
  QFLI_PY_DEBUG_TEST_LIBRARY. Initialize the pinned MicroPython submodule for
  debug-overlay checks. Tests must not fall back to an old library.
- app-check push and pull_request filters include all six platform source roots.
  Check/test steps preserve individual failures while collecting later evidence.
- Linux secure storage requires libsecret-1-dev to build and libsecret-1-0 at
  runtime. Declare the latter in Debian Depends. A tar archive does not install
  operating-system dependencies.
- OHOS consumes needs.native.outputs.arm64-artifact-id, verifies same run,
  attempt, repository, commit/tree, gitlink and ABI, then copies the library.
  Preserve handoff and provenance metadata. See native-ci.md for producer rules.
- Each platform uploads app-<platform> and app-<platform>-evidence separately.
  Successful staging records complete-member SHA256SUMS, BUILD_INFO.txt and
  checksums.json. Failed jobs may supply partial evidence only.
- `.github/release-artifacts.json` is the schema-1 contract for the central
  signing repository. Its workflow basenames, artifact names, application IDs
  and package globs must match the actual uploaded outputs. Manifest changes
  trigger both Android and OHOS package workflows on pushes and pull requests.
- OHOS stages one unsigned HAP and one unsigned APP in `app-ohos`. Assemble the
  APP with project-mode Hvigor after Flutter builds the HAP, preserving the
  generated project inputs. Keep signingConfigs empty. Inspect APP bundle and
  version metadata and compare every embedded HAP payload member against the
  separately inspected HAP. APP packing may replace pack.info; validate its
  identity and equality with APP metadata instead of ignoring that file.
  Direct Hvigor calls must repeat the HAP invocation's `TARGET_PLATFORM`,
  `FLUTTER_TARGET`, `TREE_SHAKE_ICONS`, `TRACK_WIDGET_CREATION` and obfuscation
  settings. These are invocation parameters; keeping generated files alone
  does not preserve them.
- Keep default PR checkout semantics for native producers and consumers.
  `GITHUB_SHA` and checkout HEAD identify the PR merge revision together.
  Preserve the same-run/attempt handoff; do not substitute a PR head checkout.
  Dispatch omitted standalone native workflows for complete candidate coverage.
- Keep command log tails bounded to 2000 lines. job-status.txt records platform,
  run/attempt, app/core revisions and package_steps_conclusion before evidence
  upload. Final GitHub job conclusions remain authoritative.
- Keep packages/intermediates on GitHub. Read metadata and bounded logs locally;
  do not download packages, caches or SDKs. Artifact retention is 14 days.
- Android uses debug signing; iOS/OHOS are unsigned; macOS is ad-hoc signed and
  not notarized; Windows/Linux are unsigned. Package inspection is not device,
  GUI, keyring, store or distribution-signing acceptance.

## 4. Validation & Error Matrix

| Input or condition | Required behavior |
| --- | --- |
| Branch, tag, short or uppercase core ref | Reject before restore |
| Checked-out core differs from requested SHA | Fail setup |
| Lock drift | Retain resolved lock/diff; independent app-check gate fails |
| Bundled Python asset identity fails | Fail before Flutter setup/restore; retain raw-byte diagnostics |
| Native handoff from another run/attempt/commit | Fail before copy |
| Missing/unlisted artifact member or digest mismatch | Fail staging/verification |
| APP has different HAP payload, bundle/version or replacement metadata | Fail APP inspection before staging |
| Build/test/inspection failure | Preserve failed result and bounded diagnostics |
| Evidence upload or later step fails | Final job fails regardless of status snapshot |
| Cancelled job or absent evidence | Coverage remains incomplete |

## 5. Good / Base / Bad Cases

Good: bind all six platform results to the published app SHA and immutable core
SHA; inspect package checksums and final job outcomes.
Base: failed restore still exposes its resolved lock and diff for review.
Bad: mark a platform complete from a workflow definition, old run, or a
pre-upload status file while its final job failed.

## 6. Tests Required

APP inspection regressions run through the existing `tool/ci/*_test.py`
discovery on both check hosts. Accept identical payloads with different ZIP
encoding and validated pack.info replacement. Reject changed/missing/extra
payloads, invalid bundle/version, mismatched embedded metadata, missing/multiple
HAPs, HSPs, invalid ZIP/JSON, duplicate/unsafe entries and CRC corruption.

On both app-check hosts, set up pinned Python and run the CI negative-test
discovery once before shared app setup. Include the asset verifier regressions
so a failing asset preflight cannot suppress their execution. Cover valid LF,
CRLF conversion, modified/missing/unlisted assets, unsafe or linked paths,
continued diagnostics and CLI failure status. Keep shared setup's Python step
for package callers. Static review is not hosted regression acceptance.

On Windows hosted runners, enable `git config --global core.longpaths true`
before shared checkout and package restoration. Pinned Git dependencies may
contain long preserved source paths. A `Filename too long` checkout failure
requires runner configuration; never delete dependency preservation files.

Real compiler tests must honor non-empty `QFLI_PYTHON_TEST_LIBRARY` before
the historical Windows DLL fallback, matching the library freshly compiled
by the current host job. Keep real compiler/no-execution and rollback assertions.
An absent fallback remains an explicit skipped gate, not VM acceptance.

Restore must preserve the committed dependency graph, including dependency
classification. Review the retained runner lock diff before updating metadata;
do not weaken the unchanged-lock gate or run a local solver. A dev dependency
with an override can resolve as `direct dev` while retaining its vendor path.

Widget tests that require the phone Home/Editor routes must pass
`formFactor: AppFormFactor.phone` to `QfliApp`. Core layout resolution uses the
host operating system; `TargetPlatformVariant` and viewport size alone do not
select the phone route. Keep existing route and state assertions intact.

Content integration tests must retain real asset/import/runtime assertions.
If an expectation does not match published core data, verify its authored
history with the core owner. Test the real shipped contract and preserve
package import/runtime coverage in a separately named test-owned fixture.
Never present fixture data as shipped assets, skip the integration case, or
send CPython-only examples to the embedded runtime.

Hosted workflow lint uses checksum-pinned actionlint 1.7.12 and Bash syntax
checks. Run all app-check jobs, native handoff/provenance negative tests, native
target workflows and all six package targets at the exact candidate SHA.
Assert package membership, architecture, native exports, dependency resolution,
checksums and declared signing state. Android inspects ELF and ZIP 16 KiB
alignment; Linux inspects ELF and Debian installation; Windows packages retain
both licenses. Require current artifact IDs and final job conclusions.

## 7. Wrong vs Correct

Wrong: rerun only an OHOS consumer against a previous-attempt native artifact.
Correct: rebuild producer and consumer together with matching run attempt.

Wrong: let project-mode APP assembly select default ABIs or different icon
subsetting and waive the resulting HAP mismatch.
Correct: repeat the release HAP parameters and require full payload identity.

Wrong: execute Flutter restore or native smoke tests in a migrated checkout.
Correct: edit source locally, publish through the approved gate and validate
on hosted runners while retaining portable progress and small cloud evidence.

## 8. Android Python toolchain staging

### Scope / Trigger

Apply to `app-android.yml`, `tool/ci/toolchain_package.py` and
`android/toolchain/build.gradle.kts`. The current path produces runner-local
diagnostic staging. It does not implement candidate, gate or promotion receipts.

### Signatures

Hosted helper commands use these inputs:

```text
toolchain_package.py stage --app-apk APK --stdlib DIR --capabilities JSON --stage DIR --version VERSION --version-code CODE
toolchain_package.py prepare --stage DIR --capabilities JSON --driver-root DIR
toolchain_package.py inspect --stage DIR --apk APK --app-apk SOURCE_APK --capabilities JSON --readelf TOOL --aapt2 TOOL --zipalign TOOL
toolchain_package.py diagnostics --stage DIR --diagnostic-root DIR
apk_zip_profile.py --apk APK --output JSON
fetch_public_classifier.py --output-dir DIR --metadata JSON
```

Run with `python3 -B` on the hosted runner. Gradle `:toolchain:assembleRelease`
requires `qfliToolchainStage` as an absolute existing module directory plus
`qfliToolchainVersion`, `qfliToolchainVersionCode` and `qfliToolchainCompileSdk`.

### Contracts

- Install and select Android build-tools 35.0.0 explicitly for ordinary-app and
  extension inspection. Use its apksigner, aapt2, zipalign and apksigner.jar with
  JDK 17; selecting the latest installed directory is not an immutable tool
  choice. ANDROID_HOME and ANDROID_SDK_ROOT must resolve to one SDK. This is
  the accepted release classifier's tool prerequisite, not classifier execution
  or a contract payload-inventory receipt.
- Build the ordinary app first. Extract `lib/<abi>/libqfli_py.so` from that
  same-run APK for `arm64-v8a` and `x86_64`. Import those bytes through
  `QFLI_PY_RUNTIME_LIBRARY`; never rebuild or strip the extracted runtime.
- Strip only `libqfli_toolchain.so` and `libqfli_python.so` before `prepare`
  computes inventories. Gradle keeps all staged `.so` bytes with
  `keepDebugSymbols` and legacy JNI packaging. The final universal APK must
  match all six native member sizes/hashes and each source-APK runtime byte.
- Canonical `toolchain/capabilities.json` supplies both profiles and Android
  metadata. The lease contains `capabilities.json` and `stdlib/`, with exactly
  ten hash-verified modules and five declared metadata/license files. Keep
  `assetsRoot/stdlib` and every `source.assetPath` aligned. Inventory final bytes.
- Canonical capability strings follow Next amendment 3 recursively: short JSON
  escapes for U+0008/0009/000A/000C/000D and lowercase unicode escapes for other
  permitted controls. Quote/backslash are escaped; slash, DEL, U+2028/U+2029 and
  supplementary scalars remain literal UTF-8. Reject NUL, invalid Unicode,
  decoded duplicate keys and fractional/exponent numbers. Sort keys by Unicode
  scalar value, retain array order, perform no Unicode normalization, and emit
  neither BOM nor final LF. Python nonquery descriptors forbid queryModes.
- The pure module ID is `com.azurekiln.qfli.pyflow.toolchain`, minimum API 29.
  Disable generated BuildConfig and resource values, and enable release R8
  shrinking to remove unused generated resource classes. Javac `NO-SOURCE`
  does not exclude AGP's generated R bytecode from the DEX inputs. Keep the
  final APK no-DEX assertion; never delete DEX entries after packaging.
  Require one direct application, boolean `hasCode=false` and
  `extractNativeLibs=true`, no application class, components or permissions.
  Parse aapt2 element ownership. Match each metadata name/value on one unique
  application child; substring matches across different nodes are invalid.
  Normalize only the exact Android namespace URI. Accept the `android:` alias
  only within an explicit binding to that URI, and reject duplicate attributes
  after normalization. AAPT2 prints attribute namespace URIs independently of
  declared prefix names; fixtures must cover that actual printer representation.
  Accept literal booleans or TYPE_INT_BOOLEAN `0x12`; integer/string zero is
  not false, and a conflicting Raw boolean is invalid.
  On manifest validation failure, retain the failed result and print at most
  200 lines / 32 KiB of the raw aapt2 dump, with an explicit truncation marker.
- Keep the output diagnostic-only until reviewed green Core, Next reusable
  gate, upload-wrapper and verifier revisions are pinned and same-run/attempt
  candidate, gate and unchanged-member promotion are wired. Diagnostics set
  `releaseEligible=false`, `publication=blocked` and write
  `DIAGNOSTIC-SHA256SUMS`; these are not contract provenance or a release gate.
- Observe the inspected toolchain APK's raw central-directory and local-header
  metadata with `apk_zip_profile.py`. Retain entry order, duplicates, explicit
  directories and all META-INF members. Bind the observations to unchanged
  full-APK bytes. This bounded classic-ZIP profile performs no decompression,
  signature classification or canonical payload-inventory acceptance.
  Write its JSON under `QFLI_CI_LOG_DIR`, outside the strict diagnostic staging
  root, for the existing `app-android-evidence` upload. Keep the APK itself in
  runner-temporary storage. A profile is format evidence only; adoption of the
  canonical adapter and real signed-APK compatibility require separate review.
- On a trusted main push, acquire the two public classifier files at
  `a41ff44c81426da2fd8f0ace5d152984e6bbad8c` from the public GitHub API.
  Verify repository/owner IDs, commit endpoint, path, blob SHA-1, byte size and
  SHA-256 before writing either source. Use exclusive creation, enforce mode0600
  on POSIX, keep sources under runner temp and put metadata in the evidence
  directory outside the source directory. No credentials or source upload.
  Source acquisition does not execute the CLI or adopt canonical inventory.

### Validation & Error Matrix

| Condition | Required result |
| --- | --- |
| Runtime differs from source APK, even with updated inventory | Reject |
| Missing/extra/changed native or lease member | Reject before publication |
| Wrong ELF machine, PIE/interpreter/dependency or 16 KiB alignment | Reject |
| Wrong boolean type, metadata node, component or permission | Reject |
| Missing green integration pins or promotion wiring | Retain diagnostic-only scope |
| Canonical string bytes or scalar key order differ from frozen vectors | Reject conformance |
| queryModes on run/analyze/compile | Reject the capability document |

### Good / Base / Bad Cases

Good: inspect final APK bytes against post-strip driver inventories and the
original app runtime. Base: stage one unsigned two-ABI APK for diagnostics.
Bad: relabel diagnostic checksums as an accepted toolchain release.

### Tests Required

Hosted `tool/ci/*_test.py` discovery runs `toolchain_package_test.py` once on
each check host. Cover raw runtime identity despite updated inventory, exact
lease layout, member tampering, ELF constraints, typed/literal booleans,
exact namespace identity and scoped aliases, normalized attribute duplicates,
node-local metadata, forbidden components, bounded manifest diagnostics and
diagnostic receipt separation.
Run `apk_zip_profile_test.py` through the same hosted discovery on both hosts.
Use independently constructed ZIP records to verify raw local/central fields,
padding, duplicate and directory preservation, truncation and resource bounds,
input immutability and output alias rejection. The actual AGP-produced APK
profile supplies observations that synthetic records cannot establish.
Run `fetch_public_classifier_test.py` through the same discovery on both hosts.
Mock the actual repository root, `/commits/<sha>` and Contents URLs. Include
the required commit `url`; its optional `repository` is absent in the real
response. Compute fixture Git blob hashes independently. Exercise wrong
identity, response bounds, source tampering, exclusive output and rollback.
Execute all four frozen primitive vectors from
`tool/ci/fixtures/capability-canonical-vectors.json`, comparing actual canonical
bytes, authored strings, length, hex and SHA-256. Exercise rejection through the
strict loader and canonicalizer, including invalid UTF-8, lone surrogates, NUL,
decoded duplicate keys and fraction/exponent tokens. The exact fixture source is
Next `2ceb001003b4185b01544242116bb7fb0d07e1e4`, path
`.trellis/tasks/12-02-cross-app-toolchains/research/capability-canonical-vectors.json`,
Git blob `e08296014837f5095f462db3e62af126d8a6bb85`. These primitive objects are
not capability documents. Test queryModes rejection on all three Python actions;
do not introduce a SQL query implementation for a shared descriptor constraint.
Real package inspection uses `llvm-readelf`, `aapt2` and `zipalign -c -P 16`.
It does not establish Next-UID execution, signer-set equality or device behavior.

### Wrong vs Correct

Wrong: strip every staged library, hash the result and call it the app runtime.
Correct: preserve extracted runtime bytes, finalize only the new PIE drivers,
then compare the final APK with both inventory and source APK.
