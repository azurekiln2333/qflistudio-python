#!/usr/bin/env python3
"""Hosted fixture tests for the immutable Core OHOS receiver source check."""

from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import stat
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import verify_core_receiver as receiver  # noqa: E402

APP_ROOT = Path(__file__).resolve().parents[2]
FIXTURE_ROOT = Path("interop/shared/core/ohos/receiver/v1")
EXPECTED_FILES = (*receiver.SOURCE_FILES, receiver.MANIFEST_NAME, receiver.DIGEST_NAME)
PINNED_SOURCE = "capability_codec.ets"


def snapshot(root: Path) -> dict[str, bytes]:
    """Read regular-file bytes only; directories are asserted by callers."""
    return {path.name: path.read_bytes() for path in root.iterdir() if path.is_file()}


class CoreReceiverVerificationTest(unittest.TestCase):
    def make_fixture(self) -> Path:
        temporary = tempfile.TemporaryDirectory(prefix="qfli-core-receiver-")
        self.addCleanup(temporary.cleanup)
        base = Path(temporary.name)
        root = base / "v1"
        shutil.copytree(APP_ROOT / FIXTURE_ROOT, root)
        # Fixtures must be writable copies; the repository source stays untouched.
        for path in root.iterdir():
            os.chmod(path, stat.S_IWRITE | stat.S_IREAD)
        return root

    def make_link(self, target: Path, link: Path, directory: bool = False) -> None:
        try:
            os.symlink(target, link, target_is_directory=directory)
        except PermissionError as error:
            if sys.platform != "win32":
                self.fail(f"Linux/Unix hosts must permit link fixtures: {error}")
            self.skipTest(f"Windows host lacks symlink privilege: {error}")
        except (OSError, NotImplementedError) as error:
            self.fail(f"link fixture could not be created on {sys.platform}: {error}")

    def assert_rejected(self, root: Path, pattern: str, before: dict[str, bytes]) -> None:
        with self.assertRaisesRegex(receiver.VerificationError, pattern):
            receiver.verify(root)
        self.assert_unchanged(root, before)

    def assert_unchanged(self, root: Path, before: dict[str, bytes]) -> None:
        """Compare regular-file bytes only; asserted extras are checked separately."""
        self.assertEqual(snapshot(root), before, "verification must not modify fixture bytes")

    # --- accepted source -------------------------------------------------

    def test_pinned_fixture_returns_exact_summary(self):
        root = self.make_fixture()
        before = snapshot(root)
        self.assertEqual(receiver.verify(root), {
            "sourceRevision": receiver.SOURCE_REVISION,
            "sourcePath": receiver.SOURCE_PATH,
            "fileCount": len(receiver.SOURCE_FILES),
            "manifestSha256": receiver.MANIFEST_SHA256,
        })
        self.assertEqual(snapshot(root), before)

    def test_repository_root_passes_with_default_root(self):
        summary = receiver.verify(APP_ROOT / FIXTURE_ROOT)
        self.assertEqual(summary["fileCount"], 10)
        self.assertEqual(summary["manifestSha256"], receiver.MANIFEST_SHA256)

    def test_relative_root_is_resolved_against_working_directory(self):
        root = self.make_fixture()
        previous = Path.cwd()
        os.chdir(root.parent)
        self.addCleanup(os.chdir, previous)
        self.assertEqual(receiver.verify(Path("v1"))["fileCount"], 10)

    # --- source drift ----------------------------------------------------

    def test_missing_source_file_rejected(self):
        root = self.make_fixture()
        before = snapshot(root)
        (root / PINNED_SOURCE).unlink()
        before.pop(PINNED_SOURCE)
        self.assert_rejected(root, r"missing required files: capability_codec\.ets", before)

    def test_extra_source_file_rejected(self):
        root = self.make_fixture()
        before = snapshot(root)
        (root / "extra.ets").write_bytes(b"// injected\n")
        before["extra.ets"] = b"// injected\n"
        self.assert_rejected(root, r"unexpected files: extra\.ets", before)

    def test_modified_source_rejected(self):
        # +2 bytes trips the per-file read cap before any length/hash comparison.
        root = self.make_fixture()
        original = (root / PINNED_SOURCE).read_bytes()
        changed = b"\r\n" + original
        self.assertEqual(len(changed), len(original) + 2)
        (root / PINNED_SOURCE).write_bytes(changed)
        self.assert_rejected(root, f"file exceeds expected size: {PINNED_SOURCE}", snapshot(root))

    def test_truncated_source_rejected(self):
        root = self.make_fixture()
        original = (root / PINNED_SOURCE).read_bytes()
        (root / PINNED_SOURCE).write_bytes(original[:-1])
        self.assert_rejected(root, f"source byte length mismatch: {PINNED_SOURCE}", snapshot(root))

    def test_same_length_modified_source_rejected(self):
        root = self.make_fixture()
        original = (root / PINNED_SOURCE).read_bytes()
        changed = bytes([original[0] ^ 0x20]) + original[1:]
        self.assertEqual(len(changed), len(original))
        self.assertNotEqual(changed, original)
        (root / PINNED_SOURCE).write_bytes(changed)
        self.assert_rejected(root, f"source SHA-256 mismatch: {PINNED_SOURCE}", snapshot(root))

    def test_crlf_source_rejected(self):
        # CRLF conversion adds one byte per LF, so the read cap rejects it first.
        root = self.make_fixture()
        original = (root / PINNED_SOURCE).read_bytes()
        self.assertIn(b"\n", original)
        converted = original.replace(b"\n", b"\r\n")
        self.assertGreater(len(converted), len(original))
        (root / PINNED_SOURCE).write_bytes(converted)
        self.assert_rejected(root, f"file exceeds expected size: {PINNED_SOURCE}", snapshot(root))

    def test_crlf_source_of_same_length_rejected(self):
        # Expand CRLF for the leading lines and trim the trailing filler line back to
        # the pinned length, so the file fails on bytes instead of the read cap.
        root = self.make_fixture()
        name = "index.ets"
        original = (root / name).read_bytes()
        length = len(original)
        self.assertNotIn(b"\r", original, "pinned source must keep LF line endings")
        self.assertTrue(original.endswith(b"\n"), "need a trailing filler line")
        lines = original.split(b"\n")[:-1]
        first, rest = lines[0], lines[1:]
        filler = b"\n".join(rest) + b"\n"
        head = first + b"\r\n"
        self.assertIn(b"\r\n", head)
        converted = head + filler[: length - len(head)]
        self.assertEqual(len(converted), length)
        self.assertNotEqual(converted, original)
        (root / name).write_bytes(converted)
        self.assert_rejected(root, f"source SHA-256 mismatch: {name}", snapshot(root))

    # --- digest metadata -------------------------------------------------

    def test_missing_digest_file_rejected(self):
        root = self.make_fixture()
        before = snapshot(root)
        (root / receiver.DIGEST_NAME).unlink()
        before.pop(receiver.DIGEST_NAME)
        self.assert_rejected(root, r"missing required files: CORE-SOURCE\.sha256", before)

    def test_invalid_digest_file_rejected(self):
        root = self.make_fixture()
        (root / receiver.DIGEST_NAME).write_bytes(b"0" * 64 + b"\n")
        self.assert_rejected(root, r"CORE-SOURCE\.sha256 does not match", snapshot(root))

    def test_crlf_digest_file_rejected(self):
        root = self.make_fixture()
        self.assertEqual(
            (root / receiver.DIGEST_NAME).read_bytes(),
            receiver.MANIFEST_SHA256.encode("ascii") + b"\n",
        )
        (root / receiver.DIGEST_NAME).write_bytes(
            receiver.MANIFEST_SHA256.encode("ascii") + b"\r\n"
        )
        # The digest file caps reads at 65 bytes, so CRLF (66 bytes) trips the cap first.
        self.assert_rejected(
            root, "file exceeds expected size: " + receiver.DIGEST_NAME, snapshot(root)
        )

    def test_digest_file_longer_than_cap_rejected(self):
        # A digest that exceeds the read cap never reaches the byte comparison.
        root = self.make_fixture()
        (root / receiver.DIGEST_NAME).write_bytes(b"0" * 66)
        self.assert_rejected(
            root, "file exceeds expected size: " + receiver.DIGEST_NAME, snapshot(root)
        )

    def test_missing_digest_terminator_rejected(self):
        root = self.make_fixture()
        (root / receiver.DIGEST_NAME).write_bytes(receiver.MANIFEST_SHA256.encode("ascii"))
        self.assert_rejected(root, r"CORE-SOURCE\.sha256 does not match", snapshot(root))

    def test_modified_manifest_rejected(self):
        root = self.make_fixture()
        manifest = root / receiver.MANIFEST_NAME
        raw = manifest.read_bytes()
        original = (root / PINNED_SOURCE).read_bytes()
        changed = b"//" + original
        document = json.loads(raw.decode("utf-8"))
        for record in document["files"]:
            if record["path"] == PINNED_SOURCE:
                record["length"] = len(changed)
                record["sha256"] = hashlib.sha256(changed).hexdigest()
        tampered = json.dumps(document, sort_keys=True, separators=(",", ":")).encode("utf-8")
        self.assertNotEqual(hashlib.sha256(tampered).hexdigest(), receiver.MANIFEST_SHA256)
        manifest.write_bytes(tampered)
        (root / PINNED_SOURCE).write_bytes(changed)
        self.assert_rejected(root, r"manifest raw bytes do not match", snapshot(root))

    def test_altered_manifest_with_recomputed_digest_still_rejected(self):
        root = self.make_fixture()
        manifest = root / receiver.MANIFEST_NAME
        original = (root / PINNED_SOURCE).read_bytes()
        changed = b"//" + original
        document = json.loads(manifest.read_bytes().decode("utf-8"))
        for record in document["files"]:
            if record["path"] == PINNED_SOURCE:
                record["length"] = len(changed)
                record["sha256"] = hashlib.sha256(changed).hexdigest()
        tampered = json.dumps(document, sort_keys=True, separators=(",", ":")).encode("utf-8")
        manifest.write_bytes(tampered)
        (root / PINNED_SOURCE).write_bytes(changed)
        (root / receiver.DIGEST_NAME).write_bytes(
            hashlib.sha256(tampered).hexdigest().encode("ascii") + b"\n"
        )
        # Both metadata files agree with each other and the total length is unchanged
        # (10608 -> 10610 keeps the same digit count, digests stay 64 hex chars).
        # Only the independent in-code pin can reject this pair.
        self.assertEqual(len(tampered), receiver.MANIFEST_LENGTH)
        self.assertEqual(
            (root / receiver.DIGEST_NAME).read_bytes(),
            hashlib.sha256(tampered).hexdigest().encode("ascii") + b"\n",
        )
        self.assertNotEqual(hashlib.sha256(tampered).hexdigest(), receiver.MANIFEST_SHA256)
        self.assert_rejected(root, r"manifest raw bytes do not match", snapshot(root))

    def test_altered_manifest_keeping_length_rejected(self):
        root = self.make_fixture()
        manifest = root / receiver.MANIFEST_NAME
        raw = manifest.read_bytes()
        original = (root / PINNED_SOURCE).read_bytes()
        changed = bytes([original[0] ^ 0x20]) + original[1:]
        # Keep the manifest byte-identical in length and swap only the digest hex digits.
        pinned = next(
            record for record in json.loads(raw.decode("utf-8"))["files"]
            if record["path"] == PINNED_SOURCE
        )
        replacement = hashlib.sha256(changed).hexdigest().encode("ascii")
        offset = raw.index(pinned["sha256"].encode("ascii"))
        mutated = raw[:offset] + replacement + raw[offset + 64:]
        self.assertEqual(len(mutated), len(raw))
        manifest.write_bytes(mutated)
        (root / PINNED_SOURCE).write_bytes(changed)
        self.assert_rejected(root, r"manifest raw bytes do not match", snapshot(root))

    # --- directory safety ------------------------------------------------

    def test_extra_directory_rejected(self):
        root = self.make_fixture()
        before = snapshot(root)
        nested = root / "nested"
        nested.mkdir()
        # snapshot() reads regular files only, so directory bytes never raise.
        self.assert_rejected(root, r"entry is not a regular file: nested", before)
        self.assertTrue(nested.is_dir(), "verification must not remove extra directories")
        self.assertEqual(list(nested.iterdir()), [])

    def test_linked_source_file_rejected(self):
        root = self.make_fixture()
        outside = root.parent / "outside.ets"
        shutil.copyfile(root / PINNED_SOURCE, outside)
        (root / PINNED_SOURCE).unlink()
        self.make_link(outside, root / PINNED_SOURCE)
        with self.assertRaisesRegex(receiver.VerificationError, r"linked or reparse entry"):
            receiver.verify(root)
        self.assertTrue((root / PINNED_SOURCE).is_symlink())
        self.assertEqual(outside.read_bytes(), (APP_ROOT / FIXTURE_ROOT / PINNED_SOURCE).read_bytes())

    def test_linked_root_rejected(self):
        root = self.make_fixture()
        link = root.parent / "linked-root"
        self.make_link(root, link, directory=True)
        with self.assertRaisesRegex(receiver.VerificationError, r"symlink/reparse point"):
            receiver.verify(link)

    def test_linked_parent_rejected(self):
        root = self.make_fixture()
        anchor = root.parent
        self.make_link(anchor, anchor / "shortcut", directory=True)
        with self.assertRaisesRegex(receiver.VerificationError, r"symlink/reparse point"):
            receiver.verify(anchor / "shortcut" / "v1")

    def test_parent_traversal_root_rejected(self):
        with self.assertRaisesRegex(receiver.VerificationError, r"parent traversal"):
            receiver.verify(Path("interop/../v1"))

    def test_missing_root_rejected(self):
        root = self.make_fixture()
        missing = root / "absent"
        with self.assertRaisesRegex(receiver.VerificationError, r"cannot inspect"):
            receiver.verify(missing)

    # --- CLI -------------------------------------------------------------

    def test_cli_success_prints_sorted_summary(self):
        root = self.make_fixture()
        before = snapshot(root)
        output, errors = io.StringIO(), io.StringIO()
        with redirect_stdout(output), redirect_stderr(errors):
            status = receiver.main(["--root", str(root)])
        self.assertEqual(status, 0)
        self.assertEqual(errors.getvalue(), "")
        line = output.getvalue().rstrip("\n")
        self.assertEqual(line, json.dumps(json.loads(line), sort_keys=True, separators=(",", ":")))
        self.assertEqual(json.loads(line), receiver.verify(root))
        self.assertEqual(snapshot(root), before)

    def test_cli_drift_returns_one_without_success_stdout(self):
        root = self.make_fixture()
        unchanged = next(name for name in receiver.SOURCE_FILES if name != PINNED_SOURCE)
        payload = bytearray((root / unchanged).read_bytes())
        payload[0] ^= 0x20
        (root / unchanged).write_bytes(bytes(payload))
        before = snapshot(root)
        output, errors = io.StringIO(), io.StringIO()
        with redirect_stdout(output), redirect_stderr(errors):
            status = receiver.main(["--root", str(root)])
        self.assertEqual(status, 1)
        self.assertEqual(output.getvalue(), "")
        self.assertIn("Core receiver verification failed", errors.getvalue())
        self.assertIn(f"source SHA-256 mismatch: {unchanged}", errors.getvalue())
        self.assertNotIn("manifestSha256", errors.getvalue())
        self.assertEqual(snapshot(root), before)


if __name__ == "__main__":
    unittest.main()
