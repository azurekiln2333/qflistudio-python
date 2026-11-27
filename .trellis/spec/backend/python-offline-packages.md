# Offline Python modules and project packages

## 1. Scope / Trigger

Read for `lib/python_packages.dart`, `python_module_catalog.dart`, bundled
Python assets, native import paths, and package consumers. The embedded engine
is MicroPython 1.24.1; a successful import or syntax check does not establish
full CPython compatibility. Assets retain provenance, licenses and tested scope
in `assets/python_stdlib/PROVENANCE.md` and `manifest.json`.

## 2. Signatures

```dart
typedef PythonPackageSyntaxCheck = Future<String?> Function(
  String source, String absoluteFilePath);
PythonPackageService({AssetBundle? assets, PythonPackageSyntaxCheck? syntaxCheck});
// Methods: moduleCatalog, ensureBundledModules(projectPath),
// listInstalled(projectPath:), show(projectPath:, name:),
// check/install(projectPath:, sourcePath:, name:, version:, isCancelled:),
// remove(projectPath:, name:, isCancelled:).
Future<PythonSyntaxResult> PythonProgramRunner.checkSource({
  required String projectPath, required String entryFile, required String source,
});
```

The compiler callback returns null only for actual success. A failed native
check with empty diagnostics still needs a nonempty rejection message. Results
expose typed success/compatible, message and issues fields. Operations may
return a package and preservedFiles; preparation returns directory and modules.

## 3. Contracts

- Project paths are explicit absolute existing directories. Package operations
  use a canonical per-project lock shared across service instances. Source may
  be an explicit local `.py`, directory, `.zip` or supported pure-source `.whl`.
  Downloads, build hooks, setup execution and native extensions are unsupported.
- Bundle manifest version 1 declares bundleVersion `v1`, global `files`
  `{path,sha256}`, and modules with name/version/summary/apis/files/license/source.
  The source asset digest must match before writes. Prepare into
  `.qfli/python/bundled/v1`, tracking ownership in
  `.qfli/python/bundled/installed.json`. Identical preparations preserve mtimes;
  missing owned files can be restored, modified or unmanaged files conflict.
- Installed package source/data lives under `lib/`, with digests in
  `.qfli/python/packages.json`. Stage and validate the complete transaction
  before publishing. Cancellation or write failure restores previous bytes and
  manifest. Remove only unchanged manifest-owned files; report preserved edits.
- Reject traversal, absolute/Windows alias paths, links, case collisions,
  unsupported binaries, encrypted archives and corrupt metadata/CRC. Limit
  file count to 4096, each file to 2 MiB and total source to 16 MiB. Bound actual
  output during decompression; declared ZIP sizes alone are insufficient.
- Compile every `.py` through the real compile-only callback. Static import and
  declared API/dependency checks are conservative, not a runtime guarantee.
  Inspect semicolon-separated direct imports after masking literals/comments.
  Upgrade compatibility uses the resulting module set, excluding old owned
  files that this upgrade deletes. Existing project modules override bundle
  metadata; never adopt their files as package ownership.
- Native import order is entry directory, project root, project `lib/`, then
  `.qfli/python/bundled/v1`. Normalize existing directories, tolerate absent
  optional directories, bound joins, preserve source identity and reset VM
  imports each invocation. This order is not a separate filesystem sandbox.
- Runner prepares verified bundles after the native capability probe and before
  execution. Bundle conflicts return not-run status and do not execute source.
  `checkSource` compiles exact unsaved text without saving/preparing/importing.
- `checkSource` compares the existing project root and entry in the canonical
  filesystem namespace. For unsaved entries, resolve the nearest existing
  ancestor and append missing components. Reject outside-project locations,
  dangling links, non-directory parents and resolution failures before VM work.
  Preserve caller path spellings and exact source text in native arguments so
  diagnostic filenames still match the editor. Never create an unsaved file.

## 4. Validation & Error Matrix

