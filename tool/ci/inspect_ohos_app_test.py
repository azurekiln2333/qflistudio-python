"""Hosted APP inspection regressions; native semantics stay in existing checks."""

from contextlib import redirect_stderr, redirect_stdout
import copy
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
import warnings
import zipfile

from inspect_ohos_app import inspect_app, main


BUNDLE = "com.azurekiln.qfli.pyflow"


def zip_bytes(entries, compression=zipfile.ZIP_STORED):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", compression=compression) as archive:
        for name, payload in entries.items():
            archive.writestr(name, payload)
    return stream.getvalue()


def encoded(value):
    return json.dumps(value).encode("utf-8")


class InspectOhosAppTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.hap = self.root / "entry-default-unsigned.hap"
        self.app = self.root / "ohos-default-unsigned.app"
        self.report = self.root / "app-inspection.txt"
        self.pack = {"summary": {"app": {
            "bundleName": BUNDLE, "version": {"code": 1000000, "name": "1.0.0"}
        }}}
        self.payload = {
            "module.json": encoded({"app": {
                "bundleName": BUNDLE, "versionCode": 1000000, "versionName": "1.0.0"
            }, "module": {"name": "entry"}}),
            "pack.info": encoded(self.pack),
            "libs/arm64-v8a/libqfli_py.so": b"native-runtime-fixture",
            "libs/arm64-v8a/libflutter.so": b"flutter-runtime-fixture",
            "libs/arm64-v8a/libapp.so": b"application-fixture",
            "resources/rawfile/flutter_assets/asset.txt": b"resource-original\n",
        }
        self.hap.write_bytes(zip_bytes(self.payload))
        self.write_app()

    def write_app(self, payload=None, pack=None, extra=None):
        members = {
            "pack.info": encoded(self.pack if pack is None else pack),
            # Different compression/order must not hide changed file bytes, nor
            # reject identical payloads just because ZIP metadata was rewritten.
            "entry-default.hap": zip_bytes(dict(reversed(list(
                (self.payload if payload is None else payload).items()
            ))), zipfile.ZIP_DEFLATED),
        }
        members.update(extra or {})
        self.app.write_bytes(zip_bytes(members))

    def inspect(self):
        return inspect_app(self.app, self.hap, BUNDLE)

    def test_identical_payload_with_different_zip_encoding_passes(self):
        facts = self.inspect()
        self.assertEqual(facts["app_bundle"], BUNDLE)
        self.assertEqual(facts["app_embedded_hap"], "entry-default.hap")
        self.assertEqual(facts["app_hap_payload_entries"], len(self.payload) - 1)
        self.assertEqual(facts["app_standalone_hap_sha256"], hashlib.sha256(self.hap.read_bytes()).hexdigest())
        self.assertEqual(facts["app_sha256"], hashlib.sha256(self.app.read_bytes()).hexdigest())

    def test_documented_pack_info_replacement_passes(self):
        pack = copy.deepcopy(self.pack)
        pack["packages"] = [{"name": "entry-default", "moduleType": "entry"}]
        payload = dict(self.payload, **{"pack.info": encoded(pack)})
        self.write_app(payload=payload, pack=pack)
        self.assertIn("identical", self.inspect()["app_hap_payload"])

    def test_changed_missing_or_added_payload_fails(self):
        for name in ("module.json", "libs/arm64-v8a/libqfli_py.so",
                     "libs/arm64-v8a/libflutter.so", "libs/arm64-v8a/libapp.so",
                     "resources/rawfile/flutter_assets/asset.txt", "pack.info"):
            with self.subTest(name=name):
                payload = dict(self.payload)
                payload.pop(name)
                self.write_app(payload=payload)
                with self.assertRaises(ValueError):
                    self.inspect()
        for name in ("libs/arm64-v8a/libqfli_py.so", "resources/rawfile/flutter_assets/asset.txt", "extra.txt"):
            with self.subTest(name=name):
                self.write_app(payload=dict(self.payload, **{name: b"changed"}))
                with self.assertRaisesRegex(ValueError, "payload differs"):
                    self.inspect()

    def test_pack_info_bundle_and_version_must_match(self):
        for field, value in (("bundleName", "wrong.bundle"), ("version", {"code": 2, "name": "2.0"})):
            with self.subTest(field=field):
                pack = copy.deepcopy(self.pack)
                pack["summary"]["app"][field] = value
                self.write_app(pack=pack)
                with self.assertRaises(ValueError):
                    self.inspect()

    def test_embedded_metadata_must_equal_app_metadata(self):
        pack = copy.deepcopy(self.pack)
        pack["packages"] = [{"name": "different"}]
        self.write_app(payload=dict(self.payload, **{"pack.info": encoded(pack)}))
        with self.assertRaisesRegex(ValueError, "pack.info differs"):
            self.inspect()

    def test_embedded_bundle_must_match(self):
        module = json.loads(self.payload["module.json"])
        module["app"]["bundleName"] = "wrong.bundle"
        self.write_app(payload=dict(self.payload, **{"module.json": encoded(module)}))
        with self.assertRaisesRegex(ValueError, "bundle name"):
            self.inspect()

    def test_app_requires_nonempty_pack_info_and_exactly_one_hap(self):
        for members in ({}, {"pack.info": b"{}"},
                        {"pack.info": b"", "entry.hap": self.hap.read_bytes()},
                        {"pack.info": encoded(self.pack), "entry.hap": b""}):
            with self.subTest(members=list(members)):
                self.app.write_bytes(zip_bytes(members))
                with self.assertRaises(ValueError):
                    self.inspect()
        for extra in ({"second.hap": self.hap.read_bytes()}, {"shared.hsp": b"extra"}):
            with self.subTest(extra=list(extra)):
                self.write_app(extra=extra)
                with self.assertRaisesRegex(ValueError, "exactly one HAP"):
                    self.inspect()

    def test_invalid_zip_or_json_fails(self):
        for content in (b"", b"not a ZIP"):
            with self.subTest(content=content):
                self.app.write_bytes(content)
                with self.assertRaises((ValueError, zipfile.BadZipFile)):
                    self.inspect()
        for value in (b"{", b"[]", b"null"):
            with self.subTest(value=value):
                self.write_app(extra={"pack.info": value})
                with self.assertRaises(ValueError):
                    self.inspect()
        self.write_app(extra={"entry-default.hap": b"not a ZIP"})
        with self.assertRaises(zipfile.BadZipFile):
            self.inspect()

    def test_duplicate_and_unsafe_zip_members_fail(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            with zipfile.ZipFile(self.app, "a") as archive:
                archive.writestr("pack.info", encoded(self.pack))
        with self.assertRaisesRegex(ValueError, "duplicate ZIP entry"):
            self.inspect()
        self.write_app(extra={"../escape": b"bad"})
        with self.assertRaisesRegex(ValueError, "unsafe ZIP entry"):
            self.inspect()

    def test_corrupt_embedded_hap_crc_fails(self):
        damaged = zip_bytes(self.payload).replace(b"resource-original", b"resource-modified", 1)
        self.write_app(extra={"entry-default.hap": damaged})
        with self.assertRaisesRegex(ValueError, "CRC"):
            self.inspect()

    def test_cli_writes_success_report_and_returns_failure_without_one(self):
        arguments = [str(self.app), str(self.hap), BUNDLE, "--report", str(self.report)]
        with redirect_stdout(io.StringIO()):
            self.assertEqual(main(arguments), 0)
        self.assertIn(f"app_bundle={BUNDLE}", self.report.read_text(encoding="utf-8"))
        self.app.write_bytes(b"bad")
        failed_report = self.root / "failed.txt"
        arguments[-1] = str(failed_report)
        errors = io.StringIO()
        with redirect_stderr(errors), redirect_stdout(io.StringIO()):
            self.assertEqual(main(arguments), 1)
        self.assertIn("APP inspection failed", errors.getvalue())
        self.assertFalse(failed_report.exists())


if __name__ == "__main__":
    unittest.main()
