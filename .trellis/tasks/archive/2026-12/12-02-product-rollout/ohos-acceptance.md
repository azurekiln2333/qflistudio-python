# OHOS HAP and APP acceptance

## Result

OHOS HAP and APP acceptance passed on both hosted runs for source tree `830ff29cfef875a821206a40f97136d9e6d99b52`. Both runs built an unsigned release HAP and APP, passed package identity inspections, verified staged `SHA256SUMS`, and uploaded package and evidence artifacts. No source repair is indicated.

## Source provenance and hosted runs

| Event | Run | API head SHA | Actual app checkout SHA | App tree SHA | Native job | Package job | Result |
| --- | ---: | --- | --- | --- | ---: | ---: | --- |
| Push | [46787615625](https://github.com/azurekiln2333/qflistudio-python/actions/runs/46787615625) | `d31ec79ebdcd409f49eb9015cfab9ddf52b50248` | `d31ec79ebdcd409f49eb9015cfab9ddf52b50248` | `830ff29cfef875a821206a40f97136d9e6d99b52` | `143141563272` | `143156301786` | Success |
| Pull request | [46787622729](https://github.com/azurekiln2333/qflistudio-python/actions/runs/46787622729) | `d31ec79ebdcd409f49eb9015cfab9ddf52b50248` | `a9769379fefa556a7ce352537f959d403fe8c729` | `830ff29cfef875a821206a40f97136d9e6d99b52` | `143141587342` | `143150548601` | Success |

The PR run's API head identifies the candidate commit, but its actual checkout SHA is `a9769379fefa556a7ce352537f959d403fe8c729`. That checkout has the same tree as the push checkout. The push run checked out `d31ec79ebdcd409f49eb9015cfab9ddf52b50248`.

## Hosted build and inspection evidence

Both package jobs used project-mode release assembly with `TARGET_PLATFORM=ohos-arm64` and explicit Flutter parameters. Hvigor reported `BUILD SUCCESSFUL`. The HAP and APP inspection steps passed.

- HAP bundle: `com.azurekiln.qfli.pyflow`
- HAP ABI set: `arm64-v8a` only
- HAP entries: 60
- HAP inspection found non-empty `module.json`, `libs/arm64-v8a/libqfli_py.so`, `libs/arm64-v8a/libflutter.so`, and `libs/arm64-v8a/libapp.so`.
- Packaged `libqfli_py.so` loadable ELF segments matched the same-run verified native artifact. The packaged library's full-file SHA differs from the staged library because packaging strips non-loadable ELF data.
- APP bundle: `com.azurekiln.qfli.pyflow`; version code: `1`; version name: `1.0.0`.
- APP inspection confirmed that the embedded HAP payload matches the inspected standalone HAP, except for validated `pack.info` metadata.
- Stage logs report `checksum_verification: passed` for both packages.

## Package file SHA-256

These are the full SHA-256 values printed for package members in each run's hosted `Stage OHOS artifacts` log and verified against that package's `SHA256SUMS`.

| Run | Package filename | Bytes | SHA-256 |
| ---: | --- | ---: | --- |
| 46787615625 | `QFLIPyFlow-1.0.0-ohos-arm64-unsigned.app` | 19,079,377 | `4f07e9a3b89ea73ae5b69421a516921c7a6ec0761da892c1bc40020f27d6f98a` |
| 46787615625 | `QFLIPyFlow-1.0.0-ohos-arm64-unsigned.hap` | 45,861,668 | `3fd0e98a08747ac6c63ecb35a9afd99e01f81a20bd7e2dd3f400174d8e343331` |
| 46787622729 | `QFLIPyFlow-1.0.0-ohos-arm64-unsigned.app` | 19,079,375 | `8cb25e146da0160ff759b3d119df5ff6c2791d4b9e24e1ec645f4fc29da938af` |
| 46787622729 | `QFLIPyFlow-1.0.0-ohos-arm64-unsigned.hap` | 45,861,668 | `555c96929838d5bd1e61394a8ab8ec769146674b27403026cc4c8faf87a26bb7` |

## Uploaded artifact metadata

Artifact digests below are the full GitHub-uploaded artifact archive digests from the Actions API. They are not the SHA-256 values of the `.app` or `.hap` members above. `app-ohos-evidence` is the separate inspection and handoff evidence artifact, not the installable package artifact.

| Run | Artifact name | Artifact ID | Size | Full uploaded archive digest |
| ---: | --- | ---: | ---: | --- |
| 46787615625 | `app-ohos` | `15562966360` | 37,311,976 bytes | `sha256:8543207ef40f446bedee80a46e742861be6c46b1d8f4821cff7b78eca56e3d44` |
| 46787615625 | `app-ohos-evidence` | `15563790324` | 393,581 bytes | `sha256:13020a9914ca58692d2da6b4f0c71281e61a87078a30738943a0c9ef470b266e` |
| 46787622729 | `app-ohos` | `15562402666` | 37,312,276 bytes | `sha256:b7bfa09ecc90c84fb70566f6e5b53711d9e2309ff6bdffa99f1c518c2c4ca858` |
| 46787622729 | `app-ohos-evidence` | `15563225484` | 393,597 bytes | `sha256:7446606573780cccb756152fd75f64e4f6356a8d494e21d3470f73aa4c7cc48e` |

The `app-ohos` package contains the `.app` and `.hap` files, `BUILD_INFO.txt`, `SHA256SUMS`, licenses, `SOURCE_HANDOFF.json`, and native build evidence. Both package artifacts had 14-day retention. The evidence artifact was uploaded separately with 14-day retention.

## Signing and validation limits

Both packages are unsigned. Hvigor reported no signing configuration for the default product, as expected for this CI output. A HarmonyOS certificate and profile are required before installation. CI did not sign or install either package, and device runtime acceptance remains pending.

At report time, current `main` is `d485789c0cd1cc9a0e9fcea5d4aa3ffbbfdc2963`. The coordinator reports all nine workflows queued for that revision; final integrated validation remains pending and is not established by the two candidate runs above.
