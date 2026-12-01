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
