# Core receiver source provenance

This directory is a source-only copy of the accepted Core OHOS receiver. It does
not wire an Ability, expose Python runtime operations, enable capabilities, or
change the application's Core dependency pin.

## Immutable identities

| Identity | Value |
| --- | --- |
| Source repository | `azurekiln2333/qflistudio-core` |
| Accepted implementation commit | `97cad7ed134f6f9f3f1dae00a1a4a51586b4a524` |
| Implementation repository tree | `5c9fe77699b1c331146fc470514804ac68cc6aaf` |
| Source directory | `interop/ohos/receiver/v1` |
| Source directory Git tree | `1ee430c291633bd86f40f16769f10f69c307d587` |
| Acceptance receipt commit | `0fff0893c8faee2d2a6f72d5c703d5d9acdbe74a` |
| Receipt path in Core | `.trellis/tasks/12-03-cross-app-toolchains/research/accepted-merge-receipt.md` |
| Receipt Git blob | `2adbaa469ba2178c3a903ff133572d4a7ddf1ad5` |
| Consumer source directory | `interop/shared/core/ohos/receiver/v1` |
| Copied source count | `10` |

Each copied `.ets` file has the same basename and exact bytes as its source Git
blob at the implementation commit. The sibling checkout's working tree and HEAD
are not source authorities. No code generator, build, test, or formatter was run
to produce this handoff.

## File inventory and integrity

[CORE-SOURCE-MANIFEST.json](ohos/receiver/v1/CORE-SOURCE-MANIFEST.json) records the
byte length and SHA-256 of every source file. Each manifest `path` is relative to
both the Core source directory and the consumer source directory above. The
manifest retains Core's schema-1 source-only format; provenance metadata is not
part of its ten-file inventory.

The manifest is compact UTF-8 without a BOM or terminal LF. Its SHA-256 is:

```text
075d71ab737c731414a804c094583484210efeb0ddd045df2e9f045a68c497de
```

[CORE-SOURCE.sha256](ohos/receiver/v1/CORE-SOURCE.sha256) contains that digest as
lowercase ASCII with one terminal LF. This file hashes the manifest bytes, not a
ZIP archive or the separate Core `receiver-sources.json` staging record. Preserve
the exact source and manifest bytes, including line endings, when committing and
checking out this handoff.

The public receiver barrel is
[ohos/receiver/v1/index.ets](ohos/receiver/v1/index.ets). Its factory is
`createInteropReceiverHost(ports: ReceiverPorts)`. Platform ports, native runtime
admission and cleanup, Want routing, OS grants, and Python execution remain
application integration work.

## Remaining coordinator work

Publish these explicit files through a source-only PR. Validate exact inventory,
file hashes, manifest bytes, and source identities on GitHub-hosted runners.
Core's sync helper fixes its consumer destination at `interop/shared/core`; this
handoff uses the nested source directory recorded above. A hosted check must use
that explicit mapping rather than applying the helper to the application root
and silently producing a second copy.

The existing app-check workflow discovers `tool/ci/*_test.py`, but this handoff
adds no verifier and changes no workflow. Its path filters do not currently
include `interop/**`. Hosted validation and future source-only change coverage
remain coordinator-owned. No runtime, device, signing, or release acceptance is
claimed by this source copy.
