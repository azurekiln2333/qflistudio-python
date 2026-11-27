"""Hosted-only negative regression checks; no compiler, SDK or network required."""

import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import native_handoff as handoff


class NativeHandoffTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.library = self.root / "libqfli_py.so"
        self.write_elf(183)
        self.evidence = self.root / "native-build-evidence.json"
        self.metadata = {"schemaVersion": 1, "repository": "owner/app", "commit": "a" * 40,
                         "tree": "b" * 40, "runId": "12", "runAttempt": "1",
                         "abi": "arm64-v8a", "microPythonGitlink": "160000 commit " + "c" * 40 +
                         "\tnative/third_party/micropython"}
        self.addCleanup(patch.stopall)
        patch.object(handoff, "context", return_value=self.metadata.copy()).start()
        self.producer = patch.object(handoff, "verify_producer").start()
        self.write_members()
        self.complete_output()

    def write_elf(self, machine):
        header = bytearray(64)
        header[:7] = b"\x7fELF\x02\x01\x01"
        header[16:18] = (3).to_bytes(2, "little")
        header[18:20] = machine.to_bytes(2, "little")
        self.library.write_bytes(header + b"fixture")

    def write_members(self):
        for name, content in {
            "sdk-package.json": b"{}\n",
            "dependencies.txt": b"No unexpected dependencies.\n",
            "BUILD_INFO.txt": b"target=OpenHarmony arm64-v8a\n",
            "LICENSE": b"GPL\n",
            "LICENSE-MicroPython": b"MIT\n",
        }.items():
            (self.root / name).write_bytes(content)

    def complete_output(self):
        self.evidence.write_text(json.dumps({
            "schemaVersion": 2, "kind": "completed-python-native-build", "abi": "arm64-v8a",
            "buildType": "Release", "buildExitCode": 0, "dependencyCheckExitCode": 0,
            "output": handoff.digest(self.library),
        }), encoding="utf-8")
        self.checksum()

    def checksum(self):
        paths = sorted(p for p in self.root.iterdir() if p.name != "SHA256SUMS")
        (self.root / "SHA256SUMS").write_text("".join(
            f"{handoff.digest(p)['sha256']}  {p.name}\n" for p in paths
        ), encoding="utf-8")

    def run_handoff(self, command, abi="arm64-v8a"):
        with patch("sys.argv", ["native_handoff.py", command, str(self.root), abi]):
            handoff.main()

    def test_capture_verify_and_repeat(self):
        self.run_handoff("capture")
        self.run_handoff("capture")
        self.run_handoff("verify")
        self.assertEqual(self.producer.call_count, 2)
        recorded = json.loads((self.root / "SOURCE_HANDOFF.json").read_text())
        self.assertEqual(recorded, {
            **self.metadata, "library": handoff.digest(self.library),
            "provenance": handoff.digest(self.evidence),
        })

    def test_x86_64_round_trip(self):
        self.write_elf(62)
        evidence = json.loads(self.evidence.read_text())
        evidence.update(abi="x86_64", output=handoff.digest(self.library))
        self.evidence.write_text(json.dumps(evidence), encoding="utf-8")
        self.checksum()
        with patch.object(handoff, "context", return_value={**self.metadata, "abi": "x86_64"}):
            self.run_handoff("capture", "x86_64")
            self.run_handoff("verify", "x86_64")

    def test_producer_failure_prevents_handoff(self):
        self.producer.side_effect = subprocess.CalledProcessError(1, ["fixture"])
        with self.assertRaises(subprocess.CalledProcessError):
            self.run_handoff("capture")
        self.assertFalse((self.root / "SOURCE_HANDOFF.json").exists())

    def test_consumer_does_not_require_producer_sdk(self):
        self.run_handoff("capture")
        self.producer.reset_mock()
        self.producer.side_effect = AssertionError("Consumer must not rerun SDK closure")
        self.run_handoff("verify")
        self.producer.assert_not_called()

    def test_metadata_mismatch_rejected(self):
        self.run_handoff("capture")
        for key in ("schemaVersion", "repository", "commit", "tree", "runId", "runAttempt",
                    "abi", "microPythonGitlink"):
            with self.subTest(key=key):
                changed = copy.deepcopy(self.metadata)
                changed[key] = "different"
                with patch.object(handoff, "context", return_value=changed):
                    with self.assertRaisesRegex(ValueError, "does not match"):
                        self.run_handoff("verify")

    def test_checksum_tamper_rejected(self):
        self.run_handoff("capture")
        (self.root / "SOURCE_HANDOFF.json").write_text("{}", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Checksum mismatch"):
            self.run_handoff("verify")

    def test_tampered_handoff_rejected_with_updated_checksums(self):
        self.run_handoff("capture")
        path = self.root / "SOURCE_HANDOFF.json"
        original = json.loads(path.read_text())
        for value in ([original], {**original, "commit": "d" * 40},
                      {**original, "schemaVersion": True}):
            with self.subTest(value=value):
                path.write_text(json.dumps(value), encoding="utf-8")
                self.checksum()
                with self.assertRaisesRegex(ValueError, "does not match"):
                    self.run_handoff("verify")

    def test_source_handoff_requires_same_attempt(self):
        self.run_handoff("capture")
        changed = copy.deepcopy(self.metadata)
        changed["runAttempt"] = "2"
        with patch.object(handoff, "context", return_value=changed):
            with self.assertRaisesRegex(ValueError, "does not match"):
                self.run_handoff("verify")

    def test_unexpected_member_rejected(self):
        self.run_handoff("capture")
        (self.root / "unexpected.txt").write_bytes(b"not allowed")
        with self.assertRaisesRegex(ValueError, "member set"):
            self.run_handoff("verify")

    def test_wrong_elf_rejected_even_with_matching_digests(self):
        self.write_elf(62)
        self.complete_output()
        with self.assertRaisesRegex(ValueError, "ABI mismatch"):
            self.run_handoff("capture")

    def test_failed_build_rejected(self):
        evidence = json.loads(self.evidence.read_text())
        evidence["buildExitCode"] = 1
        self.evidence.write_text(json.dumps(evidence), encoding="utf-8")
        self.checksum()
        with self.assertRaisesRegex(ValueError, "completed build output"):
            self.run_handoff("capture")

    def test_incomplete_or_malformed_evidence_rejected(self):
        original = json.loads(self.evidence.read_text())
        for key, value in (("schemaVersion", 1), ("kind", "pending-python-native-build"),
                           ("buildType", "Debug"), ("abi", "x86_64"),
                           ("dependencyCheckExitCode", 1), ("buildExitCode", False),
                           ("output", {"sha256": "0" * 64, "bytes": 71})):
            with self.subTest(key=key, value=value):
                self.evidence.write_text(json.dumps({**original, key: value}), encoding="utf-8")
                self.checksum()
                with self.assertRaisesRegex(ValueError, "completed build output"):
                    self.run_handoff("capture")
        self.evidence.write_text("[]", encoding="utf-8")
        self.checksum()
        with self.assertRaisesRegex(ValueError, "completed build output"):
            self.run_handoff("capture")

    def test_truncated_or_nonshared_elf_rejected(self):
        original = self.library.read_bytes()
        for data in (original[:20], original[:16] + b"\x02\x00" + original[18:]):
            with self.subTest(data=data):
                self.library.write_bytes(data)
                self.complete_output()
                with self.assertRaisesRegex(ValueError, "ABI mismatch"):
                    self.run_handoff("capture")

    def test_missing_member_rejected(self):
        (self.root / "sdk-package.json").unlink()
        self.checksum()
        with self.assertRaisesRegex(ValueError, "member set"):
            self.run_handoff("capture")

    def test_directory_member_rejected(self):
        target = self.root / "dependencies.txt"
        target.unlink()
        target.mkdir()
        with self.assertRaisesRegex(ValueError, "regular root files"):
            self.run_handoff("capture")

    def test_symlink_member_rejected(self):
        # Use a metadata double so this case also runs without Windows symlink
        # privileges. No actual filesystem redirection is needed for this guard.
        original = Path.is_symlink
        with patch.object(Path, "is_symlink", lambda path: path.name == "dependencies.txt" or original(path)):
            with self.assertRaisesRegex(ValueError, "regular root files"):
                self.run_handoff("capture")

    def test_unlisted_member_checksum_rejected(self):
        checksum = self.root / "SHA256SUMS"
        text = checksum.read_text()
        checksum.write_text("\n".join(line for line in text.splitlines()
                                      if not line.endswith("  BUILD_INFO.txt")) + "\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "complete artifact"):
            self.run_handoff("capture")

    def test_invalid_checksum_rejected(self):
        checksum = self.root / "SHA256SUMS"
        original = checksum.read_text()
        for text in ("not a checksum\n", original + original.splitlines()[0] + "\n",
                     "0" * 64 + "  ../outside\n", original.replace("BUILD_INFO.txt", "./BUILD_INFO.txt")):
            with self.subTest(text=text):
                checksum.write_text(text, encoding="utf-8")
                with self.assertRaises(ValueError):
                    self.run_handoff("capture")


class NativeContextTest(unittest.TestCase):
    def setUp(self):
        self.environment = {
            "GITHUB_ACTIONS": "true", "RUNNER_ENVIRONMENT": "github-hosted",
            "GITHUB_SHA": "a" * 40, "GITHUB_REPOSITORY": "owner/app",
            "GITHUB_RUN_ID": "12", "GITHUB_RUN_ATTEMPT": "1",
        }
        self.calls = {
            ("rev-parse", "HEAD"): "a" * 40,
            ("rev-parse", "HEAD^{tree}"): "b" * 40,
            ("ls-tree", "HEAD", "native/third_party/micropython"):
                "160000 commit " + "c" * 40 + "\tnative/third_party/micropython",
            ("status", "--porcelain=v1", "--untracked-files=all", "--", *handoff.SOURCE_PATHS): "",
        }
        environment = patch.dict(os.environ, self.environment, clear=True)
        git = patch.object(handoff, "git", side_effect=lambda *args: self.calls[args])
        environment.start()
        git.start()
        self.addCleanup(environment.stop)
        self.addCleanup(git.stop)

    def test_context_records_checkout_and_run(self):
        context = handoff.context("arm64-v8a")
        self.assertEqual(context["commit"], self.environment["GITHUB_SHA"])
        self.assertEqual(context["tree"], "b" * 40)
        self.assertEqual(context["runId"], "12")
        self.assertEqual(context["runAttempt"], "1")

    def test_checkout_mismatch_rejected(self):
        self.calls[("rev-parse", "HEAD")] = "d" * 40
        with self.assertRaisesRegex(ValueError, "HEAD does not match"):
            handoff.context("arm64-v8a")

    def test_nonhosted_execution_rejected(self):
        for key, value in (("GITHUB_ACTIONS", "false"), ("RUNNER_ENVIRONMENT", "self-hosted")):
            with self.subTest(key=key), patch.dict(os.environ, {key: value}):
                with self.assertRaisesRegex(ValueError, "GitHub-hosted runner"):
                    handoff.context("arm64-v8a")

    def test_dirty_authored_inputs_rejected(self):
        status = ("status", "--porcelain=v1", "--untracked-files=all", "--", *handoff.SOURCE_PATHS)
        self.calls[status] = " M native/src/qfli_py_bridge.c"
        with self.assertRaisesRegex(ValueError, "Authored native inputs differ"):
            handoff.context("arm64-v8a")

    def test_missing_or_invalid_run_identity_rejected(self):
        for key, value in (("GITHUB_REPOSITORY", ""), ("GITHUB_RUN_ID", ""),
                           ("GITHUB_RUN_ATTEMPT", "0")):
            with self.subTest(key=key), patch.dict(os.environ, {key: value}):
                with self.assertRaisesRegex(ValueError, "source/run identity"):
                    handoff.context("arm64-v8a")

    def test_missing_gitlink_rejected(self):
        self.calls[("ls-tree", "HEAD", "native/third_party/micropython")] = ""
        with self.assertRaisesRegex(ValueError, "source/run identity"):
            handoff.context("arm64-v8a")


class NativeProducerTest(unittest.TestCase):
    def test_full_provenance_verifier_is_bounded_and_failure_propagates(self):
        evidence = Path("/fixture/native-build-evidence.json")
        library = Path("/fixture/libqfli_py.so")
        with patch.object(handoff.subprocess, "run") as run:
            handoff.verify_producer(evidence, library)
            run.assert_called_once_with(
                [handoff.sys.executable, str(handoff.REPO_ROOT / "tool/python_native_provenance.py"),
                 "verify", "--manifest", str(evidence), "--library", str(library)],
                cwd=handoff.REPO_ROOT, check=True, timeout=300,
            )
            run.side_effect = subprocess.TimeoutExpired("fixture", 300)
            with self.assertRaises(subprocess.TimeoutExpired):
                handoff.verify_producer(evidence, library)


if __name__ == "__main__":
    unittest.main()
