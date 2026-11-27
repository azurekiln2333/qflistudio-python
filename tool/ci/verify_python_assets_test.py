"""Hosted regressions for raw asset identity before SDK/package setup."""

from contextlib import redirect_stderr, redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from verify_python_assets import main, verify_assets


class VerifyPythonAssetsTest(unittest.TestCase):
    def make_assets(self, content: bytes = b"print('ok')\n") -> tuple[tempfile.TemporaryDirectory, Path]:
        temporary = tempfile.TemporaryDirectory()
        root = Path(temporary.name)
        (root / "base64.py").write_bytes(content)
        digest = hashlib.sha256(content).hexdigest()
        (root / "manifest.json").write_text(
            json.dumps({"formatVersion": 1, "bundleVersion": "v1", "files": [
                {"path": "base64.py", "sha256": digest}
            ]}),
            encoding="utf-8",
        )
        return temporary, root

    def test_lf_asset_passes(self):
        temporary, root = self.make_assets()
        self.addCleanup(temporary.cleanup)
        self.assertEqual(verify_assets(root)[0]["lone_lf"], 1)

    def test_crlf_asset_fails_raw_digest(self):
        temporary, root = self.make_assets()
        self.addCleanup(temporary.cleanup)
        original = (root / "base64.py").read_bytes()
        converted = original.replace(b"\n", b"\r\n")
        (root / "base64.py").write_bytes(converted)
        output = io.StringIO()
        with redirect_stdout(output), self.assertRaisesRegex(ValueError, "digest mismatch"):
            verify_assets(root)
        report = json.loads(output.getvalue())
        self.assertEqual(report["expected"], hashlib.sha256(original).hexdigest())
        self.assertEqual(report["actual"], hashlib.sha256(converted).hexdigest())
        self.assertEqual(report["crlf"], 1)
        self.assertEqual(report["lone_lf"], 0)
        self.assertEqual(report["bytes"], len(converted))
        self.assertEqual((root / "base64.py").read_bytes(), converted)

    def test_modified_asset_fails(self):
        temporary, root = self.make_assets()
        self.addCleanup(temporary.cleanup)
        (root / "base64.py").write_bytes(b"print('changed')\n")
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            verify_assets(root)

    def test_missing_asset_fails(self):
        temporary, root = self.make_assets()
        self.addCleanup(temporary.cleanup)
        (root / "base64.py").unlink()
        with self.assertRaisesRegex(ValueError, "missing asset"):
            verify_assets(root)

    def test_unlisted_python_asset_fails(self):
        temporary, root = self.make_assets()
        self.addCleanup(temporary.cleanup)
        (root / "extra.py").write_bytes(b"pass\n")
        with self.assertRaisesRegex(ValueError, "unlisted Python assets"):
            verify_assets(root)

    def test_reports_later_assets_after_first_failure(self):
        temporary, root = self.make_assets()
        self.addCleanup(temporary.cleanup)
        manifest = json.loads((root / "manifest.json").read_text())
        payload = b"pass\n"
        manifest["files"].append({"path": "later.py", "sha256": hashlib.sha256(payload).hexdigest()})
        (root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        (root / "later.py").write_bytes(payload)
        (root / "base64.py").write_bytes(b"changed\n")
        output = io.StringIO()
        with redirect_stdout(output), self.assertRaisesRegex(ValueError, "digest mismatch"):
            verify_assets(root)
        reports = [json.loads(line) for line in output.getvalue().splitlines()]
        self.assertEqual([report["path"] for report in reports], ["base64.py", "later.py"])
        self.assertNotIn("error", reports[1])

    def test_link_to_matching_asset_is_rejected(self):
        temporary, root = self.make_assets()
        self.addCleanup(temporary.cleanup)
        path = root / "base64.py"
        target = root / "original.txt"
        path.rename(target)
        try:
            path.symlink_to(target)
        except OSError as error:
            self.skipTest(f"host does not permit symlink fixture: {error}")
        with self.assertRaisesRegex(ValueError, "linked asset"):
            verify_assets(root)

    def test_linked_parent_is_rejected(self):
        temporary, root = self.make_assets()
        self.addCleanup(temporary.cleanup)
        target = root / "original"
        target.mkdir()
        (root / "base64.py").rename(target / "base64.py")
        manifest = json.loads((root / "manifest.json").read_text())
        manifest["files"][0]["path"] = "linked/base64.py"
        (root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        try:
            (root / "linked").symlink_to(target, target_is_directory=True)
        except OSError as error:
            self.skipTest(f"host does not permit directory link fixture: {error}")
        with self.assertRaisesRegex(ValueError, "linked asset or parent directory"):
            verify_assets(root)

    def test_unsafe_asset_paths_are_rejected(self):
        temporary, root = self.make_assets()
        self.addCleanup(temporary.cleanup)
        manifest = json.loads((root / "manifest.json").read_text())
        for relative in ("../escape.py", "/absolute.py", "C:/drive.py", "dir\\file.py"):
            with self.subTest(relative=relative):
                manifest["files"][0]["path"] = relative
                (root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "unsafe asset path"):
                    verify_assets(root)

    def test_cli_returns_failure_for_corrupt_bytes(self):
        temporary, root = self.make_assets()
        self.addCleanup(temporary.cleanup)
        (root / "base64.py").write_bytes(b"wrong\n")
        output, errors = io.StringIO(), io.StringIO()
        with redirect_stdout(output), redirect_stderr(errors):
            status = main([str(root)])
        self.assertEqual(status, 1)
        self.assertIn("digest mismatch", errors.getvalue())
        self.assertNotIn("verification passed", output.getvalue())


if __name__ == "__main__":
    unittest.main()
