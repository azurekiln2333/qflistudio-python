# Design

The behavior gap is in delivery: OHOS currently publishes HAP only, and central
signing has no stable manifest. Add APP assembly to the existing same-run native
handoff pipeline. Inspect APP membership/bundle identity and stage both outputs
through the existing checksum helper. Keep all current HAP/native checks.

The release manifest maps Android app-android.yml/app-android/*.apk and OHOS
app-ohos.yml/app-ohos/*.hap plus *.app. Verify applicationId and bundleName from
source. No store keys enter this repository. No runtime API changes are planned.

Expected changes: AGENTS.md for policy; reviewed Trellis version/ignore/spec
metadata for portability; app-ohos.yml and bounded CI helper/hosted tests for APP
assembly/inspection; release-artifacts.json for the signing consumer. Other
workflow files change only for missing PR coverage or acceptance-trigger gaps.
UI edits require a concrete defensive-string finding before implementation.

Workers share the checkout with disjoint allowlists. Coordinator serializes Git.
Documentation can land directly on main. Product/workflow edits use a temporary
branch, green PR CI and a normal merge. Rollback is a reviewed revert PR; preserve
existing stashes. No broad refactor, SDK upgrade or core bump is included.

Local verification is source review and small static text checks only. Hosted
validation owns syntax lint, app/native tests and six-platform packages. Final
acceptance binds all workflow results to the final main revision.
