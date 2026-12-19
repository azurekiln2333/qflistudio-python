#!/usr/bin/env python3
"""Hosted fixture tests for the Android Python toolchain package helper."""
from __future__ import annotations

import copy
import importlib.util
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest import mock
import zipfile

MODULE_PATH = Path(__file__).with_name("toolchain_package.py")
sys.path.insert(0, str(MODULE_PATH.parent))
SPEC = importlib.util.spec_from_file_location("toolchain_package", MODULE_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("cannot load toolchain package helper")
package = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(package)

import capability_document  # noqa: E402  (same module object the helper imported)

assert package.capability_document is capability_document, (
    "the packaging helper must use the single capability module")


class ToolchainPackageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="qfli-toolchain-package-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo = MODULE_PATH.resolve().parents[2]
        self.capabilities = self.repo / "toolchain/capabilities.json"
        self.stdlib = self.repo / "assets/python_stdlib"
        self.stage_root = self.root / "stage"
        self.app_apk = self.root / "app.apk"
        self.driver_root = self.root / "drivers"
        self.driver_root.mkdir()
        for abi in package.ABIS:
            driver_dir = self.driver_root / abi
            driver_dir.mkdir()
            for filename in package.DRIVERS:
                (driver_dir / filename).write_bytes(f"driver:{abi}:{filename}".encode())
        with zipfile.ZipFile(self.app_apk, "w") as archive:
            for abi in package.ABIS:
                archive.writestr(f"lib/{abi}/{package.RUNTIME}", f"runtime:{abi}".encode())
        version, version_code = package.parse_version(self.repo)
        package.stage(type("Args", (), {
            "version": version,
            "version_code": version_code,
            "capabilities": self.capabilities,
            "stdlib": self.stdlib,
            "app_apk": self.app_apk,
            "stage": self.stage_root,
        })())
        self.apk = self.root / "toolchain.apk"
        self.bad_elf = False
        self.xmltree_transform = lambda report: report
        package.prepare(type("Args", (), {
            "stage": self.stage_root,
            "capabilities": self.capabilities,
            "driver_root": self.driver_root,
        })())
        self.prepared = package.load_json(self.stage_root / "prepared.json")

    def make_apk(self, path: Path, mutate=None) -> None:
        module = self.stage_root / "module"
        members = {
            "AndroidManifest.xml": (module / "AndroidManifest.xml").read_bytes(),
            "resources.arsc": b"fixture",
        }
        for source in sorted((module / "jniLibs").rglob("*.so")):
            relative = source.relative_to(module / "jniLibs").as_posix()
            members[f"lib/{relative}"] = source.read_bytes()
        for source in sorted((module / "assets").rglob("*")):
            if source.is_file():
                relative = source.relative_to(module / "assets").as_posix()
                members[f"assets/{relative}"] = source.read_bytes()
        if mutate is not None:
            mutate(members)
        with zipfile.ZipFile(path, "w") as archive:
            for name, data in members.items():
                archive.writestr(name, data)

    def dynsym_fixture(self, name: str) -> str:
        """Realistic llvm-readelf .dynsym rows for the driver's runtime imports.

        The fixture carries the blank-valued undefined symbol, unversioned
        runtime imports and versioned libc imports a real Android driver
        reports, so the parser must tie each name to exactly one row.
        """
        symbols = package.DRIVER_RUNTIME_SYMBOLS.get(name, set())
        rows = ["", "Symbol table '.dynsym' contains rows:",
                "   Num:    Value          Size Type    Bind   Vis      Ndx Name"]
        rows.append("     0: 0000000000000000     0 NOTYPE  LOCAL  DEFAULT  UND ")
        index = 1
        rows.append(f"     {index}: 0000000000000000     0 FUNC    WEAK   DEFAULT  UND "
                    "__cxa_finalize@LIBC (2)")
        index += 1
        for symbol in sorted(symbols):
            rows.append(f"     {index}: 0000000000000000     0 FUNC    GLOBAL DEFAULT  UND {symbol}")
            index += 1
        rows.append(f"     {index}: 0000000000000000     0 FUNC    GLOBAL DEFAULT  UND "
                    "__stack_chk_fail@LIBC (2)")
        rows.append(f"     {index + 1}: 0000000000000000     0 FUNC    GLOBAL DEFAULT  UND "
                    "isalpha@LIBC (2)")
        rows.append(f"     {index + 2}: 0000000000000000     0 FUNC    GLOBAL DEFAULT  UND strcmp@LIBC (2)")
        rows.append(f"     {index + 3}: 0000000000000000     0 FUNC    GLOBAL DEFAULT  UND "
                    "memcpy@LIBC (2)")
        return "\n".join(rows) + "\n"

    def tool_output(self, argv: list[str], label: str) -> str:
        if label == "llvm-readelf":
            self.assertIn("--dyn-syms", argv)
            path = Path(argv[-1])
            abi = path.parent.name
            machine = "AArch64" if abi == "arm64-v8a" else "Advanced Micro Devices X86-64"
            if self.bad_elf:
                machine = "ARM"
            kind = "pie" if path.name in package.DRIVERS else "shared"
            report = (
                "  Type: DYN (Shared object file)\n"
                f"  Entry point address: {'0x1000' if kind == 'pie' else '0x0'}\n"
                f"  Machine: {machine}\n"
                "  LOAD 0x0 0x0 0x0 0x1000 0x1000 R E 0x4000\n"
            )
            if kind == "pie":
                report += "  INTERP 0x200 0x200 0x200 0x1c 0x1c R 0x1\n"
                report += "      [Requesting program interpreter: /system/bin/linker64]\n"
                report += "  (NEEDED) Shared library: [libqfli_py.so]\n"
                report += "  (FLAGS_1) Flags: PIE\n"
                report += self.dynsym_fixture(path.name)
            return report
        if label == "aapt2 badging":
            return ("package: name='com.azurekiln.qfli.pyflow.toolchain' "
                    f"versionCode='{self.prepared['versionCode']}' "
                    f"versionName='{self.prepared['version']}'\n")
        if label == "aapt2 manifest":
            return self.xmltree_transform(self.xmltree_fixture())
        if label == "zipalign 16 KiB check":
            return "Verification successful\n"
        raise AssertionError(f"unexpected tool invocation: {label} {argv}")

    def xmltree_fixture(self, escaped_strings: bool = False, aapt2: bool = False) -> str:
        manifest = package.load_json(self.stage_root / "module/assets/qfli-toolchain/manifest.json")
        values = {
            "protocol": package.PROTOCOL,
            "language": "python",
            "version": self.prepared["version"],
            "actions": json.dumps(manifest["actions"], separators=(",", ":")),
            "commands": json.dumps(manifest["commands"], sort_keys=True, separators=(",", ":")),
            "assetsVersion": manifest["assets"]["version"],
            "manifest": "qfli-toolchain/manifest.json",
        }
        lines = [
            "N: android=http://schemas.android.com/apk/res/android (line=1)",
            "  E: manifest (line=1)",
            f'    A: package="{package.APPLICATION_ID}" (Raw: "{package.APPLICATION_ID}")',
            "    E: uses-sdk (line=2)",
            "      A: android:minSdkVersion(0x0101020c)=(type 0x10)0x1d",
            "    E: application (line=3)",
            "      A: android:hasCode(0x0101000c)=(type 0x12)0x0",
            "      A: android:extractNativeLibs(0x010104ea)=(type 0x12)0xffffffff",
        ]
        for index, (key, value) in enumerate(values.items(), start=4):
            full = f"com.azurekiln.qfli.toolchain.{key}"
            quoted = json.dumps(value, ensure_ascii=False) if escaped_strings else f'"{value}"'
            lines += [
                f"      E: meta-data (line={index})",
                f'        A: android:name(0x01010003)="{full}" (Raw: "{full}")',
                f"        A: android:value(0x01010024)={quoted} (Raw: {quoted})",
            ]
        report = "\n".join(lines) + "\n"
        if aapt2:
            # AOSP Debug.cpp XmlPrinter emits namespace_uri; BinaryPrimitive's
            # PrettyPrint emits literal booleans (android-15.0.0_r1).
            report = report.replace("A: android:", f"A: {package.ANDROID_NS}:")
            report = report.replace("(type 0x12)0x0", "false")
            report = report.replace("(type 0x12)0xffffffff", "true")
            report = report.replace("(type 0x10)0x1d", "29")
        return report

    def inspect_candidate(self) -> None:
        args = type("Args", (), {
            "apk": self.apk,
            "app_apk": self.app_apk,
            "stage": self.stage_root,
            "capabilities": self.capabilities,
            "readelf": "llvm-readelf-fixture",
            "aapt2": "aapt2-fixture",
            "zipalign": "zipalign-fixture",
        })()
        with mock.patch.object(package, "run_tool", side_effect=self.tool_output):
            package.inspect(args)

    def test_stage_prepare_inspect_accept_exact_runtime_and_module(self):
        self.make_apk(self.apk)
        self.xmltree_transform = lambda _report: self.xmltree_fixture(aapt2=True)
        self.inspect_candidate()
        self.assertEqual(len(self.prepared["nativeFiles"]), 6)

    def test_official_aapt2_uri_booleans_and_bound_alias_equivalence(self):
        self.make_apk(self.apk)
        official = self.xmltree_fixture(aapt2=True)
        has_code = f"{package.ANDROID_NS}:hasCode(0x0101000c)=false"
        for report in (
            official,
            official.replace(has_code, 'android:hasCode(0x0101000c)=false (Raw: "false")'),
            official.replace("N: android=", "N: platform="),
            official.replace(f"N: android={package.ANDROID_NS} (line=1)\n", ""),
            self.xmltree_fixture(escaped_strings=True, aapt2=True),
        ):
            with self.subTest(report=report[:120]):
                self.xmltree_transform = lambda _report, replacement=report: replacement
                self.inspect_candidate()

    def test_aapt2_application_local_namespace_closes_prior_sibling(self):
        self.make_apk(self.apk)
        official_lines = self.xmltree_fixture(aapt2=True).splitlines()
        application_start = official_lines.index("    E: application (line=3)")
        # XmlPrinter prints a declaration at the sibling indent, then indents
        # the declaring element and its contents by one more level.
        prefix = [
            "E: manifest (line=1)",
            f'  A: package="{package.APPLICATION_ID}" (Raw: "{package.APPLICATION_ID}")',
            "  E: uses-sdk (line=2)",
            f"  N: android={package.ANDROID_NS} (line=3)",
        ]
        application_lines = official_lines[application_start:]
        for bound_alias in (False, True):
            suffix = "\n".join(application_lines)
            if bound_alias:
                suffix = suffix.replace(f"A: {package.ANDROID_NS}:", "A: android:")
            report = "\n".join(prefix) + "\n" + suffix + "\n"
            with self.subTest(bound_alias=bound_alias):
                tree = package.parse_aapt2_xmltree(report)
                self.assertEqual([node.tag for node in tree], ["uses-sdk", "application"])
                self.assertEqual(list(tree[0]), [])
                self.xmltree_transform = lambda _report, replacement=report: replacement
                self.inspect_candidate()

    def test_aapt2_rejects_namespace_lookalikes_unbound_alias_and_duplicate_aliases(self):
        self.make_apk(self.apk)
        official = self.xmltree_fixture(aapt2=True)
        android = package.ANDROID_NS
        has_code = f"      A: {android}:hasCode(0x0101000c)=false\n"
        reports = [official.replace(f"A: {android}:", f"A: {lookalike}:") for lookalike in (
            "https://schemas.android.com/apk/res/android",
            "http://schemas.android.com/apk/res/android.evil",
            "http://schemas.android.com/apk/res/android/",
            "http://example.com/apk/res/android",
            "unrelated",
        )]
        reports += [
            official.replace(f"N: android={android}", "N: android=http://example.com/android"),
            self.xmltree_fixture().replace(f"N: android={android} (line=1)\n", ""),
            official.replace(has_code, has_code + has_code),
            official.replace(has_code, has_code + "      A: android:hasCode(0x0101000c)=false\n"),
            official.replace(has_code, has_code + "      A: android:hasCode(0x0101000c)=true\n"),
            official.replace(":hasCode(", ":hasCodeExtra("),
            official.replace(f"A: {android}:hasCode", "A: hasCode"),
            official.replace(f"A: {android}:name", "A: unrelated:name"),
            official.replace(f"A: {android}:value", "A: unrelated:value"),
            # A binding on uses-sdk ends before its sibling application.
            self.xmltree_fixture().replace(f"N: android={android} (line=1)\n", "").replace(
                "    E: uses-sdk (line=2)\n",
                f"    N: android={android} (line=2)\n      E: uses-sdk (line=2)\n").replace(
                "      A: android:minSdkVersion", "        A: android:minSdkVersion"),
            official.replace(f'A: {android}:value(0x01010024)="python"',
                             f'A: {android}:value(0x01010024)="python"\n'
                             '        A: android:value(0x01010024)="python"'),
        ]
        for report in reports:
            with self.subTest(report=report[:120]):
                self.xmltree_transform = lambda _report, replacement=report: replacement
                with mock.patch.object(package.sys, "stderr", io.StringIO()):
                    with self.assertRaises(package.PackageError):
                        self.inspect_candidate()

    def test_aapt2_uri_still_requires_false_boolean_and_node_local_metadata(self):
        self.make_apk(self.apk)
        official = self.xmltree_fixture(aapt2=True)
        has_code = f"      A: {package.ANDROID_NS}:hasCode(0x0101000c)=false\n"
        reports = [official.replace(has_code, has_code.replace("=false", f"={wrong}")) for wrong in (
            "true", '"false" (Raw: "false")', "0", "(type 0x10)0x0", 'false (Raw: "true")',
        )]
        swapped = official.replace("com.azurekiln.qfli.toolchain.protocol", "TEMP")
        swapped = swapped.replace("com.azurekiln.qfli.toolchain.language",
                                  "com.azurekiln.qfli.toolchain.protocol")
        reports += [
            swapped.replace("TEMP", "com.azurekiln.qfli.toolchain.language"),
            official.replace(has_code, "") + has_code.replace("      A:", "        A:"),
            official.replace(f'{package.ANDROID_NS}:value(0x01010024)="python"',
                             f'{package.ANDROID_NS}:resource(0x01010025)="python"'),
        ]
        for report in reports:
            with self.subTest(report=report[-120:]):
                self.xmltree_transform = lambda _report, replacement=report: replacement
                with mock.patch.object(package.sys, "stderr", io.StringIO()):
                    with self.assertRaises(package.PackageError):
                        self.inspect_candidate()

    def test_manifest_validation_failure_logs_bounded_raw_dump_and_remains_failure(self):
        self.make_apk(self.apk)
        official = self.xmltree_fixture(aapt2=True)
        report = official.replace(":hasCode(0x0101000c)=false", ":hasCode(0x0101000c)=true")
        report += "padding\n" * 210 + "beyond-line-limit\n"
        self.xmltree_transform = lambda _report: report
        output = io.StringIO()
        with mock.patch.object(package.sys, "stderr", output):
            with self.assertRaisesRegex(package.PackageError, "hasCode=false"):
                self.inspect_candidate()
        diagnostic = output.getvalue()
        self.assertIn(f"{package.ANDROID_NS}:hasCode(0x0101000c)=true", diagnostic)
        self.assertIn("[manifest dump truncated]", diagnostic)
        self.assertNotIn("beyond-line-limit", diagnostic)
        self.assertLessEqual(len(diagnostic.splitlines()), 203)

    def test_raw_manifest_dump_has_utf8_byte_limit_and_short_dump_is_complete(self):
        for report in ("é" * 20000 + "\nbeyond-byte-limit\n", "E: manifest (line=1)\n"):
            output = io.StringIO()
            with mock.patch.object(package.sys, "stderr", output):
                package.dump_aapt2_manifest_failure(report)
            diagnostic = output.getvalue()
            self.assertLessEqual(len(diagnostic.encode("utf-8")), 32768 + 200)
            if report.startswith("é"):
                self.assertIn("[manifest dump truncated]", diagnostic)
                self.assertNotIn("beyond-byte-limit", diagnostic)
                self.assertNotIn("\ufffd", diagnostic)
            else:
                self.assertIn(report, diagnostic)
                self.assertNotIn("[manifest dump truncated]", diagnostic)

    def test_typed_and_literal_booleans_and_aapt2_string_printers(self):
        self.make_apk(self.apk)
        for transform in (
            lambda report: report,
            lambda report: report.replace("(type 0x12)0x0", "(type 0x12)0x00000000"),
            lambda report: report.replace("(type 0x12)0x0", "false"),
            lambda report: report.replace("(type 0x12)0x0", 'false (Raw: "false")'),
            lambda report: report.replace("(type 0x12)0xffffffff", "(type 0x12)0x1"),
            lambda _report: self.xmltree_fixture(escaped_strings=True),
        ):
            with self.subTest(transform=transform):
                self.xmltree_transform = transform
                self.inspect_candidate()

    def test_hascode_requires_false_boolean_on_application(self):
        self.make_apk(self.apk)
        has_code = "      A: android:hasCode(0x0101000c)=(type 0x12)0x0\n"
        for transform in (
            lambda report: report.replace("(type 0x12)0x0", "(type 0x12)0xffffffff"),
            lambda report: report.replace("(type 0x12)0x0", "(type 0x10)0x0"),
            lambda report: report.replace("(type 0x12)0x0", '"false" (Raw: "false")'),
            lambda report: report.replace("(type 0x12)0x0", '(type 0x12)0x0 (Raw: "true")'),
            lambda report: report.replace(has_code, ""),
            lambda report: report.replace(has_code, has_code + has_code),
            lambda report: report.replace(has_code, "") + has_code.replace("      A:", "        A:"),
        ):
            with self.subTest(transform=transform):
                self.xmltree_transform = transform
                with self.assertRaises(package.PackageError):
                    self.inspect_candidate()

    def test_metadata_key_and_value_must_match_on_the_same_unique_node(self):
        self.make_apk(self.apk)
        prefix = "com.azurekiln.qfli.toolchain."
        swapped = self.xmltree_fixture().replace(prefix + "protocol", prefix + "TEMP")
        swapped = swapped.replace(prefix + "language", prefix + "protocol").replace(
            prefix + "TEMP", prefix + "language")
        for report in (
            swapped,
            self.xmltree_fixture().replace('"qfli-toolchain/1"', '"prefix-qfli-toolchain/1-suffix"'),
            self.xmltree_fixture().replace('android:value(0x01010024)="python"',
                                           'android:resource(0x01010025)="python"'),
            self.xmltree_fixture() + (
                "      E: meta-data (line=99)\n"
                f'        A: android:name(0x01010003)="{prefix}protocol"\n'
                '        A: android:value(0x01010024)="qfli-toolchain/1"\n'),
            self.xmltree_fixture().replace('"python" (Raw: "python")', '"python" (Raw: "other")'),
        ):
            with self.subTest(report=report[-120:]):
                self.xmltree_transform = lambda _report, replacement=report: replacement
                with self.assertRaises(package.PackageError):
                    self.inspect_candidate()

    def test_manifest_rejects_components_permissions_wrong_extraction_and_code_class(self):
        self.make_apk(self.apk)
        reports = [
            self.xmltree_fixture() + f"      E: {component} (line=99)\n"
            for component in (
                "activity", "activity-alias", "service", "receiver", "provider",
                "instrumentation", "permission", "uses-permission", "uses-permission-sdk-23",
            )
        ]
        reports += [
            self.xmltree_fixture().replace("(type 0x12)0xffffffff", "(type 0x12)0x0"),
            self.xmltree_fixture().replace("    E: application (line=3)\n", ""),
            self.xmltree_fixture() + "    E: application (line=99)\n",
            self.xmltree_fixture().replace("    E: application (line=3)\n",
                '    E: application (line=3)\n      A: android:name(0x01010003)="CodeClass"\n'),
        ]
        for report in reports:
            with self.subTest(report=report[-120:]):
                self.xmltree_transform = lambda _report, replacement=report: replacement
                with self.assertRaises(package.PackageError):
                    self.inspect_candidate()

    def test_apk_assets_follow_assetsroot_stdlib_and_reject_tampering(self):
        self.make_apk(self.apk)
        with zipfile.ZipFile(self.apk) as archive:
            manifest = json.loads(archive.read("assets/qfli-toolchain/manifest.json"))
            paths = [record["path"] for record in manifest["assets"]["files"]]
            self.assertEqual(len(paths), 16)
            self.assertIn("capabilities.json", paths)
            self.assertTrue(all(path == "capabilities.json" or path.startswith("stdlib/") for path in paths))
            for abi in package.ABIS:
                self.assertEqual(archive.read(f"lib/{abi}/{package.RUNTIME}"), f"runtime:{abi}".encode())
        member = "assets/qfli-toolchain/stdlib/copy.py"
        for change in (
            lambda members: members.pop(member),
            lambda members: members.__setitem__(member, members[member] + b"# tampered\n"),
            lambda members: members.update({"assets/qfli-toolchain/stdlib/extra.py": b"pass\n"}),
            lambda members: members.__setitem__("assets/qfli-toolchain/capabilities.json", b"{}"),
            lambda members: members.__setitem__("assets/qfli-toolchain/copy.py", members.pop(member)),
            lambda members: members.__setitem__("classes.dex", b"code"),
        ):
            with self.subTest(change=change):
                self.make_apk(self.apk, change)
                with self.assertRaises(package.PackageError):
                    self.inspect_candidate()

    def test_inspect_rejects_nonempty_asset_archives(self):
        manifest_path = self.stage_root / "module/assets/qfli-toolchain/manifest.json"
        manifest = package.load_json(manifest_path)
        manifest["assets"]["archives"] = [{
            "id": "unused", "assetPath": "qfli-toolchain/unused.zip", "abi": "common",
            "size": 1, "sha256": "0" * 64,
        }]
        manifest_path.write_bytes(package.canonical_json(manifest))
        self.prepared["manifestSha256"] = package.sha256_file(manifest_path)
        (self.stage_root / "prepared.json").write_bytes(package.canonical_json(self.prepared))
        self.make_apk(self.apk)
        with self.assertRaisesRegex(package.PackageError, "^Python candidate must not declare asset archives$"):
            self.inspect_candidate()
        self.assertFalse((self.stage_root / "inspect").exists())

    def test_runtime_source_identity_is_not_satisfied_by_inventory_hash_alone(self):
        self.make_apk(self.apk)
        with zipfile.ZipFile(self.app_apk, "w") as archive:
            for abi in package.ABIS:
                archive.writestr(f"lib/{abi}/{package.RUNTIME}", f"other-runtime:{abi}".encode())
        with self.assertRaisesRegex(package.PackageError, "same-run app"):
            self.inspect_candidate()

    def test_diagnostics_are_checksums_not_contract_provenance_or_receipts(self):
        self.make_apk(self.apk)
        self.inspect_candidate()
        diagnostic_root = self.root / "diagnostics"
        (diagnostic_root / "packages").mkdir(parents=True)
        apk = diagnostic_root / "packages" / (
            f"qfli-toolchain-pyflow-{self.prepared['version']}-android-arm64-x64.apk")
        shutil.copyfile(self.apk, apk)
        package.diagnostics(type("Args", (), {
            "stage": self.stage_root, "diagnostic_root": diagnostic_root,
        })())
        self.assertEqual({path.name for path in diagnostic_root.iterdir()}, {
            "packages", "toolchain-diagnostics.json", "DIAGNOSTIC-SHA256SUMS",
        })
        report = package.load_json(diagnostic_root / "toolchain-diagnostics.json")
        self.assertIs(report["releaseEligible"], False)
        self.assertEqual(report["publication"], "blocked")
        self.assertNotIn("contractSha", report)
        self.assertNotIn("coreSha", report)
        self.assertNotIn("nextSha", report)
        self.assertEqual(report["stagedApk"]["sha256"], package.sha256_file(apk))
        lines = (diagnostic_root / "DIAGNOSTIC-SHA256SUMS").read_bytes()
        self.assertNotIn(b"\r", lines)
        self.assertEqual(set(lines.decode("ascii").splitlines()), {
            f"{package.sha256_file(path)}  {path.relative_to(diagnostic_root).as_posix()}"
            for path in (apk, diagnostic_root / "toolchain-diagnostics.json")
        })

    def test_diagnostics_reject_old_provenance_or_extra_package(self):
        self.make_apk(self.apk)
        for extra in ("toolchain-provenance.json", "packages/extra.apk"):
            diagnostic_root = self.root / ("diagnostics-" + Path(extra).name)
            (diagnostic_root / "packages").mkdir(parents=True)
            apk = diagnostic_root / "packages" / (
                f"qfli-toolchain-pyflow-{self.prepared['version']}-android-arm64-x64.apk")
            shutil.copyfile(self.apk, apk)
            (diagnostic_root / extra).write_text("{}", encoding="utf-8")
            with self.subTest(extra=extra):
                with self.assertRaises(package.PackageError):
                    package.diagnostics(type("Args", (), {
                        "stage": self.stage_root, "diagnostic_root": diagnostic_root,
                    })())
                self.assertFalse((diagnostic_root / "toolchain-diagnostics.json").exists())

    def test_capability_canonical_vectors_match_exact_utf8_bytes_and_digest(self):
        vectors_path = MODULE_PATH.with_name("fixtures") / "capability-canonical-vectors.json"
        vectors = package.load_json(vectors_path)
        self.assertEqual(vectors["fixture"], "qfli-capability-canonical-strings/1")
        self.assertEqual(len(vectors["valid"]), 4)
        for vector in vectors["valid"]:
            with self.subTest(vector=vector["id"]):
                source = self.root / (vector["id"] + ".json")
                source.write_text(vector["inputJson"], encoding="utf-8")
                value = package.load_json(source)
                canonical = package.canonical_json(value)
                self.assertEqual(canonical, vector["canonical"].encode("utf-8"))
                self.assertEqual(len(canonical), vector["byteLength"])
                self.assertEqual(canonical.hex(), vector["utf8Hex"])
                self.assertEqual(package.sha256(canonical), vector["sha256"])
                self.assertNotIn(b"\xef\xbb\xbf", canonical[:3])
                self.assertFalse(canonical.endswith(b"\n"))

    def test_capability_canonical_vectors_reject_strict_loader_inputs(self):
        vectors_path = MODULE_PATH.with_name("fixtures") / "capability-canonical-vectors.json"
        vectors = package.load_json(vectors_path)
        self.assertEqual(len(vectors["reject"]), 7)
        for vector in vectors["reject"]:
            with self.subTest(vector=vector["id"]):
                source = self.root / (vector["id"] + ".json")
                source.write_text(vector["inputJson"], encoding="utf-8")
                with self.assertRaises(package.PackageError):
                    package.load_json(source)

    def test_json_loader_rejects_invalid_utf8_and_nested_lone_surrogates(self):
        source = self.root / "invalid-unicode.json"
        source.write_bytes(b'{"value":"\xff"}')
        with self.assertRaises(package.PackageError):
            package.load_json(source)
        for label, text in (
            ("nested-high-key", r'{"nested":[{"\ud800":"value"}]}'),
            ("nested-low-key", r'{"nested":[{"\udc00":"value"}]}'),
            ("nested-high-value", r'{"nested":[{"key":"\ud800"}]}'),
            ("nested-low-value", r'{"nested":[{"key":"\udc00"}]}'),
        ):
            with self.subTest(case=label):
                source.write_text(text, encoding="utf-8")
                with self.assertRaisesRegex(package.PackageError, "unpaired surrogate"):
                    package.load_json(source)

    def test_canonical_json_rejects_nested_lone_surrogate_keys_and_values(self):
        for label, value in (
            ("nested-high-key", {"nested": [{"bad\ud800": "value"}]}),
            ("nested-low-key", {"nested": [{"bad\udc00": "value"}]}),
            ("nested-high-value", {"nested": [{"key": "bad\ud800"}]}),
            ("nested-low-value", {"nested": [{"key": "bad\udc00"}]}),
        ):
            with self.subTest(case=label):
                with self.assertRaisesRegex(package.PackageError, "unpaired surrogate"):
                    package.canonical_json(value)

    def test_nonquery_actions_reject_query_modes(self):
        value = json.loads(self.capabilities.read_text(encoding="utf-8"))
        actions = value["platforms"]["android"]["actions"]
        self.assertEqual([action["action"] for action in actions], ["run", "analyze", "compile"])
        for action in actions:
            candidate = copy.deepcopy(value)
            descriptor = next(item for item in candidate["platforms"]["android"]["actions"]
                              if item["action"] == action["action"])
            descriptor["queryModes"] = ["statement"]
            path = self.root / (action["action"] + "-query-modes.json")
            path.write_text(json.dumps(candidate, ensure_ascii=False), encoding="utf-8")
            with self.subTest(action=action["action"]):
                with self.assertRaises(package.PackageError):
                    package.validate_capabilities(path)

    def test_capability_schema_rejects_unknown_revision_or_fields(self):
        value = json.loads(self.capabilities.read_text(encoding="utf-8"))
        for change in (
            lambda item: item.update(schema=2),
            lambda item: item.update(unexpected=True),
            lambda item: item["platforms"]["android"]["actions"][0].update(action="format"),
        ):
            candidate = copy.deepcopy(value)
            change(candidate)
            path = self.root / "capabilities.json"
            path.write_text(json.dumps(candidate), encoding="utf-8")
            with self.subTest(candidate=candidate):
                with self.assertRaises(package.PackageError):
                    package.validate_capabilities(path)

    def test_native_inventory_rejects_schema_duplicate_and_wrong_member(self):
        records = copy.deepcopy(self.prepared["nativeFiles"])
        malformed = copy.deepcopy(records)
        malformed[0]["unknown"] = True
        duplicate = copy.deepcopy(records)
        duplicate.append(copy.deepcopy(duplicate[0]))
        wrong_size = copy.deepcopy(records)
        wrong_size[0]["size"] = True
        wrong_member = copy.deepcopy(records)
        wrong_member[0]["file"] = "libunexpected.so"
        oversized = copy.deepcopy(records)
        oversized[0]["size"] = 2147483649
        for candidate in (malformed, duplicate, wrong_size, wrong_member, oversized, {"records": records}):
            with self.subTest(candidate=str(candidate)[:100]):
                with self.assertRaises(package.PackageError):
                    package.validate_native_records(candidate)
        self.assertEqual(len(package.validate_native_records(records)), 6)

    def test_apk_rejects_missing_extra_and_hash_mismatched_native_members(self):
        runtime_member = "lib/arm64-v8a/libqfli_py.so"
        driver_member = "lib/x86_64/libqfli_python.so"

        def missing(members):
            del members[runtime_member]

        self.make_apk(self.apk, missing)
        with self.assertRaises(package.PackageError):
            self.inspect_candidate()

        self.make_apk(self.apk, lambda members: members.update({"lib/x86_64/libextra.so": b"extra"}))
        with self.assertRaises(package.PackageError):
            self.inspect_candidate()

        self.make_apk(self.apk, lambda members: members.__setitem__(
            driver_member, members[driver_member] + b"x"))
        with self.assertRaises(package.PackageError):
            self.inspect_candidate()

    def test_elf_machine_pie_alignment_interpreter_flags_dependencies_and_textrel(self):
        self.make_apk(self.apk)
        self.bad_elf = True
        with self.assertRaises(package.PackageError):
            self.inspect_candidate()
        self.bad_elf = False

        original = self.tool_output

        def reject_report(transform):
            def output(argv, label):
                report = original(argv, label)
                if label == "llvm-readelf":
                    report = transform(report, Path(argv[-1]))
                return report

            with mock.patch.object(package, "run_tool", side_effect=output):
                with self.assertRaises(package.PackageError):
                    package.inspect(type("Args", (), {
                        "apk": self.apk, "app_apk": self.app_apk, "stage": self.stage_root,
                        "capabilities": self.capabilities, "readelf": "readelf", "aapt2": "aapt2",
                        "zipalign": "zipalign",
                    })())

        reject_report(lambda report, path: report.replace(
            "  (FLAGS_1) Flags: PIE\n", "") if path.name in package.DRIVERS else report)
        reject_report(lambda report, path: report.replace(
            "  INTERP 0x200 0x200 0x200 0x1c 0x1c R 0x1\n", "")
            if path.name in package.DRIVERS else report)
        reject_report(lambda report, _path: report.replace(
            "  LOAD 0x0 0x0 0x0 0x1000 0x1000 R E 0x4000\n",
            "  LOAD 0x0 0x0 0x0 0x1000 0x1000 R E 0x1000\n"))
        reject_report(lambda report, _path: report + "  (TEXTREL) 0x0\n")
        reject_report(lambda report, path: report + "  (NEEDED) Shared library: [libunknown.so]\n"
            if path.name in package.DRIVERS else report)
        reject_report(lambda report, path: report.replace(
            "/system/bin/linker64", "/other/linker64") if path.name in package.DRIVERS else report)
        reject_report(lambda report, path: report.replace(
            "  (NEEDED) Shared library: [libqfli_py.so]\n", "") if path.name in package.DRIVERS else report)
        reject_report(lambda report, path: report + "  (FLAGS_1) Flags: PIE\n"
            if path.name == package.RUNTIME else report)
        reject_report(lambda report, path: report + "  INTERP 0x200 0x200 0x200 0x1c 0x1c R 0x1\n"
            if path.name == package.RUNTIME else report)
        reject_report(lambda report, path: report.replace(
            "Entry point address: 0x1000", "Entry point address: 0x0")
            if path.name in package.DRIVERS else report)

    def test_driver_runtime_symbols_must_match_the_call_sites(self):
        """Byte identity plus a NEEDED name cannot prove the runtime ABI."""
        self.make_apk(self.apk)
        for driver, expected in package.DRIVER_RUNTIME_SYMBOLS.items():
            report = self.dynsym_fixture(driver)
            # A link step records the version on the import itself, so the
            # versioned shape is derived from these rows, not assumed.
            versioned = "\n".join(
                line + "@LIBC (2)" if any(line.endswith(f"UND {symbol}") for symbol in expected)
                else line for line in report.splitlines()) + "\n"
            self.assertNotEqual(versioned, report)
            with self.subTest(driver=driver, case="realistic rows"):
                self.assertEqual(package.check_driver_runtime_symbols(Path(driver), report),
                                 expected)
                # Unrelated nonruntime imports (libc, weak, local) stay ignored.
                self.assertIn("__stack_chk_fail@LIBC", report)
                self.assertIn("isalpha@LIBC", report)
            with self.subTest(driver=driver, case="versioned"):
                self.assertEqual(package.check_driver_runtime_symbols(
                    Path(driver), versioned), expected)
            with self.subTest(driver=driver, case="blank und symbol"):
                blank_row = "     0: 0000000000000000     0 NOTYPE  LOCAL  DEFAULT  UND "
                rows = report.splitlines()
                # A blank-valued row sits directly above a genuine runtime row:
                # a blank name column must not consume the following row.
                moved = next(iter(sorted(expected)))
                runtime_row = next(line for line in rows if line.endswith(f"UND {moved}"))
                rows.remove(runtime_row)
                moved_rows = list(rows)
                moved_rows.insert(moved_rows.index(blank_row) + 1, runtime_row)
                self.assertEqual(package.check_driver_runtime_symbols(
                    Path(driver), "\n".join(moved_rows) + "\n"), expected)
                # A skipped blank row and a blank UND symbol never match.
                sparse = report.replace(
                    blank_row + "\n",
                    blank_row + "\n"
                    "    97: 0000000000000000     0 FUNC    GLOBAL DEFAULT  UND k_sort\n")
                self.assertEqual(package.check_driver_runtime_symbols(
                    Path(driver), sparse), expected)
                joined = report.replace(blank_row + "\n", blank_row)
                self.assertEqual(package.check_driver_runtime_symbols(
                    Path(driver), joined), expected)
            for case, source, suffix in (("dropped", report, ""),
                                         ("versioned dropped", versioned, "@LIBC (2)")):
                with self.subTest(driver=driver, case=case):
                    dropped = next(iter(sorted(expected)))
                    without = "\n".join(
                        line for line in source.splitlines()
                        if not line.endswith(f"UND {dropped}{suffix}")) + "\n"
                    self.assertNotEqual(without, source)
                    with self.assertRaises(package.PackageError):
                        package.check_driver_runtime_symbols(Path(driver), without)
            with self.subTest(driver=driver, case="extra"):
                with self.assertRaises(package.PackageError):
                    package.check_driver_runtime_symbols(
                        Path(driver),
                        report + "     99: 0000000000000000     0 FUNC    GLOBAL DEFAULT  UND qfli_py_unreviewed\n")
            with self.subTest(driver=driver, case="extra versioned"):
                with self.assertRaises(package.PackageError):
                    package.check_driver_runtime_symbols(
                        Path(driver),
                        report + "     99: 0000000000000000     0 FUNC    GLOBAL DEFAULT  UND "
                                 "qfli_py_unreviewed@LIBC (2)\n")

    def test_runtime_symbols_are_not_checked_for_the_shared_runtime(self):
        self.assertEqual(package.check_driver_runtime_symbols(
            Path(package.RUNTIME), self.dynsym_fixture(package.RUNTIME)), set())

    def test_inspect_rejects_a_driver_that_imports_an_unknown_runtime_symbol(self):
        self.make_apk(self.apk)
        original = self.tool_output

        def output(argv, label):
            report = original(argv, label)
            path = Path(argv[-1])
            if label == "llvm-readelf" and path.name in package.DRIVERS:
                report += "     99: 0000000000000000     0 FUNC    GLOBAL DEFAULT  UND qfli_py_unreviewed\n"
            return report

        with mock.patch.object(package, "run_tool", side_effect=output):
            with self.assertRaises(package.PackageError):
                package.inspect(type("Args", (), {
                    "apk": self.apk, "app_apk": self.app_apk, "stage": self.stage_root,
                    "capabilities": self.capabilities, "readelf": "readelf",
                    "aapt2": "aapt2", "zipalign": "zipalign",
                })())

    def test_prepare_rejects_a_stale_same_run_runtime_binding(self):
        """A reused stage record must not vouch for newly copied runtime bytes."""
        stage_meta = package.load_json(self.stage_root / "stage.json")
        for abi in package.ABIS:
            (self.stage_root / "runtime" / abi / package.RUNTIME).write_bytes(
                b"runtime-replaced-after-extraction")
        with self.assertRaises(package.PackageError):
            package.prepare(type("Args", (), {
                "stage": self.stage_root, "capabilities": self.capabilities,
                "driver_root": self.driver_root,
            })())
        self.assertEqual(stage_meta["runtimeInputs"][package.ABIS[0]]["file"], package.RUNTIME)

    def test_manifest_commands_must_resolve_to_inventoried_pie_drivers(self):
        records = self.prepared["nativeFiles"]
        # The frozen capability document declares no command, so an empty map
        # stays valid while still returning the indexed inventory.
        self.assertEqual(set(package.validate_manifest_commands({}, records)),
                         {f"lib/{abi}/{name}" for abi in package.ABIS
                          for name in (package.RUNTIME, *package.DRIVERS)})
        good = {"python": {"file": "libqfli_python.so", "kind": "pie"}}
        package.validate_manifest_commands(good, records)
        for name, command in (
            ("Python", good["python"]),
            ("python", {"file": "libqfli_python.so", "kind": "shared"}),
            ("python", {"file": "libunreviewed.so", "kind": "pie"}),
            ("python", {"file": "libqfli_python.so", "kind": "pie", "extra": 1}),
        ):
            with self.subTest(name=name, command=command):
                with self.assertRaises(package.PackageError):
                    package.validate_manifest_commands({name: command}, records)
        truncated = [record for record in records if record["file"] != "libqfli_python.so"]
        with self.assertRaises(package.PackageError):
            package.validate_manifest_commands(good, truncated)

    def test_json_loader_rejects_escaped_nested_nul(self):
        path = self.root / "nul.json"
        path.write_text('{"nested":[{"key":"bad\\u0000value"}]}', encoding="utf-8")
        with self.assertRaises(package.PackageError):
            package.load_json(path)
        path.write_text('{"nested":{"bad\\u0000key":true}}', encoding="utf-8")
        with self.assertRaises(package.PackageError):
            package.load_json(path)

    def test_recursive_nul_and_zip_member_control_bytes_are_rejected(self):
        with self.assertRaises(package.PackageError):
            package.canonical_json({"nested": ["bad\0value"]})
        with self.assertRaises(package.PackageError):
            package.zip_entries(type("Archive", (), {"infolist": lambda self: [
                type("Info", (), {"filename": "assets/bad\x01name"})()
            ]})())


if __name__ == "__main__":
    unittest.main(verbosity=2)
