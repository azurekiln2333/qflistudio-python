# Merged-main native acceptance

**PASS: 3/3 workflows, 6/6 jobs successful; 7/7 archives verified.** Checked 2026-12-02 05:22 UTC.

Exact checkout for all six jobs: `adf0132149c02a10cdc03e07fc2cf68b17319673`. Checkout logs match run/job/artifact API head SHA. All runs target `main`, event `workflow_dispatch`, attempt 1.

PASS below means workflow/job success and uploaded archive ID, bytes and SHA-256 match the upload log and Actions API. Digests describe uploaded archives, not individual library files. All seven artifacts were unexpired.

| Run ID | Job ID | Artifact name | Artifact ID | Bytes | Archive SHA-256 | Check |
| --- | --- | --- | --- | ---: | --- | --- |
| 46812806236 | 143227002156 | native-android-arm64-v8a | 15573260891 | 987176 | `9a976cfb05b48b55e0869aec99081b9861dc7b2ca085a9d3d37d55be9dffaaf7` | PASS |
| 46812806236 | 143227002280 | native-android-armeabi-v7a | 15573441131 | 874085 | `91163e75d0bd775fb7703086d31e09883d8f9b6603b6f864fe3575df3a6262a2` | PASS |
| 46812806236 | 143227001867 | native-android-x86_64 | 15571954835 | 976066 | `2337dd9592d2a5d5201f05fb8ace5ca8862e088a1385b7e4caa080eabdf47bf5` | PASS |
| 46812828574 | 143227076004 | native-ios-xcframework | 15573222482 | 800197 | `c6ec59c02074471e0d06caef0b8d017bd0a715283258dd0257589f7086600400` | PASS |
| 46812828574 | 143227076528 | native-macos-universal | 15572093990 | 404218 | `221d95244147dd81723f18ee6abbb1954f5ef1daf163870e2645d9c25a503fe7` | PASS |
| 46812851892 | 143227153759 | native-ohos-arm64-v8a | 15572885665 | 1265671 | `994694ed5defedd4be9b839f70dcd7d115a210a9ac9cfbd9957cdae629939f2b` | PASS |
| 46812851892 | 143227153759 | native-ohos-x86_64 | 15572810843 | 1252158 | `cf5e372fbfe06b742d9b9563d3f8c3fb39b4f88c06448d803197a853176ca0ea` | PASS |

Hosted checks passed: Android ELF dependencies, 16 KiB alignment and complete checksums; Apple platform/architecture and complete checksums; OHOS build provenance and both ABI handoff verifications. No failed or pending jobs remain in these three runs. Device execution and distribution signing are outside this acceptance.

Evidence was read through GitHub API metadata and job logs in memory. No artifact downloads, Git changes, CI dispatch/rerun or local build/test/analyzer/install operations were performed.