| Condition | Required result |
| --- | --- |
| Missing syntax callback | Local install/check rejected |
| Native syntax error | Reject; previous package remains usable |
| Missing dependency/known unsupported bundle API | Visible issue; no resolver |
| Invalid bundle digest or edited destination | Preparation failure; no execution |
| Aliased root/entry resolving inside the project | Compile exact supplied source without saving |
| Unresolvable or canonically outside entry | Unavailable syntax result before native invocation |
| Cancellation during publish/remove | Previous bytes and manifest restored |
| Malformed ownership manifest | Failure; do not discard ownership |
| Repeated unchanged prepare | Success without touching file/manifest mtime |
| Removed package leaves an empty directory | Its owned source/API is absent; do not claim namespace import must fail |

## 5. Good / Base / Bad Cases

- Good: install a local package importing supported `statistics.mean`, then
  execute it through the actual runner and automatic bundle path.
- Base: prepare the bundle in a fresh project, run, and repeat with fresh VM.
- Bad: accept source merely because it compiles, then advertise arbitrary pip
  compatibility or substitute host CPython execution for device evidence.

## 6. Tests Required

`python_packages_test.dart` covers ownership, rollback, links, archives,
post-upgrade dependencies, real compiler/no execution and idempotent mtimes.
`python_package_runtime_test.dart` exercises actual asset preparation plus
install/import/update/remove and pre-execution conflicts through the runner.
`python_module_imports_test.dart` tests native precedence, Unicode, freshness,
compile-only and cancellation recovery. `python_source_check_test.dart` checks
exact unsaved CRLF/Unicode text without side effects. In widget tests clear
rootBundle between fake async zones and use bounded runAsync pumping for asset
and filesystem I/O.

Source-check regressions cover both root and entry aliases, missing nested
components, sibling-prefix rejection, outward/dangling links and invalid parents.
Hosts unable to create links must report explicit skips. These channel tests
do not establish compiler execution; the package compiler case must use the
fresh hosted native library on both Windows and Linux.

`python tool/verify_python_modules.py` verifies manifest digests, all portable
API behaviors and selected differential vectors in the actual VM. Keep legacy
`--explicit-path` reports distinct from automatic imports. OHOS needs current
SO/HAP inspection plus installed module/package execution independently of
host checks. An x64 build never proves ARM64 device execution.

## 7. Wrong vs Correct

Wrong: trust ZIP uncompressedSize, inflate all bytes, then reject an overflow.
Correct: validate metadata and stop the decompression sink when actual bytes
exceed the declared/per-file bound, before adding files to the transaction.

Wrong: `return result.error.isEmpty ? null : result.error` in a syntax callback.
Correct: return null only when `result.success`; otherwise supply its diagnostic
or a nonempty compile-failure message.

## Numeric singleton contract

`statistics.geometric_mean(data)` consumes and validates the iterable before
special-casing a singleton. Preserve the empty, unsupported-type, nonfinite
and nonpositive rejections. A valid singleton returns `float(values[0])`;
multi-value inputs retain the existing logarithmic calculation. A needless
`exp(log(x))` round trip produced `4.999999999999999` for `[5]` on hosted
Windows. Preserve the exact singleton smoke assertion rather than widening
its tolerance. Every authored asset edit must update both module and global
manifest digests from the exact LF bytes and pass hosted byte verification.

## Existing checkout byte materialization

An attribute-only LF rule can leave an unchanged asset's inherited CRLF bytes
in an existing checkout. Validate actual worktree bytes against committed
manifest hashes after a pull; clean status and normalized parity are insufficient.
When target writes are prohibited, a reviewed source comment documenting the
LF/hash contract can create new blobs for ordinary ff-only materialization.
Keep ASTs/docstrings unchanged, update both digest declarations and qualify
upstream provenance for the comment-only addition. Recheck bytes after pulling;
do not treat an expected checkout rewrite as evidence that it occurred.
