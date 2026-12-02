# Merged release package acceptance

Source revision `adf0132149c02a10cdc03e07fc2cf68b17319673` (`main`). Both GitHub Actions runs completed successfully. The first table gives SHA-256 for each package file. The second gives SHA-256 for each uploaded archive.

| Platform | Run | Result | Package file | Package ID / bundle ID | Size (bytes) | File SHA-256 | Signing |
|---|---:|---|---|---|---:|---|---|
| Android | [46811830602](https://github.com/azurekiln2333/qflistudio-python/actions/runs/46811830602) | success | `QFLIPyFlow-1.0.0-android.apk` | `com.azurekiln.qfli.pyflow` | 91,065,046 | `bc43bbeee8824a7e26f271b7195ca1b9fb4583cc3d0942ee0cb660df620599a1` | Debug key, certificate DN `C=US, O=Android, CN=Android Debug` |
| OHOS | [46811830575](https://github.com/azurekiln2333/qflistudio-python/actions/runs/46811830575) | success | `QFLIPyFlow-1.0.0-ohos-arm64-unsigned.hap` | `com.azurekiln.qfli.pyflow` | 45,861,668 | `d4afad901adac2835d25d1103604314265203771981217ef50ea8f5a8b44e1f2` | Unsigned |
| OHOS | [46811830575](https://github.com/azurekiln2333/qflistudio-python/actions/runs/46811830575) | success | `QFLIPyFlow-1.0.0-ohos-arm64-unsigned.app` | `com.azurekiln.qfli.pyflow` | 19,079,353 | `16b46f2e80acf016167eb6b9c371c7be8a0258b1c2a8883106d016a6c2dcd569` | Unsigned |

## Uploaded artifact archives

| Run | Artifact | Artifact ID | Archive size (bytes) | Archive SHA-256 digest |
|---|---|---:|---:|---|
| 46811830602 | `app-android` | 15572831227 | 41,460,355 | `sha256:f6832fe48a2b7dfe8254beef840f7e88e419d8a0438e26ffad20acddbd06f09c` |
| 46811830575 | `app-ohos` | 15572806459 | 37,311,717 | `sha256:253e6277f6d7a5cfe2a414d0f9e906245524af6c5efbe141845767a1490cad5f` |

Android inspection reported APK v2 signature verification and package-ID checks passing. OHOS inspection reported HAP bundle/ABI/library checks, APP bundle/version checks, and embedded-HAP identity checks passing. The OHOS package archive contains both listed package files plus build information, checksums, licenses, source handoff, and native build evidence.
