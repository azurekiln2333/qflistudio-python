# Core source delivery receipt — Python adoption pending

## Conclusion and immutable authority

Core S3's accepted source and exported receiver APIs are available. Python has not
adopted that implementation or integrated the receiver. The Python task remains
in progress; source delivery does not make OHOS available.

Authority: Core's [accepted merge receipt](../../../../../qflistudio-core/.trellis/tasks/12-03-cross-app-toolchains/research/accepted-merge-receipt.md)
at receipt commit `0fff0893c8faee2d2a6f72d5c703d5d9acdbe74a`, receipt Git blob
`2adbaa469ba2178c3a903ff133572d4a7ddf1ad5`. Use that immutable receipt, not
the sibling checkout's moving HEAD, for the delivery evidence below.

| Identity | Accepted value |
| --- | --- |
| Implementation merge | `97cad7ed134f6f9f3f1dae00a1a4a51586b4a524` |
| Core PR | 5, merged `2026-12-04T02:46:20Z` |
| PR head | `552f57d416fb63e03f598b2da5f467275d46752f` |
| Merge base | `81e0352b78feb4712e2bbef9d005fbdd0d9c8657` |

The hosted PR checkout was synthetic. The PR head, accepted merge and receipt
commit are distinct identities. Future Python adoption must name the accepted
implementation merge, not the documentation-only receipt commit.

## Delivered APIs and canonical bytes

Core delivers this canonical capability producer entry point. This is a
GitHub-hosted runner recipe; it was not executed locally:

```sh
dart run tool/interop/canonicalize_capabilities.dart --input "$CAPABILITIES_INPUT" --output "$CANONICAL_OUTPUT" --digest-output "$DIGEST_OUTPUT" [--check]
```

- The producer invokes production `ToolchainCapabilities.decode`, canonical
  UTF-8 and SHA-256. Canonical bytes have no terminal LF. The producer digest
  file contains exactly 64 lowercase hexadecimal ASCII bytes with no terminal LF.
- Dart barrel: `package:qfli_studio_core/interop/interop_toolchain.dart`.
- OHOS barrel: `interop/ohos/receiver/v1/index.ets`. It exports
  `createInteropReceiverHost(ports: ReceiverPorts)` and receiver ports, identity,
  codec, grant and lifecycle types.
- The receiver provenance file `CORE-SOURCE.sha256` is LF-terminated. Do not
  apply that newline rule to canonical capability bytes or the producer digest.

These are delivered Core interfaces, not APIs already wired into Python.

## Accepted hosted evidence

The pinned Core receipt records the following accepted runs. Read-only GitHub
job inventories also confirmed every listed job ID and success conclusion.
These are Core/component and consumer smoke results, not a Python integration
run or device acceptance.

Core run `47254204593`, attempt `1`: **9/9 jobs success**.

| Job | Job ID | Conclusion |
| --- | --- | --- |
| check | `144777262008` | success |
| interop-contract | `144777261819` | success |
| interop-arkts | `144777261962` | success |
| canonical | `144777261994` | success |
| legacy | `144777262076` | success |
| relocated | `144777261913` | success |
| missing-app | `144777262007` | success |
| invalid-java | `144777262019` | success |
| screenshots | `144777261598` | success |

The interop-contract job passed 28 generation/sync tests and 152 production
receiver tests. The accepted implementation is
`97cad7ed134f6f9f3f1dae00a1a4a51586b4a524`.

Consumer run `47254204633`, attempt `1`: **2/2 jobs success**.

| Job | Job ID | Conclusion |
| --- | --- | --- |
| official | `144777261710` | success |
| OHOS | `144777262098` | success |

The Core receipt records both consumer jobs checking out the accepted merge
`97cad7ed134f6f9f3f1dae00a1a4a51586b4a524` and passing their two tests each.

## Receiver provenance and compiler evidence

The receipt records canonical `CORE-SOURCE-MANIFEST.json` with:

- `sourceRevision`: `97cad7ed134f6f9f3f1dae00a1a4a51586b4a524`.
- `sourcePath`: `interop/ohos/receiver/v1`.
- File count: `10`.
- Digest: `075d71ab737c731414a804c094583484210efeb0ddd045df2e9f045a68c497de`.

The separate `receiver-sources.json` staging digest is
`fb1537c447835a96bb7095f599299727ad903556eb969726662a2c0e35405909`;
its `sourceCommit` equals the accepted merge. These two digests identify
different provenance records and are not interchangeable.

ArkTS compilation reported `BUILD SUCCESSFUL` with tools `26.0.0.821`, SDK
`26.0.0.105` / API `26`, and Node `v24.14.1`. The unsigned fixture HAP has
SHA-256 `50d4e511ee9823d731327ab1c30a9e5ed87b6e8e779103ee82ea08af84575231`.
It is a Core fixture, not an integrated or signed Python package.

Artifacts remain on GitHub. These are artifact upload digests, not replacement
source pins or Python package hashes:

| Artifact | GitHub artifact ID | Digest |
| --- | --- | --- |
| ArkTS | `15803338089` | `07dc9427adb69b14bfa7fdf338b9fffe95a160e20d06f6aca97b9475ea0f9f94` |
| Core verification | `15803832014` | `ad4df0343fb3f86d60d3b1f056d3d0985cccde52f24791ba1d12c65ead0236da` |
| Official consumer | `15803138084` | `c7d11fe364c6be1b924e67933afee8003b9dfe10b53e5ded26a229c111a0d4a7` |
| OHOS consumer | `15803457828` | `e2bb20b9acd277d39728f7d24c674942b6ee8b3317dd96eeae94514d737ae6b9` |

## Python adoption boundary and open gates

- Python's [`task.json`](../task.json) keeps `core_implementation_sha: null`.
  This receipt is delivery evidence, not authorization for a dependency pin wave.
- The [hosted setup](../../../../.github/actions/app-setup/action.yml) default
  remains `476a30acee21dc486ee2849dd8064a7be665e4d5`.
  [`pubspec.yaml`](../../../../pubspec.yaml) still uses `../qflistudio-core`.
  A sibling checkout's current files do not establish Python's adopted revision.
- The [OHOS capability profile](../../../../toolchain/capabilities.json) remains
  `actions=[]`, `commands={}`, `delivery=none`, `nestedPath=false`,
  `presentation=receiver`. No action is enabled by Core delivery alone.
- Python still needs an authorized immutable pin, synchronized receiver bytes
  with matching provenance, Ability/runtime adapter wiring, app-wide runtime
  admission and cancellation ownership, and hosted integration validation.
- Core's acceptance covers hosted source, synchronization, Dart tests, Node
  receiver behavior, ArkTS compilation and consumer smoke checks. It does not
  prove OS identity injection, URI grants, runtime stop, preview lifetime,
  device execution, signing or release promotion. Python has no preview action.
- Next's reusable gate and real Next-UID execution, signer-set and actual 16 KiB
  execution evidence remain separate gates. Core success does not close them.
- Device identity/grant/lifecycle acceptance remains open. Official signing
  stays in `qflistudio-release`; the Core fixture HAP is unsigned. This receipt
  grants neither installation nor release acceptance.

The earlier observations in [OHOS adapter research](ohos-adapter-boundary.md)
remain historical. Its top delivery note supersedes only the claim that Core
source/API are unavailable. Current Python integration gates are recorded in
[hosted progress](hosted-progress.md#external-integration-gates) and the
[Python design](../design.md). This docs-only handoff changes no code,
dependency, task metadata or capability. No local dynamic validation, artifact
download, device operation, Git mutation or CI dispatch was performed.
