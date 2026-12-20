#!/usr/bin/env python3
"""Real-runtime driver/CLI regressions. Execute only on GitHub-hosted runners."""
import argparse
import ast
import contextlib
import copy
import ctypes
import errno
import hashlib
import json
import os
from pathlib import Path
import platform
import secrets
import select
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest

CONFIG = None
SHA = "0123456789abcdef" * 4
# The pinned pointer-width mp_int_t/default object representation A has 63 bits
# on both packaged 64-bit ABIs. persistentcode.c saves zero feature/native bits.
MPY_HEADER = b"M\x06\x00\x3f"


def closed_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate event key")
        result[key] = value
    return result


def escaped(value):
    """Full \\uXXXX spelling; JSON decoding must reproduce the exact text."""
    return "".join(r"\u%04x" % ord(char) for char in value)


def replace_field_value(encoded, key, raw_value):
    """Replace one top-level string field's value with raw bytes.

    The field is located by its key, so a replacement never depends on the
    spelling of the value it replaces.
    """
    prefix = ('"%s":"' % key).encode("utf-8")
    start = encoded.find(prefix)
    assert start != -1 and encoded.find(prefix, start + 1) == -1, key
    begin = start + len(prefix)
    end = begin
    while encoded[end:end + 1] != b'"':
        assert encoded[end:end + 1], ("unterminated", key)
        end += 1
    return encoded[:begin] + raw_value + encoded[end:]


def escaped_field(encoded, key, value):
    """Replace one string field with an escape-only spelling of `value`."""
    return replace_field_value(encoded, key, escaped(value).encode("utf-8"))


class ProtocolTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="qfli-protocol-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.project = self.root / "project"
        self.output = self.root / "output"
        self.session = self.root / "session"
        for path in (self.project, self.output, self.session):
            path.mkdir(mode=0o700)
            path.chmod(0o700)
        self.assets_root = self.root / "leased-assets"
        self.modules = self.assets_root / "stdlib"
        self.modules.mkdir(parents=True, mode=0o700)
        for source in CONFIG.assets.glob("*.py"):
            shutil.copyfile(source, self.modules / source.name)
        self.request_file = self.session / "request.json"
        self.env = os.environ.copy()
        self.env.pop("LD_PRELOAD", None)
        self.env["LD_LIBRARY_PATH"] = str(CONFIG.runtime.parent)
        self.env["QFLI_PYFLOW_ASSETS_ROOT"] = str(self.assets_root)
        self.lease = {
            "packageName": "com.azurekiln.qfli.pyflow.toolchain",
            "longVersionCode": "1",
            "abi": "arm64-v8a" if platform.machine() in ("aarch64", "arm64") else "x86_64",
            "manifestSha256": SHA,
        }
        self.request = {
            "protocol": "qfli-toolchain/1", "sessionId": secrets.token_hex(16),
            "action": "run", "language": "python", "projectRoot": str(self.project),
            "entry": "main.py", "outputDir": str(self.output),
            "assetsRoot": str(self.assets_root), "timeoutMs": 10000,
            "stdinPresent": True, "argv": [], "lease": self.lease,
        }
        self.source("print(42)\n")

    def source(self, text, name="main.py"):
        path = self.project / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8") if isinstance(text, str) else text)
        return path

    def save_request(self, request=None, raw=None):
        if request is None and raw is None:
            self.request["sessionId"] = secrets.token_hex(16)
        data = raw if raw is not None else json.dumps(
            self.request if request is None else request,
            ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        self.request_file.write_bytes(data)
        self.request_file.chmod(0o600)

    def frames(self, process, expect_terminal=True):
        if not process.stdout:
            self.assertNotEqual(process.returncode, 0)
            self.assertTrue(process.stderr)
            return []
        self.assertTrue(process.stdout.endswith(b"\n"))
        self.assertLessEqual(len(process.stdout), 1048576)
        raw_lines = process.stdout.splitlines(keepends=True)
        self.assertLessEqual(len(raw_lines), 8192)
        frames = []
        retained = 0
        terminal = []
        for number, line in enumerate(raw_lines, 1):
            self.assertLessEqual(len(line), 65536)
            self.assertTrue(line.endswith(b"\n"))
            value = json.loads(line.decode("utf-8", "strict"), object_pairs_hook=closed_object)
            self.assertEqual(value["protocol"], "qfli-toolchain/1")
            self.assertEqual(value["sessionId"], self.request["sessionId"])
            self.assertRegex(value["sessionId"], r"\A[0-9a-f]{32}\Z")
            self.assertEqual(value["seq"], number)
            event = value["event"]
            fields = {"protocol", "sessionId", "seq", "event"}
            if event == "accepted":
                fields.add("lease")
                self.assertEqual(number, 1)
                self.assertEqual(value["lease"], self.lease)
            elif event in ("stdout", "stderr"):
                fields.add("text")
                count = len(value["text"].encode("utf-8"))
                self.assertLessEqual(count, 4096)
                retained += count
            elif event == "artifact":
                fields.add("artifact")
                artifact = value["artifact"]
                self.assertEqual(set(artifact), {"id", "path", "type", "size", "sha256", "abi", "runMode"})
                self.assertEqual(artifact["id"], "program")
                self.assertEqual(artifact["path"], "program.mpy")
                self.assertEqual(artifact["type"], "micropython-bytecode")
                self.assertEqual(artifact["abi"], "none")
                self.assertEqual(artifact["runMode"], "vm")
                data = (self.output / artifact["path"]).read_bytes()
                self.assertEqual(artifact["size"], len(data))
                self.assertEqual(artifact["sha256"], hashlib.sha256(data).hexdigest())
                self.assertGreaterEqual(len(data), len(MPY_HEADER))
                self.assertLessEqual(len(data), 33554432)
                self.assertEqual(data[:len(MPY_HEADER)], MPY_HEADER)
            elif event in ("done", "error"):
                terminal.append(value)
                fields.update(("exitCode", "outputTruncated"))
                self.assertIs(type(value["exitCode"]), int)
                self.assertIn(value["exitCode"], range(256))
                self.assertIs(type(value["outputTruncated"]), bool)
                if event == "error":
                    fields.update(("code", "text"))
                    retained += len(value["text"].encode("utf-8"))
                    self.assertNotEqual(value["exitCode"], 0)
                    # A diagnostic never spends more than the text budget it shares.
                    self.assertLessEqual(retained, 131072)
                self.assertEqual(number, len(raw_lines))
                self.assertEqual(value["exitCode"], process.returncode)
            else:
                self.fail("unknown event: " + event)
            self.assertEqual(set(value), fields)
            frames.append(value)
        self.assertEqual(frames[0]["event"], "accepted")
        self.assertLessEqual(retained, 131072)
        if expect_terminal:
            self.assertEqual(len(terminal), 1)
        return frames

    @contextlib.contextmanager
    def accepted_lease(self, **fields):
        # frames() compares every accepted frame with self.lease, so a lease
        # fixture change must update the request and the expectation together.
        default = self.request["lease"]
        lease = dict(default, **fields)
        self.lease = lease
        self.request["lease"] = lease
        try:
            yield lease
        finally:
            self.lease = default
            self.request["lease"] = default

    def invoke(self, request=None, raw=None, stdin=b"", env=None, cwd=None, save=True):
        if save:
            self.save_request(request, raw)
        process = subprocess.run(
            [str(CONFIG.driver), "--qfli-request", str(self.request_file)],
            input=stdin, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            cwd=cwd or self.project, env=env or self.env, timeout=20, check=False)
        return process, self.frames(process)

    def text(self, frames, stream="stdout"):
        return "".join(frame["text"] for frame in frames if frame["event"] == stream)

    def rejected(self, request=None, raw=None, **kwargs):
        process, frames = self.invoke(request=request, raw=raw, **kwargs)
        self.assertNotEqual(process.returncode, 0)
        self.assertFalse(any(frame["event"] == "artifact" for frame in frames))
        self.assertFalse((self.project / "sentinel").exists())
        if not frames:
            self.assertEqual(process.returncode, 2)
            self.assertEqual(process.stderr, b"qfli-python: invalid request envelope\n")
            self.assertLessEqual(len(process.stderr), 4096)
        return frames

    def test_run_streams_argv_raw_stdin_eof(self):
        self.source("import sys\nprint(sys.argv)\nprint(sys.argv[1])\n"
                    "data=sys.stdin.buffer.read()\nsys.stdout.buffer.write(data)\n"
                    "print(sys.stdin.buffer.read())\nsys.stderr.write('ERR\\n')\n")
        self.request["argv"] = ["参数😀", "", "--not-a-driver-flag"]
        process, frames = self.invoke(stdin=b"A\0B\r\n")
        self.assertEqual(process.returncode, 0)
        lines = self.text(frames).split("\n")
        argv = ast.literal_eval(lines[0])
        self.assertIsInstance(argv, list)
        self.assertEqual(len(argv), 4)
        self.assertEqual(argv[0], str(self.project / "main.py"))
        self.assertEqual(argv[2:], ["", "--not-a-driver-flag"])
        # MicroPython repr can escape UTF-8 bytes; direct str output is exact.
        self.assertEqual(lines[1], "参数😀")
        self.assertIn("--not-a-driver-flag", self.text(frames))
        self.assertIn("A\0B\r\n", self.text(frames))
        self.assertIn("b''", self.text(frames))
        self.assertEqual(self.text(frames, "stderr"), "ERR\n")

    def test_incremental_utf8_replacement_and_streaming(self):
        self.source("import sys,time\n"
                    "sys.stdout.buffer.write(b'\\xf0')\ntime.sleep_ms(20)\n"
                    "sys.stdout.buffer.write(b'\\x9f\\x98')\ntime.sleep_ms(20)\n"
                    "sys.stdout.buffer.write(b'\\x80\\xc0\\xaf\\xe2\\x82')\n"
                    "sys.stderr.buffer.write(b'\\xffZ\\0')\n")
        process, frames = self.invoke()
        self.assertEqual(process.returncode, 0)
        self.assertEqual(self.text(frames), b"\xf0\x9f\x98\x80\xc0\xaf\xe2\x82".decode("utf-8", "replace"))
        self.assertEqual(self.text(frames, "stderr"), "\ufffdZ\0")
        self.source("import time\nprint('before')\ntime.sleep_ms(1500)\nprint('after')\n")
        self.save_request()
        with subprocess.Popen([str(CONFIG.driver), "--qfli-request", str(self.request_file)],
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              cwd=self.project, env=self.env) as child:
            child.stdin.close()
            first = json.loads(child.stdout.readline())
            self.assertEqual(first["event"], "accepted")
            streamed = ""
            while "before" not in streamed:
                ready, _, _ = select.select([child.stdout], [], [], 5)
                self.assertTrue(ready, "driver must flush streaming output")
                output = json.loads(child.stdout.readline())
                if output["event"] == "stdout":
                    streamed += output["text"]
                self.assertNotIn(output["event"], ("done", "error"))
            self.assertIsNone(child.poll(), "stdout must stream before execution completes")
            child.stdout.read()
            self.assertEqual(child.wait(timeout=10), 0)

    def test_analyze_compile_without_source_effect_and_source_free_mpy(self):
        self.source("open('sentinel','w').close()\nprint('compiled')\n")
        self.request["action"] = "analyze"
        process, frames = self.invoke()
        self.assertEqual(process.returncode, 0)
        self.assertFalse((self.project / "sentinel").exists())
        self.assertFalse(list(self.output.iterdir()))
        self.request["action"] = "compile"
        process, frames = self.invoke()
        self.assertEqual(process.returncode, 0)
        self.assertFalse((self.project / "sentinel").exists())
        self.assertEqual(sum(frame["event"] == "artifact" for frame in frames), 1)
        shutil.copyfile(self.output / "program.mpy", self.project / "program.mpy")
        (self.project / "main.py").unlink()
        self.request.update(action="run", entry="program.mpy")
        process, frames = self.invoke()
        self.assertEqual(process.returncode, 0)
        self.assertEqual(self.text(frames), "compiled\n")
        self.assertTrue((self.project / "sentinel").exists())
        cli = subprocess.run([str(CONFIG.cli), "program.mpy"], input=b"", cwd=self.project,
                             env=self.env, capture_output=True, timeout=10, check=False)
        self.assertEqual(cli.returncode, 0)
        self.assertEqual(cli.stdout, b"compiled\n")
        self.assertEqual(cli.stderr, b"")

    def test_compiled_header_size_hash_and_source_free_corpus(self):
        sources = (
            ("print('header')\n", "header\n"),
            ("def outer(n):\n def inner(x):\n  return x+n\n return inner\n"
             "print(outer(5)(7))\n", "12\n"),
            ("print('参数😀')\nprint(1 << 60)\n", "参数😀\n1152921504606846976\n"),
        )
        for number, (source, expected) in enumerate(sources):
            with self.subTest(case=number):
                self.source(source)
                self.request.update(action="compile", entry="main.py")
                process, frames = self.invoke()
                self.assertEqual(process.returncode, 0)
                artifacts = [frame["artifact"] for frame in frames if frame["event"] == "artifact"]
                self.assertEqual(len(artifacts), 1)
                # frames() independently verifies all four header bytes, size and SHA-256.
                bytecode = "corpus-%d.mpy" % number
                shutil.copyfile(self.output / "program.mpy", self.project / bytecode)
                (self.project / "main.py").unlink()
                self.request.update(action="run", entry=bytecode)
                process, frames = self.invoke()
                self.assertEqual(process.returncode, 0)
                self.assertEqual(self.text(frames), expected)
                (self.output / "program.mpy").unlink()

    def test_analyze_compile_reject_stdin_before_vm_or_artifact(self):
        self.source("open('sentinel','w').close()")
        for action in ("analyze", "compile"):
            with self.subTest(action=action):
                self.request["action"] = action
                frames = self.rejected(stdin=b"unexpected\0input")
                self.assertEqual(frames[-1]["event"], "error")
                self.assertEqual(frames[-1]["code"], "bad_request")
                self.assertFalse(list(self.output.iterdir()))
                self.assertFalse((self.project / "sentinel").exists())

    def test_request_only_explicit_empty_and_absent_input_never_read_project_input(self):
        self.source("import sys\nprint(sys.stdin.buffer.read())\n"
                    "print(sys.stdin.buffer.read())\nopen('sentinel','w').close()\n")
        self.source(b"project-fallback-must-not-be-read", "input.txt")
        for present in (False, True):
            with self.subTest(stdinPresent=present):
                self.request["stdinPresent"] = present
                process, frames = self.invoke(stdin=b"")
                self.assertEqual(process.returncode, 0)
                self.assertEqual(self.text(frames), "b''\nb''\n")
                self.assertEqual(self.text(frames, "stderr"), "")
                self.assertTrue((self.project / "sentinel").is_file())
                (self.project / "sentinel").unlink()
                self.assertFalse(list(self.output.iterdir()))
        self.assertEqual((self.project / "input.txt").read_bytes(),
                         b"project-fallback-must-not-be-read")

    def test_stdin_present_missing_or_nonboolean_is_correlated_without_side_effects(self):
        self.source("open('sentinel','w').close()\n")
        missing = object()
        for action in ("run", "analyze", "compile"):
            for value in (missing, None, 0, 1, "", "true", "false", [], {}):
                with self.subTest(action=action, value=repr(value)):
                    request = copy.deepcopy(self.request)
                    request["action"] = action
                    if value is missing:
                        del request["stdinPresent"]
                    else:
                        request["stdinPresent"] = value
                    frames = self.rejected(request)
                    self.assertEqual([frame["event"] for frame in frames], ["accepted", "error"])
                    self.assertEqual(frames[-1]["code"], "bad_request")
                    self.assertFalse(list(self.output.iterdir()))

    def test_stdin_present_false_with_bytes_rejects_before_vm_or_artifact(self):
        self.source("open('sentinel','w').close()\n")
        self.request["stdinPresent"] = False
        for action in ("run", "analyze", "compile"):
            for data in (b"x", b"\0"):
                with self.subTest(action=action, stdin=data):
                    self.request["action"] = action
                    frames = self.rejected(stdin=data)
                    self.assertEqual([frame["event"] for frame in frames], ["accepted", "error"])
                    self.assertEqual(frames[-1]["code"], "bad_request")
                    self.assertFalse(list(self.output.iterdir()))

    def test_stdin_policy_none_accepts_empty_pipe_with_either_boolean(self):
        self.source("open('sentinel','w').close()\nprint('must-not-execute')\n")
        self.source(b"must-not-be-read", "input.txt")
        for action in ("analyze", "compile"):
            for present in (False, True):
                with self.subTest(action=action, stdinPresent=present):
                    self.request.update(action=action, stdinPresent=present)
                    process, frames = self.invoke(stdin=b"")
                    self.assertEqual(process.returncode, 0)
                    self.assertEqual(self.text(frames), "")
                    self.assertEqual(self.text(frames, "stderr"), "")
                    self.assertFalse((self.project / "sentinel").exists())
                    artifacts = [frame for frame in frames if frame["event"] == "artifact"]
                    self.assertEqual(len(artifacts), 1 if action == "compile" else 0)
                    if action == "compile":
                        self.assertEqual([path.name for path in self.output.iterdir()], ["program.mpy"])
                        (self.output / "program.mpy").unlink()
                    else:
                        self.assertFalse(list(self.output.iterdir()))

    def test_compile_failure_never_promotes_artifact(self):
        self.source("def broken(:\n")
        self.request["action"] = "compile"
        frames = self.rejected()
        self.assertEqual(frames[-1]["code"], "compile_failed")
        self.assertFalse((self.output / "program.mpy").exists())

    def test_output_fresh_exclusive_nofollow(self):
        self.request["action"] = "compile"
        target = self.output / "program.mpy"
        target.write_bytes(b"old-preserved")
        self.rejected()
        self.assertEqual(target.read_bytes(), b"old-preserved")
        target.unlink()
        outside = self.root / "outside"
        outside.write_bytes(b"outside-preserved")
        target.symlink_to(outside)
        self.rejected()
        self.assertEqual(outside.read_bytes(), b"outside-preserved")
        self.assertTrue(target.is_symlink())

    def test_strict_request_json_utf8_duplicates_and_number_grammar(self):
        self.source("open('sentinel','w').close()")
        valid = json.dumps(self.request, separators=(",", ":")).encode()
        malformed = [valid[:-1] + b',"action":"run"}',
                     valid[:-1] + b',"\\u0061ction":"run"}',
                     valid.replace(b'"timeoutMs":10000', b'"timeoutMs":01'),
                     valid.replace(b'"timeoutMs":10000', b'"timeoutMs":-01'),
                     valid.replace(b'"timeoutMs":10000', b'"timeoutMs":+1'),
                     valid.replace(b'"timeoutMs":10000', b'"timeoutMs":-'),
                     valid.replace(b'"timeoutMs":10000', b'"timeoutMs":1.'),
                     valid.replace(b'"timeoutMs":10000', b'"timeoutMs":1e'),
                     valid.replace(b'"timeoutMs":10000', b'"timeoutMs":1e+'),
                     valid.replace(b'"timeoutMs":10000', b'"timeoutMs":NaN'),
                     valid.replace(b'"timeoutMs":10000', b'"timeoutMs":Infinity'),
                     valid.replace(b'"timeoutMs":10000', b'"timeoutMs":-Infinity'),
                     valid.replace(b'"argv":[]', b'"argv":["\\ud800"]'),
                     valid.replace(b'"argv":[]', b'"argv":["\xc0\xaf"]'),
                     valid + b'{}', b'\xef\xbb\xbf' + valid, b' ' * 65537]
        nested_duplicate = valid.replace(b'"argv":[]',
            b'"options":{"x":{"a":1,"\\u0061":2}},"argv":[]')
        malformed.append(nested_duplicate)
        for data in malformed:
            with self.subTest(data=data[:80]):
                self.assertEqual(self.rejected(raw=data), [])

    def test_valid_number_tokens_are_correlated_semantic_errors(self):
        self.source("open('sentinel','w').close()")
        valid = json.dumps(self.request, separators=(",", ":")).encode()
        for token in (b"-0", b"1000.5", b"1000.0", b"1e3", b"1E+3", b"1e-3",
                      b"2147483648", b"9223372036854775807",
                      b"9223372036854775808", b"9" * 256):
            with self.subTest(timeoutMs=token[:32]):
                raw = valid.replace(b'"timeoutMs":10000', b'"timeoutMs":' + token)
                frames = self.rejected(raw=raw)
                self.assertEqual([frame["event"] for frame in frames], ["accepted", "error"])
                self.assertEqual(frames[-1]["code"], "bad_request")
                self.assertEqual(frames[-1]["exitCode"], 1)
                self.assertFalse(list(self.output.iterdir()))
                self.assertFalse((self.project / "sentinel").exists())

    def test_untrusted_envelope_and_trusted_validation_failure(self):
        self.source("open('sentinel','w').close()")
        for field, value in (("protocol", "caller-secret"),
                             ("sessionId", "caller-secret"), ("lease", {}),
                             ("unknown", "caller-secret")):
            request = copy.deepcopy(self.request)
            request[field] = value
            with self.subTest(untrusted=field):
                frames = self.rejected(request)
                self.assertEqual(frames, [])
                self.assertFalse(list(self.output.iterdir()))
        for field in ("protocol", "sessionId", "lease"):
            for value in (None, 7):
                request = copy.deepcopy(self.request)
                request[field] = value
                with self.subTest(preaccept_field=field, value=value):
                    self.assertEqual(self.rejected(request), [])
            request = copy.deepcopy(self.request)
            del request[field]
            with self.subTest(missing_preaccept_field=field):
                self.assertEqual(self.rejected(request), [])
        request = copy.deepcopy(self.request)
        request["lease"]["unknown"] = 1
        with self.subTest(untrusted="unknown lease key"):
            self.assertEqual(self.rejected(request), [])
        for field, value in (("action", "caller-secret"),
                             ("entry", "../caller-secret.py")):
            request = copy.deepcopy(self.request)
            request[field] = value
            with self.subTest(trusted=field):
                process, frames = self.invoke(request)
                self.assertEqual(process.returncode, 1)
                self.assertEqual([frame["event"] for frame in frames], ["accepted", "error"])
                self.assertEqual(frames[0]["lease"], self.lease)
                self.assertNotIn(b"caller-secret", process.stdout + process.stderr)
                self.assertEqual(process.stderr, b"")
                self.assertFalse((self.project / "sentinel").exists())
                self.assertFalse(list(self.output.iterdir()))

    def test_required_semantic_fields_missing_or_wrong_type_are_correlated(self):
        self.source("open('sentinel','w').close()")
        semantic_fields = ("action", "language", "projectRoot", "entry", "outputDir",
                           "assetsRoot", "timeoutMs", "stdinPresent", "argv")
        for field in semantic_fields:
            request = copy.deepcopy(self.request)
            del request[field]
            with self.subTest(missing=field):
                frames = self.rejected(request)
                self.assertEqual([frame["event"] for frame in frames], ["accepted", "error"])
                self.assertEqual(frames[-1]["code"], "bad_request")
                self.assertFalse((self.project / "sentinel").exists())
                self.assertFalse(list(self.output.iterdir()))
        wrong_types = {"action": 1, "language": False, "projectRoot": 1,
                       "entry": None, "outputDir": [], "assetsRoot": {},
                       "timeoutMs": "1000", "stdinPresent": 0, "argv": {}, "options": []}
        for field, value in wrong_types.items():
            request = copy.deepcopy(self.request)
            request[field] = value
            with self.subTest(wrong_type=field):
                frames = self.rejected(request)
                self.assertEqual([frame["event"] for frame in frames], ["accepted", "error"])
                self.assertEqual(frames[-1]["code"], "bad_request")
                self.assertFalse((self.project / "sentinel").exists())
                self.assertFalse(list(self.output.iterdir()))

    def test_closed_fields_language_extensions_limits(self):
        self.source("open('sentinel','w').close()")
        for key, value in [("unknown", 1), ("timeoutMs", True), ("timeoutMs", 999),
                           ("timeoutMs", 120001), ("language", "javascript"),
                           ("action", "format"), ("entry", "main.py/"),
                           ("entry", "../main.py"), ("entry", "main.txt"),
                           ("options", {"output": "/elsewhere"}),
                           ("argv", ["x"] * 65), ("argv", ["x" * 4097]),
                           ("argv", ["x" * 4096] * 5), ("argv", ["a\0b"])]:
            request = copy.deepcopy(self.request)
            request[key] = value
            with self.subTest(key=key, value=str(value)[:50]):
                self.rejected(request)
        for key in self.request:
            request = copy.deepcopy(self.request)
            del request[key]
            with self.subTest(missing=key):
                self.rejected(request)

    def test_session_id_requires_exactly_32_lowercase_hex_characters(self):
        self.source("open('sentinel','w').close()\n")
        for value in ("", "a" * 31, "a" * 33, "a" * 64, "A" * 32,
                      "g" + "0" * 31, "0" * 31 + "\n", "é" * 32,
                      "01234567-89ab-cdef-0123-456789abcdef", 0, None, []):
            with self.subTest(sessionId=value):
                request = copy.deepcopy(self.request)
                request["sessionId"] = value
                self.assertEqual(self.rejected(request), [])
                self.assertFalse(list(self.output.iterdir()))

    def test_lease_long_version_code_canonical_int64_boundaries(self):
        for value in ("", "0", "00", "01", "-1", "+1", " 1", "1 ",
                      "1.0", "1e0", "9223372036854775808",
                      "10000000000000000000"):
            request = copy.deepcopy(self.request)
            request["lease"]["longVersionCode"] = value
            with self.subTest(invalid_longVersionCode=value):
                self.assertEqual(self.rejected(request), [])
        for value in ("1", "922337203685477580", "9223372036854775806",
                      "9223372036854775807"):
            with self.accepted_lease(longVersionCode=value):
                with self.subTest(valid_longVersionCode=value):
                    process, frames = self.invoke()
                    self.assertEqual(process.returncode, 0)
                    self.assertEqual(frames[0]["event"], "accepted")
                    self.assertEqual(frames[0]["lease"]["longVersionCode"], value)
                    self.assertEqual(frames[-1]["event"], "done")

    def test_entry_utf8_byte_limit_and_prohibited_paths(self):
        for number, valid_entry in enumerate(("a" * 237 + ".py", "é" * 118 + "x.py")):
            with self.subTest(entry=valid_entry, action="run"):
                path = self.source("import sys\nopen('sentinel','w').close()\n"
                                   "print(sys.argv[0])\nprint(__file__)\n"
                                   "print('entry-ok')\nsys.stderr.write('entry-stderr\\n')\n",
                                   valid_entry)
                canonical_source = str(path.resolve())
                self.assertEqual(len(valid_entry.encode("utf-8")), 240)
                self.assertGreater(len(canonical_source.encode("utf-8")), 255)
                self.request.update(action="run", entry=valid_entry)
                process, frames = self.invoke()
                context = "frames=%r; stderr=%r" % (frames, process.stderr)
                self.assertEqual(process.returncode, 0, context)
                self.assertEqual(self.text(frames),
                                 f"{canonical_source}\n{canonical_source}\nentry-ok\n",
                                 context)
                self.assertEqual(self.text(frames, "stderr"), "entry-stderr\n", context)
                self.assertEqual(process.stderr, b"", context)
                self.assertEqual(frames[-1]["event"], "done")
                self.assertTrue((self.project / "sentinel").is_file())
                (self.project / "sentinel").unlink()

            for action in ("analyze", "compile"):
                with self.subTest(entry=valid_entry, action=action):
                    self.request["action"] = action
                    process, frames = self.invoke()
                    context = "frames=%r; stderr=%r" % (frames, process.stderr)
                    self.assertEqual(process.returncode, 0, context)
                    self.assertEqual(self.text(frames), "", context)
                    self.assertEqual(self.text(frames, "stderr"), "", context)
                    self.assertEqual(process.stderr, b"", context)
                    self.assertEqual(frames[-1]["event"], "done")
                    self.assertFalse((self.project / "sentinel").exists())
                    if action == "analyze":
                        self.assertFalse(list(self.output.iterdir()))
                        continue

                    artifacts = [frame["artifact"] for frame in frames
                                 if frame["event"] == "artifact"]
                    self.assertEqual(len(artifacts), 1)
                    artifact = artifacts[0]
                    bytecode = self.output / "program.mpy"
                    data = bytecode.read_bytes()
                    self.assertEqual(data[:len(MPY_HEADER)], MPY_HEADER)
                    self.assertEqual(artifact["size"], len(data))
                    self.assertEqual(artifact["sha256"], hashlib.sha256(data).hexdigest())
                    compiled_entry = ("b" * 236 + ".mpy" if number == 0
                                     else "é" * 118 + ".mpy")
                    self.assertEqual(len(compiled_entry.encode("utf-8")), 240)
                    compiled_path = self.project / compiled_entry
                    shutil.copyfile(bytecode, compiled_path)
                    path.unlink()
                    self.request.update(action="run", entry=compiled_entry)
                    with self.subTest(entry=valid_entry, action="run-source-free-mpy"):
                        process, frames = self.invoke()
                        canonical_bytecode = str(compiled_path.resolve())
                        self.assertGreater(len(canonical_bytecode.encode("utf-8")), 255)
                        context = "frames=%r; stderr=%r" % (frames, process.stderr)
                        self.assertEqual(process.returncode, 0, context)
                        self.assertEqual(self.text(frames),
                                         f"{canonical_bytecode}\n{canonical_bytecode}\nentry-ok\n",
                                         context)
                        self.assertEqual(self.text(frames, "stderr"), "entry-stderr\n", context)
                        self.assertEqual(process.stderr, b"", context)
                        self.assertEqual(frames[-1]["event"], "done")
                        self.assertTrue((self.project / "sentinel").is_file())
                    (self.project / "sentinel").unlink()
                    compiled_path.unlink()
                    bytecode.unlink()

        # 241-byte names fit NAME_MAX, so the fixtures exist as readable files
        # and rejection can only come from the entry byte limit.
        too_long_entries = ("a" * 238 + ".py", "é" * 119 + ".py")
        # Colon, backslash and U+001F/U+007F are legal Linux filename bytes, so
        # these also exist with a sentinel body. Removing a lexical guard would
        # therefore run the fixture and create the sentinel instead of failing.
        creatable_invalid = ("dir:name.py", "C:main.py", "C:/main.py", "nested\\main.py",
                             "sentinel\x1f.py", "sentinel\x7f.py")
        for entry in too_long_entries + creatable_invalid:
            written = self.source("open('sentinel','w').close()\n", entry)
            self.assertEqual(written, self.project / entry, "fixture path is the literal entry")
            self.assertTrue(written.is_file(), "fixture must exist before rejection")
        self.assertTrue(all(len(entry.encode("utf-8")) == 241 for entry in too_long_entries))
        invalid_entries = too_long_entries + creatable_invalid + (
            "/main.py", "C:\\main.py", "main.py\x00", "nested//main.py",
            "./main.py", "nested/./main.py", "../main.py", "nested/../main.py", "")
        for entry in invalid_entries:
            request = copy.deepcopy(self.request)
            request["entry"] = entry
            with self.subTest(entry=repr(entry)):
                frames = self.rejected(request)
                self.assertEqual([frame["event"] for frame in frames], ["accepted", "error"])
                self.assertEqual(frames[-1]["code"], "bad_request")
                self.assertEqual(frames[-1]["exitCode"], 1)
                self.assertFalse(list(self.output.iterdir()))
                self.assertFalse((self.project / "sentinel").exists())
        for entry in too_long_entries + creatable_invalid:
            self.assertTrue((self.project / entry).is_file(), "fixture must outlive rejection")
        self.assertFalse((self.project / "sentinel").exists())

    def test_supported_but_noncompiled_abi_is_untrusted(self):
        self.source("open('sentinel','w').close()")
        request = copy.deepcopy(self.request)
        request["lease"]["abi"] = (
            "x86_64" if self.lease["abi"] == "arm64-v8a" else "arm64-v8a")
        self.assertIn(request["lease"]["abi"], ("arm64-v8a", "x86_64"))
        self.assertNotEqual(request["lease"]["abi"], self.lease["abi"])
        self.assertEqual(self.rejected(request), [])
        self.assertFalse(list(self.output.iterdir()))
        self.assertFalse((self.project / "sentinel").exists())

    def test_escaped_nul_entry_and_argv_are_correlated_semantic_errors(self):
        self.source("open('sentinel','w').close()")
        for field in ("protocol", "sessionId", "lease"):
            request = copy.deepcopy(self.request)
            if field == "lease":
                request[field]["packageName"] += "\x00"
            else:
                request[field] += "\x00"
            with self.subTest(preaccept_field=field):
                self.assertEqual(self.rejected(request), [])
                self.assertFalse(list(self.output.iterdir()))
                self.assertFalse((self.project / "sentinel").exists())
        for field, value in (("entry", "main.py\x00"), ("argv", ["bad\x00arg"])):
            request = copy.deepcopy(self.request)
            request[field] = value
            with self.subTest(field=field):
                frames = self.rejected(request)
                self.assertEqual([frame["event"] for frame in frames], ["accepted", "error"])
                self.assertEqual(frames[-1]["code"], "bad_request")
                self.assertEqual(frames[-1]["exitCode"], 1)
                self.assertFalse(list(self.output.iterdir()))
                self.assertFalse((self.project / "sentinel").exists())

    def test_lease_package_name_decoded_grammar_and_exact_echo(self):
        # A46 checks request syntax; Next owns catalog and installed identity.
        packages = ("a.b", "a.B", "A.B0_", "com.Example_tool.V2", "a.class",
                    "com.azurekiln.qfli.pyflow", "a." + "a" * 220, "a." + "a" * 221)
        for package in packages:
            for escaped in (False, True):
                with self.subTest(packageName=package, escaped=escaped):
                    with self.accepted_lease(packageName=package) as lease:
                        raw = None
                        if escaped:
                            encoded = json.dumps(self.request, separators=(",", ":"))
                            spelling = "".join(r"\u%04x" % ord(char) for char in package)
                            raw = encoded.replace(
                                '"packageName":' + json.dumps(package),
                                '"packageName":"' + spelling + '"', 1).encode("utf-8")
                            self.assertIn(b"\\u", raw)
                            self.assertEqual(json.loads(raw)["lease"], lease)
                        process, frames = self.invoke(raw=raw)
                        self.assertEqual(process.returncode, 0)
                        self.assertEqual(process.stderr, b"")
                        self.assertEqual(frames[0]["lease"], lease)
                        self.assertEqual([frame["event"] for frame in frames
                                          if frame["event"] != "stdout"], ["accepted", "done"])
                        self.assertEqual(self.text(frames), "42\n")
                        self.assertFalse(list(self.output.iterdir()))

    def test_lease_package_name_malformed_type_and_missing_preaccept(self):
        self.source("open('sentinel','w').close()\n")
        values = ("", "a", "ab", "android", ".a.b", "a.b.", "a..b",
                  "1a.b", "_a.b", "a.1b", "a._b", "a.$b",
                  "a.b-c", "a.b+c", "a.b$c", "a.b/c", "a.b\\c", "a.b:c", 'a.b"c', "a.%62",
                  " a.b", "a.b ", "a. b", "a.b\t", "a.b\r", "a.b\n",
                  "a.b\r\n", "a.\x00b", "a.b\x1f", "a.b\x7f",
                  "é.b", "a.bé", "a.中", "ａ.ｂ", "a．b", "a.😀", "a.b\u2028",
                  None, 1, 1.5, True, False, [], {})
        for package in values:
            request = copy.deepcopy(self.request)
            request["lease"]["packageName"] = package
            with self.subTest(packageName=package):
                self.assertEqual(self.rejected(request), [])
                self.assertFalse(list(self.output.iterdir()))
        request = copy.deepcopy(self.request)
        del request["lease"]["packageName"]
        self.assertEqual(self.rejected(request), [])
        self.assertFalse(list(self.output.iterdir()))

    def test_lease_package_name_overlong_raw_and_escaped_preaccept(self):
        self.source("open('sentinel','w').close()\n")
        for size in (224, 256):
            package = "a." + "a" * (size - 2)
            request = copy.deepcopy(self.request)
            request["lease"]["packageName"] = package
            for escaped in (False, True):
                with self.subTest(bytes=size, escaped=escaped):
                    raw = None
                    if escaped:
                        encoded = json.dumps(request, separators=(",", ":"))
                        spelling = "".join(r"\u%04x" % ord(char) for char in package)
                        raw = encoded.replace(
                            '"packageName":' + json.dumps(package),
                            '"packageName":"' + spelling + '"', 1).encode("utf-8")
                        self.assertIn(b"\\u", raw)
                        self.assertEqual(json.loads(raw)["lease"], request["lease"])
                    self.assertEqual(self.rejected(request, raw=raw), [])
                    self.assertFalse(list(self.output.iterdir()))

    def test_lease_package_name_duplicate_decoded_keys_preaccept(self):
        self.source("open('sentinel','w').close()\n")
        encoded = json.dumps(self.request, separators=(",", ":")).encode("utf-8")
        field = b'"packageName":' + json.dumps(self.lease["packageName"]).encode("utf-8")
        replacements = (b'"packageName":"a.b",' + field,
                        b'"packageName":"a.b","\\u0070ackageName":' +
                        json.dumps(self.lease["packageName"]).encode("utf-8"),
                        b'"packageName":"a.b","packageName":"a.b"')
        self.assertEqual(encoded.count(field), 1)
        for replacement in replacements:
            with self.subTest(duplicate=replacement):
                self.assertEqual(self.rejected(raw=encoded.replace(field, replacement, 1)), [])
                self.assertFalse(list(self.output.iterdir()))

    def test_generic_package_keeps_abi_and_semantic_validation_stages(self):
        self.source("open('sentinel','w').close()\n")
        with self.accepted_lease(packageName="a.class") as lease:
            request = copy.deepcopy(self.request)
            request["lease"]["abi"] = (
                "x86_64" if lease["abi"] == "arm64-v8a" else "arm64-v8a")
            self.assertEqual(self.rejected(request), [])
            self.assertFalse(list(self.output.iterdir()))
            request = copy.deepcopy(self.request)
            request["action"] = "format"
            process, frames = self.invoke(request)
            self.assertEqual(process.returncode, 1)
            self.assertEqual(process.stderr, b"")
            self.assertEqual([frame["event"] for frame in frames], ["accepted", "error"])
            self.assertEqual(frames[0]["lease"], lease)
            self.assertEqual(frames[-1]["code"], "unsupported_action")
            self.assertFalse((self.project / "sentinel").exists())
            self.assertFalse(list(self.output.iterdir()))

    def test_lease_package_name_raw_and_escaped_boundaries_echoed(self):
        # 3 bytes is the grammar minimum: one letter, dot, one letter. 223 bytes
        # is the byte maximum. Segment-only letters leave no digit or underscore.
        for package in ("a.b", "a." + "a" * 220, "a." + "a" * 221, "A.B0_",
                        "a._b", "com.Example_tool.V2"):
            for spelling in ("raw", "escaped", "mixed"):
                with self.subTest(packageName=package,
                                  bytes=len(package.encode("ascii")), spelling=spelling):
                    with self.accepted_lease(packageName=package) as lease:
                        encoded = json.dumps(self.request, separators=(",", ":")).encode()
                        if spelling == "escaped":
                            raw = escaped_field(encoded, "packageName", package)
                            self.assertIn(b"\\u", raw)
                        elif spelling == "mixed":
                            # One upper-case hex escape; every other byte literal.
                            dotted = package.replace(".", "\\u002E", 1)
                            self.assertEqual(dotted.count("\\u002E"), 1)
                            raw = replace_field_value(encoded, "packageName",
                                                      dotted.encode("utf-8"))
                            self.assertIn(b"\\u002E", raw)
                        else:
                            raw = encoded
                        self.assertEqual(json.loads(raw)["lease"], lease)
                        process, frames = self.invoke(raw=raw)
                        self.assertEqual(process.returncode, 0, frames)
                        self.assertEqual(process.stderr, b"")
                        # Exact spelling and case are echoed, never re-derived.
                        self.assertEqual(frames[0]["lease"]["packageName"], package)
                        self.assertEqual(frames[0]["lease"], lease)
                        self.assertEqual([frame["event"] for frame in frames
                                          if frame["event"] != "stdout"], ["accepted", "done"])

    def test_lease_package_name_length_boundaries_raw_and_escaped_preaccept(self):
        encoded = json.dumps(self.request, separators=(",", ":")).encode()
        # The 223-byte maximum is accepted and echoed. One byte more, shorter
        # than the grammar minimum, a trailing empty segment and a leading empty
        # segment are rejected before accepted in both spellings.
        cases = (("a." + "a" * 221, True), ("a." + "a" * 222, False),
                 ("ab", False), ("a", False), ("a.b.", False), (".a.b", False))
        for package, accepted in cases:
            for spelling in ("raw", "escaped"):
                with self.subTest(bytes=len(package.encode()), accepted=accepted,
                                  spelling=spelling):
                    if spelling == "raw":
                        raw = replace_field_value(encoded, "packageName",
                                                  json.dumps(package).encode("utf-8"))
                    else:
                        raw = escaped_field(encoded, "packageName", package)
                        self.assertIn(b"\\u", raw)
                    self.assertEqual(json.loads(raw)["lease"]["packageName"], package)
                    if accepted:
                        self.lease = dict(self.lease, packageName=package)
                        self.request["lease"] = self.lease
                        process, frames = self.invoke(raw=raw)
                        self.assertEqual(process.returncode, 0, frames)
                        self.assertEqual(process.stderr, b"")
                        # The accepted frame echoes the full literal value once
                        # and the program still runs normally afterwards.
                        accepted_frame = json.dumps(frames[0], ensure_ascii=False,
                                                    separators=(",", ":"))
                        self.assertEqual(accepted_frame.count('"packageName":"'), 1)
                        self.assertIn('"packageName":"' + package + '"', accepted_frame)
                        self.assertEqual(frames[-1]["event"], "done")
                        self.assertEqual([frame["event"] for frame in frames[1:-1]],
                                         ["stdout"] * (len(frames) - 2))
                    else:
                        self.assertEqual(self.rejected(raw=raw), [])
                    self.assertFalse(list(self.output.iterdir()))
                    self.assertFalse((self.project / "sentinel").exists())

    def test_lease_package_name_escaped_control_and_dot_forms_preaccept(self):
        # Each JSON escape decodes to a rejected package before accepted.
        spellings = ("a\\u002eb", "a.b\\u0000", "\\u0061.B", "a.\\u00e9",
                     "a.b\\u0009", "a.b\\u007f", "a\\u002eb\\u002e",
                     "\\u002eab", "ab\\u002e", "a.b\\u000d\\u000a")
        encoded = json.dumps(self.request, separators=(",", ":")).encode()
        for spelling in spellings:
            with self.subTest(packageName=spelling):
                raw = replace_field_value(encoded, "packageName", spelling.encode("utf-8"))
                self.assertIn(b"\\u", raw)
                self.assertEqual(self.rejected(raw=raw), [])
                self.assertFalse(list(self.output.iterdir()))

    def test_lease_package_name_malformed_closed_lease_preaccept(self):
        # Unknown, renamed or missing lease members are structural failures: the
        # closed lease never reaches accepted whatever its package spelling.
        encoded = json.dumps(self.request, separators=(",", ":")).encode()
        for name in ("a.b", None, 1):
            for unknown, value in (("extra", 1), ("package_name", "a.b")):
                with self.subTest(packageName=name, unknown=unknown):
                    broken = dict(self.lease, packageName=name)
                    broken[unknown] = value
                    request = dict(self.request, lease=broken)
                    self.assertEqual(self.rejected(request), [])
                    self.assertFalse(list(self.output.iterdir()))
        for missing in ("packageName", "abi", "longVersionCode", "manifestSha256"):
            with self.subTest(missing=missing):
                lease = dict(self.request["lease"])
                del lease[missing]
                request = dict(self.request, lease=lease)
                self.assertEqual(self.rejected(request), [])

    def test_lease_package_name_semantic_failures_stay_correlated(self):
        # A syntactically valid lease never hides a later semantic error, and a
        # semantic error never rewrites or manufactures the echoed lease.
        for package in ("a.class", "a." + "b" * 221):
            for field, value in (("action", "format"), ("entry", "../escape.py"),
                                 ("timeoutMs", 999), ("language", "javascript"),
                                 ("stdinPresent", 1)):
                with self.subTest(packageName=package, field=field):
                    with self.accepted_lease(packageName=package) as lease:
                        request = copy.deepcopy(self.request)
                        request[field] = value
                        raw = escaped_field(
                            json.dumps(request, separators=(",", ":")).encode(),
                            "packageName", package)
                        process, frames = self.invoke(raw=raw)
                        self.assertEqual(process.returncode, 1, frames)
                        self.assertEqual(process.stderr, b"")
                        self.assertEqual([frame["event"] for frame in frames],
                                         ["accepted", "error"])
                        self.assertEqual(frames[0]["lease"], lease)
                        self.assertEqual(frames[0]["lease"]["packageName"], package)
                        self.assertEqual(frames[-1]["exitCode"], 1)
                        self.assertFalse((self.project / "sentinel").exists())
                        self.assertFalse(list(self.output.iterdir()))

    def test_lease_shapes_exact_package_and_abi(self):
        for key, value in [("packageName", "com.azurekiln..pyflow"),
                           ("longVersionCode", 1), ("longVersionCode", None),
                           ("longVersionCode", True), ("abi", "armeabi-v7a"),
                           ("manifestSha256", "A" * 64), ("manifestSha256", "a" * 63),
                           ("extra", 1)]:
            request = copy.deepcopy(self.request)
            request["lease"][key] = value
            with self.subTest(key=key, value=value):
                self.assertEqual(self.rejected(request), [])

    def test_path_modes_symlinks_and_assets_pin(self):
        self.save_request()
        self.request_file.chmod(0o644)
        self.rejected(save=False)
        self.request_file.chmod(0o600)
        original = self.session / "actual.json"
        self.request_file.rename(original)
        self.request_file.symlink_to(original)
        self.rejected(save=False)
        self.request_file.unlink()
        self.save_request()
        self.output.chmod(0o755)
        self.rejected()
        self.output.chmod(0o700)
        source = self.project / "actual.py"
        self.source("open('sentinel','w').close()", "actual.py")
        (self.project / "main.py").unlink()
        (self.project / "main.py").symlink_to(source)
        self.rejected()
        (self.project / "main.py").unlink()
        self.source("print(42)")
        modules = self.assets_root / "real-stdlib"
        self.modules.rename(modules)
        self.modules.symlink_to(modules, target_is_directory=True)
        self.rejected()
        self.modules.unlink()
        modules.rename(self.modules)
        request = copy.deepcopy(self.request)
        request["projectRoot"] += "/."
        self.rejected(request)
        self.rejected(cwd=self.root)

    def test_request_and_output_path_ownership(self):
        self.source("open('sentinel','w').close()\nprint('owned')\n")
        # A request file outside the caller-owned 0600 single-link shape, and a
        # request body that is not JSON at all, both stay untrusted.
        self.save_request()
        self.request_file.chmod(0o666)
        self.rejected(save=False)
        self.request_file.chmod(0o600)
        self.request_file.write_bytes(b"not-json-at-all")
        process, frames = self.rejected(save=False)
        self.assertEqual(frames, [])
        self.assertEqual(process.stdout, b"")
        self.assertEqual(process.stderr, b"qfli-python: invalid request envelope\n")
        self.request_file.write_bytes(b'{"protocol":"qfli-toolchain/1"}')
        self.assertEqual(self.rejected(save=False), [])
        # A hard link makes the request file multi-link, so it is not single-owner.
        self.save_request()
        sibling = self.session / "sibling.json"
        os.link(self.request_file, sibling)
        self.addCleanup(lambda: sibling.unlink(missing_ok=True))
        self.assertEqual(self.rejected(save=False), [])
        sibling.unlink()
        # Output must be a caller-owned 0700 directory, separate from project and
        # assets, and a preexisting program.mpy is never promoted over.
        self.save_request()
        self.output.chmod(0o777)
        self.assertEqual(self.rejected(save=False), [])
        self.output.chmod(0o700)
        nested = self.output / "nested"
        nested.mkdir(mode=0o700)
        for key in ("projectRoot", "assetsRoot"):
            for value in (str(self.output), str(nested)):
                with self.subTest(field=key, value=value):
                    request = copy.deepcopy(self.request)
                    request[key] = value
                    self.assertEqual(self.rejected(request), [])
        self.request.update(action="compile", entry="main.py")
        (self.output / "program.mpy").write_bytes(b"previous-artifact")
        self.assertEqual(self.rejected(), [])
        self.assertEqual((self.output / "program.mpy").read_bytes(), b"previous-artifact")
        (self.output / "program.mpy").unlink()
        self.assertFalse((self.project / "sentinel").exists())

    def test_nonroot_search_only_ancestors_allow_run_compile_and_reject_links(self):
        # Fail instead of silently passing under root/CAP_DAC_READ_SEARCH.
        self.assertNotEqual(os.geteuid(), 0, "run this permission regression as a nonroot hosted user")
        ancestor = self.root / "search-only"
        ancestor.mkdir(mode=0o700)
        self.addCleanup(ancestor.chmod, 0o700)  # Restore before TemporaryDirectory cleanup.
        for field in ("project", "output", "session", "assets_root"):
            original = getattr(self, field)
            moved = ancestor / original.name
            original.rename(moved)
            setattr(self, field, moved)
        self.modules = self.assets_root / "stdlib"
        self.request_file = self.session / "request.json"
        self.request.update(projectRoot=str(self.project), outputDir=str(self.output),
                            assetsRoot=str(self.assets_root))
        self.env["QFLI_PYFLOW_ASSETS_ROOT"] = str(self.assets_root)
        self.source("import base64\nprint(base64.b64encode(b'traversed'))\n"
                    "open('sentinel','w').close()\n", "nested/main.py")
        self.request["entry"] = "nested/main.py"
        entry_parent = self.project / "nested"
        self.addCleanup(entry_parent.chmod, 0o700)
        (self.project / "linked.py").symlink_to("nested/main.py")
        (self.project / "linked-directory").symlink_to("nested", target_is_directory=True)
        entry_parent.chmod(0o111)
        ancestor.chmod(0o111)
        for path in (ancestor, entry_parent):
            self.assertEqual(path.stat().st_uid, os.geteuid())
            self.assertEqual(path.stat().st_mode & 0o7777, 0o111)
            try:
                readable = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
            except OSError as error:
                self.assertEqual(error.errno, errno.EACCES,
                                 "the fixture must expose the old O_RDONLY traversal failure")
            else:
                os.close(readable)
                self.fail("O_RDONLY unexpectedly bypassed search-only permissions")
        for path in (self.session, self.output):
            self.assertEqual(path.stat().st_uid, os.geteuid())
            self.assertEqual(path.stat().st_mode & 0o7777, 0o700)
        process, frames = self.invoke(stdin=b"")
        self.assertEqual(process.returncode, 0)
        self.assertEqual(self.text(frames), "b'dHJhdmVyc2Vk'\n")
        self.assertEqual(self.text(frames, "stderr"), "")
        self.assertTrue((self.project / "sentinel").is_file())
        (self.project / "sentinel").unlink()
        self.request["action"] = "compile"
        process, frames = self.invoke(stdin=b"")
        self.assertEqual(process.returncode, 0)
        self.assertFalse((self.project / "sentinel").exists())
        self.assertEqual(self.text(frames), "")
        self.assertEqual(sum(frame["event"] == "artifact" for frame in frames), 1)
        # frames() also verifies the actual output size, SHA-256 and full .mpy header.
        (self.output / "program.mpy").unlink()
        cli = subprocess.run([str(CONFIG.cli), "nested/main.py"], input=b"", cwd=self.project,
                             env=self.env, capture_output=True, timeout=10, check=False)
        self.assertEqual(cli.returncode, 0)
        self.assertEqual(cli.stdout, b"b'dHJhdmVyc2Vk'\n")
        self.assertEqual(cli.stderr, b"")
        self.assertTrue((self.project / "sentinel").is_file())
        (self.project / "sentinel").unlink()
        self.request["action"] = "run"
        for entry in ("linked.py", "linked-directory/main.py"):
            with self.subTest(entry=entry):
                self.request["entry"] = entry
                frames = self.rejected(stdin=b"")
                self.assertEqual([frame["event"] for frame in frames], ["accepted", "error"])
                self.assertEqual(frames[-1]["code"], "bad_request")
                self.assertFalse(list(self.output.iterdir()))

    def test_action_assets_root_is_request_selected_not_inherited_environment(self):
        (self.modules / "lease_probe.py").write_text("VALUE='request-lease'\n", encoding="utf-8")
        unrelated = self.root / "unrelated-assets"
        (unrelated / "stdlib").mkdir(parents=True)
        (unrelated / "stdlib" / "lease_probe.py").write_text(
            "VALUE='wrong-inherited-lease'\n", encoding="utf-8")
        self.source("import lease_probe\nprint(lease_probe.VALUE)\n")
        for override in (None, str(unrelated), str(self.root / "missing-override")):
            with self.subTest(override=override):
                env = self.env.copy()
                if override is None:
                    env.pop("QFLI_PYFLOW_ASSETS_ROOT", None)
                else:
                    env["QFLI_PYFLOW_ASSETS_ROOT"] = override
                process, frames = self.invoke(env=env)
                self.assertEqual(process.returncode, 0)
                self.assertEqual(self.text(frames), "request-lease\n")
                self.assertEqual(self.text(frames, "stderr"), "")
                self.assertFalse(list(self.output.iterdir()))

    def test_cli_requires_canonical_nofollow_assets_environment_before_vm(self):
        self.source("open('sentinel','w').close()\n")
        without_stdlib = self.root / "without-stdlib"
        without_stdlib.mkdir()
        root_alias = self.root / "assets-alias"
        root_alias.symlink_to(self.assets_root, target_is_directory=True)
        linked_stdlib = self.root / "linked-stdlib"
        linked_stdlib.mkdir()
        (linked_stdlib / "stdlib").symlink_to(self.modules, target_is_directory=True)
        for override in (None, "", "relative-assets", str(self.root / "missing-assets"),
                         str(without_stdlib), str(self.assets_root) + "/.",
                         str(self.modules), str(root_alias), str(linked_stdlib)):
            with self.subTest(override=override):
                env = self.env.copy()
                if override is None:
                    env.pop("QFLI_PYFLOW_ASSETS_ROOT", None)
                else:
                    env["QFLI_PYFLOW_ASSETS_ROOT"] = override
                result = subprocess.run([str(CONFIG.cli), "main.py"], input=b"", cwd=self.project,
                                        env=env, capture_output=True, timeout=10, check=False)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, b"")
                self.assertTrue(result.stderr)
                self.assertFalse((self.project / "sentinel").exists())
                self.assertFalse(list(self.output.iterdir()))

    def test_joint_output_budget_and_utf8_boundaries(self):
        self.source("import sys\nsys.stdout.write('😀'*40000)\nsys.stderr.write('z'*20000)\n")
        process, frames = self.invoke()
        self.assertEqual(process.returncode, 0)
        self.assertTrue(frames[-1]["outputTruncated"])
        stdout = self.text(frames)
        stderr = self.text(frames, "stderr")
        retained = len(stdout.encode()) + len(stderr.encode())
        # The program writes stdout long before stderr, so stdout alone fills the
        # shared budget at a whole-scalar boundary and stderr never gets a slot.
        self.assertEqual(len(stdout.encode()), 131072)
        self.assertEqual(stdout, "\U0001f600" * 32768)
        self.assertEqual(stderr, "")
        self.assertEqual(retained, 131072)

    def test_raw_stdin_cap_eof_timeout_and_runtime_timeout(self):
        self.source("import sys\nprint(len(sys.stdin.buffer.read()))\n")
        process, frames = self.invoke(stdin=b"x" * 1048576)
        self.assertEqual(process.returncode, 0)
        self.assertEqual(self.text(frames), "1048576\n")
        self.rejected(stdin=b"x" * 1048577)
        self.source("while True: pass\n")
        self.request["timeoutMs"] = 1000
        process, frames = self.invoke()
        self.assertEqual(process.returncode, 124)
        self.assertEqual(frames[-1]["code"], "timeout")
        self.source("open('sentinel','w').close()")
        self.save_request()
        child = subprocess.Popen([str(CONFIG.driver), "--qfli-request", str(self.request_file)],
                                 stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                 cwd=self.project, env=self.env)
        try:
            child.wait(timeout=8)
            child.stdin.close()
            data = subprocess.CompletedProcess(child.args, child.returncode,
                                               child.stdout.read(), child.stderr.read())
            frames = self.frames(data)
            self.assertEqual(child.returncode, 124)
            self.assertFalse((self.project / "sentinel").exists())
        finally:
            if child.poll() is None:
                child.kill()
                child.wait()
            child.stdin.close()
            child.stdout.close()
            child.stderr.close()

    def test_owned_linux_group_stop_reaps_driver_worker_and_pipe_eof(self):
        # Component fixture only: this is not a Next-UID/signer/device stop proof.
        # Become the orphan reaper so a killed driver's real worker is observed
        # and reaped here, rather than relying on the hosted runner's init.
        libc = ctypes.CDLL(None, use_errno=True)
        previous_subreaper = ctypes.c_int()
        self.assertEqual(libc.prctl(37, ctypes.byref(previous_subreaper), 0, 0, 0), 0,
                         "PR_GET_CHILD_SUBREAPER must succeed")
        self.assertEqual(libc.prctl(36, 1, 0, 0, 0), 0,
                         "PR_SET_CHILD_SUBREAPER must succeed")
        child = None
        handles = []
        owned_group = False
        try:
            self.source("import time\nprint('owned-group-ready')\n"
                        "while True: time.sleep_ms(100)\n")
            self.request["timeoutMs"] = 120000
            self.save_request()
            child = subprocess.Popen(
                [str(CONFIG.driver), "--qfli-request", str(self.request_file)],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                cwd=self.project, env=self.env, start_new_session=True, bufsize=0)
            # Popen returns only after the requested setsid and exec succeed.
            owned_group = True
            handles.append(os.pidfd_open(child.pid))
            self.assertNotEqual(child.pid, os.getpgrp())
            self.assertEqual(os.getpgid(child.pid), child.pid)
            self.assertEqual(os.getsid(child.pid), child.pid)
            child.stdin.close()
            child.stdin = None
            prefix = bytearray()
            pending = bytearray()
            streamed = ""
            deadline = time.monotonic() + 10
            while "owned-group-ready\n" not in streamed:
                remaining = deadline - time.monotonic()
                self.assertGreater(remaining, 0, "real runtime must become ready before stop")
                ready, _, _ = select.select([child.stdout], [], [], remaining)
                self.assertTrue(ready, "real runtime readiness output timed out")
                data = os.read(child.stdout.fileno(), 4096)
                self.assertTrue(data, "driver exited before runtime readiness")
                prefix.extend(data)
                pending.extend(data)
                self.assertLessEqual(len(prefix), 1048576)
                while b"\n" in pending:
                    line, _, rest = pending.partition(b"\n")
                    pending = bytearray(rest)
                    frame = json.loads(line.decode("utf-8", "strict"), object_pairs_hook=closed_object)
                    self.assertNotIn(frame["event"], ("done", "error"))
                    if frame["event"] == "stdout":
                        streamed += frame["text"]
            children = Path("/proc/%d/task/%d/children" % (child.pid, child.pid))
            worker_pids = [int(value) for value in children.read_text().split()]
            self.assertEqual(len(worker_pids), 1, "driver must own exactly one real runtime worker")
            worker = worker_pids[0]
            handles.append(os.pidfd_open(worker))
            self.assertEqual(os.getpgid(worker), child.pid)
            self.assertEqual(os.getsid(worker), child.pid)
            self.assertEqual(select.select(handles, [], [], 0)[0], [],
                             "both exact processes must be alive before group stop")
            os.killpg(child.pid, signal.SIGTERM)
            # communicate() can return only after both captured output pipes reach
            # EOF, including the runtime worker's inherited stderr write handle.
            tail, stderr = child.communicate(timeout=5)
            self.assertEqual(child.returncode, -signal.SIGTERM)
            for handle in handles:
                self.assertEqual(select.select([handle], [], [], 5)[0], [handle],
                                 "every retained process handle must become terminal")
            reaped, status = os.waitpid(worker, 0)
            self.assertEqual(reaped, worker)
            self.assertEqual(os.waitstatus_to_exitcode(status), -signal.SIGTERM)
            with self.assertRaises(ProcessLookupError):
                os.killpg(child.pid, 0)
            owned_group = False  # Both original processes are reaped; never signal again.
            frames = self.frames(subprocess.CompletedProcess(
                child.args, child.returncode, bytes(prefix) + tail, stderr), expect_terminal=False)
            self.assertEqual(self.text(frames), "owned-group-ready\n")
            self.assertFalse(any(frame["event"] in ("done", "error") for frame in frames))
            self.assertEqual(stderr, b"")
        finally:
            try:
                if child is not None:
                    if owned_group:
                        try:
                            os.killpg(child.pid, signal.SIGKILL)
                        except ProcessLookupError:
                            pass
                    elif child.returncode is None:
                        child.kill()
                    if child.returncode is None:
                        child.communicate(timeout=5)
                    # Reap only descendants of the new, owned group on failure.
                    # Popen retains ownership of reaping the driver itself.
                    if owned_group:
                        deadline = time.monotonic() + 5
                        while True:
                            try:
                                pid, _ = os.waitpid(-child.pid, os.WNOHANG)
                            except ChildProcessError:
                                break
                            if pid == 0:
                                if time.monotonic() >= deadline:
                                    self.fail("owned runtime descendants did not terminate")
                                time.sleep(0.01)
            finally:
                if child is not None:
                    for pipe in (child.stdin, child.stdout, child.stderr):
                        if pipe is not None:
                            pipe.close()
                for handle in handles:
                    os.close(handle)
                self.assertEqual(libc.prctl(36, previous_subreaper.value, 0, 0, 0), 0,
                                 "restore child-subreaper state")

    def test_nonzero_exit_parity_and_malformed_bytecode(self):
        for code, expected in ((7, 7), (255, 255), (256, 0), (-1, 255)):
            self.source("import sys\nsys.exit(%d)\n" % code)
            process, frames = self.invoke()
            self.assertEqual(process.returncode, expected)
            self.assertEqual(frames[-1]["event"], "done")
            self.assertEqual(frames[-1]["exitCode"], expected)
        self.source(b"not-bytecode", "bad.mpy")
        self.request["entry"] = "bad.mpy"
        process, frames = self.invoke()
        self.assertNotEqual(process.returncode, 0)
        self.assertTrue(self.text(frames, "stderr"))

    def test_leased_modules_and_raw_cli_parity(self):
        self.source("import base64,sys\nprint(base64.b64encode(b'leased'))\n"
                    "print(sys.argv[1])\nsys.stdout.buffer.write(sys.stdin.buffer.read())\n"
                    "sys.stderr.buffer.write(b'\\xff\\0ERR')\nsys.exit(7)\n")
        child = subprocess.run([str(CONFIG.cli), "main.py", "参数😀"], input=b"x\0y\r\n",
                               cwd=self.project, env=self.env, capture_output=True, timeout=10, check=False)
        self.assertEqual(child.returncode, 7)
        self.assertEqual(child.stdout, "b'bGVhc2Vk'\n参数😀\nx\0y\r\n".encode())
        self.assertEqual(child.stderr, b"\xff\0ERR")
        self.assertNotIn(b"qfli-toolchain/1", child.stdout)
        version = subprocess.run([str(CONFIG.cli), "--version"], input=b"", cwd=self.project,
                                 env=self.env, capture_output=True, timeout=10, check=False)
        self.assertEqual(version.returncode, 0)
        self.assertIn(b"MicroPython", version.stdout)
        for argv in ([], ["-c", "print(1)"], ["-m", "module"], ["--unknown"], ["main.txt"]):
            with self.subTest(argv=argv):
                result = subprocess.run([str(CONFIG.cli)] + argv, input=b"", cwd=self.project,
                                        env=self.env, capture_output=True, timeout=10, check=False)
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(result.stdout)
        # The CLI never advertises an interactive REPL or a stdin-only command.
        for stdin in (b"print(1)\n", b""):
            with self.subTest(repl=stdin):
                result = subprocess.run([str(CONFIG.cli)], input=stdin, cwd=self.project,
                                        env=self.env, capture_output=True, timeout=10, check=False)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, b"")
                self.assertTrue(result.stderr.startswith(b"qfli-python: "))
                self.assertLessEqual(len(result.stderr), 4096)

    def test_cli_program_exit_code_and_absolute_entry_boundary(self):
        # An absolute entry inside cwd is the same program; anything else, a
        # prefix sibling or a final symlink, is rejected before the VM starts.
        path = self.source("import sys\nprint(sys.argv[0])\nsys.exit(9)\n", "nested/main.py")
        canonical = str(path.resolve())
        for entry in ("nested/main.py", canonical):
            with self.subTest(entry=entry):
                result = subprocess.run([str(CONFIG.cli), entry, "arg"], input=b"",
                                        cwd=self.project, env=self.env, capture_output=True,
                                        timeout=10, check=False)
                self.assertEqual(result.returncode, 9, result.stderr)
                self.assertEqual(result.stdout, (canonical + "\n").encode())
                self.assertEqual(result.stderr, b"")
        outside = self.root / "outside.py"
        outside.write_text("print('outside')\n", encoding="utf-8")
        for entry in (str(outside), str(self.project) + "-sibling/main.py",
                      str(self.project) + "/../outside.py", "../outside.py"):
            with self.subTest(rejected=entry):
                result = subprocess.run([str(CONFIG.cli), entry], input=b"", cwd=self.project,
                                        env=self.env, capture_output=True, timeout=10, check=False)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, b"")
                self.assertNotIn(b"outside", result.stdout + result.stderr)
        link = self.project / "linked.py"
        link.symlink_to(outside)
        with self.subTest(rejected="link"):
            result = subprocess.run([str(CONFIG.cli), "linked.py"], input=b"", cwd=self.project,
                                    env=self.env, capture_output=True, timeout=10, check=False)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, b"")

    def test_cli_diagnostics_settle_with_bounded_prefix_and_status(self):
        # The adapter owns its own diagnostic contract now: a usage refusal ends
        # with the exact qfli-python prefix, one trailing newline and status 2,
        # and a missing lease root is refused the same way before any VM start.
        usage = ([], ["-c"], ["--help"], ["main.txt"])
        for argv in usage:
            with self.subTest(argv=str(argv)[:20]):
                result = subprocess.run([str(CONFIG.cli)] + argv, input=b"", cwd=self.project,
                                        env=self.env, capture_output=True, timeout=10, check=False)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(result.stdout, b"")
                self.assertTrue(result.stderr.startswith(b"qfli-python: "), result.stderr)
                self.assertTrue(result.stderr.endswith(b"\n"), result.stderr)
                self.assertLessEqual(len(result.stderr), 4096)
        without_lease = self.env.copy()
        without_lease.pop("QFLI_PYFLOW_ASSETS_ROOT", None)
        result = subprocess.run([str(CONFIG.cli), "main.py"], input=b"", cwd=self.project,
                                env=without_lease, capture_output=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(result.stdout, b"")
        self.assertEqual(result.stderr,
                         b"qfli-python: QFLI_PYFLOW_ASSETS_ROOT must name the verified leased data root\n")

    def test_output_frames_are_character_bounded_and_keep_raw_bytes(self):
        # A frame never splits a UTF-8 scalar and never spans more than 4096
        # encoded bytes. CR and NUL stay literal; LF is escaped, not emitted.
        self.source("import sys\n"
                    "sys.stdout.buffer.write(b'\\r' * 3000)\n"
                    "sys.stdout.write('😀' * 4000)\n"
                    "sys.stdout.buffer.write(b'\\0tail')\n"
                    "sys.stderr.buffer.write(b'\\r' * 2000 + b'\\xff\\nraw')\n")
        process, frames = self.invoke()
        self.assertEqual(process.returncode, 0)
        self.assertFalse(frames[-1]["outputTruncated"])
        stdout = [frame["text"] for frame in frames if frame["event"] == "stdout"]
        stderr = [frame["text"] for frame in frames if frame["event"] == "stderr"]
        for frame in frames:
            if "text" in frame:
                self.assertLessEqual(len(frame["text"].encode("utf-8")), 4096, frame["event"])
        self.assertEqual("".join(stdout), "\r" * 3000 + "😀" * 4000 + "\0tail")
        self.assertEqual("".join(stderr), "\r" * 2000 + "\ufffd\nraw")
        # Whole scalars only: valid UTF-8 output never acquires a replacement.
        self.assertNotIn("\ufffd", "".join(stdout))
        # One JSONL record per line; the payload LF is escaped inside the value.
        self.assertEqual(process.stdout.count(b"\n"), len(frames))
        for line in process.stdout.splitlines(keepends=True):
            parsed = json.loads(line.decode("utf-8", "strict"),
                                object_pairs_hook=closed_object)
            self.assertEqual(parsed["sessionId"], self.request["sessionId"])

    def test_output_budget_keeps_exit_status_and_reports_truncation(self):
        # A program that overruns the retained budget still completes, and the
        # terminal reports its own exit status with explicit truncation.
        self.source("import sys\nsys.stdout.write('x' * 400000)\n"
                    "sys.stderr.write('y' * 200000)\nsys.exit(3)\n")
        process, frames = self.invoke()
        self.assertEqual(process.returncode, 3, frames[-1:])
        self.assertEqual(frames[-1]["event"], "done")
        self.assertEqual(frames[-1]["exitCode"], 3)
        self.assertTrue(frames[-1]["outputTruncated"])
        self.assertNotIn("code", frames[-1])
        retained = len(self.text(frames).encode()) + len(self.text(frames, "stderr").encode())
        self.assertEqual(retained, 131072)

    def test_cli_writes_every_byte_without_a_retained_budget(self):
        # The command adapter writes to the real streams and applies no retained
        # budget, so large output and its status pass through unchanged.
        self.source("import sys\nsys.stdout.write('r' * 400000)\nsys.stderr.write('e' * 8)\n"
                    "sys.exit(7)\n")
        result = subprocess.run([str(CONFIG.cli), "main.py"], input=b"", cwd=self.project,
                                env=self.env, capture_output=True, timeout=30, check=False)
        self.assertEqual(result.returncode, 7)
        self.assertEqual(result.stdout, b"r" * 400000)
        self.assertEqual(result.stderr, b"e" * 8)

    def test_huge_single_line_stays_valid_jsonl(self):
        # A program well past the retained budget still finishes normally; every
        # emitted record stays valid JSON and the exact status reaches done.
        self.source("import sys\n"
                    "for _ in range(60):\n"
                    "    sys.stdout.write('z' * 3000 + '\\n')\n"
                    "print('after')\nsys.exit(5)\n")
        process, frames = self.invoke()
        self.assertEqual(process.returncode, 5)
        self.assertEqual(frames[-1]["event"], "done")
        self.assertEqual(frames[-1]["exitCode"], 5)
        self.assertTrue(frames[-1]["outputTruncated"])
        for line in process.stdout.splitlines(keepends=True):
            self.assertLessEqual(len(line), 65536)
            json.loads(line.decode("utf-8", "strict"), object_pairs_hook=closed_object)

    def test_bytecode_compile_then_run_twice_is_byte_identical(self):
        # Repeated compilation of one source must produce one pair of exact bytes;
        # a source-free .mpy rerun keeps argv, stdin bytes and exit status.
        self.source("import sys\nprint('rerun')\nimport base64\n"
                    "print(base64.b64encode(sys.stdin.buffer.read()))\n"
                    "print(sys.argv[1])\nsys.exit(4)\n")
        self.request["action"] = "compile"
        digests = []
        for number in range(2):
            with self.subTest(compile=number):
                process, frames = self.invoke()
                self.assertEqual(process.returncode, 0)
                artifacts = [frame["artifact"] for frame in frames
                             if frame["event"] == "artifact"]
                self.assertEqual(len(artifacts), 1)
                data = (self.output / "program.mpy").read_bytes()
                self.assertEqual(artifacts[0]["sha256"], hashlib.sha256(data).hexdigest())
                digests.append(artifacts[0]["sha256"])
                (self.project / ("rerun-%d.mpy" % number)).write_bytes(data)
                (self.output / "program.mpy").unlink()
        self.assertEqual(digests[0], digests[1], "repeated compilation must be deterministic")
        self.assertEqual((self.project / "rerun-0.mpy").read_bytes(),
                         (self.project / "rerun-1.mpy").read_bytes())
        self.request.update(action="run", argv=["参数😀", ""], stdinPresent=True)
        for number in range(2):
            with self.subTest(rerun=number):
                self.request["entry"] = "rerun-%d.mpy" % number
                process, frames = self.invoke(stdin=b"leased\0bytes")
                # The program's own nonzero status survives bytecode rerun.
                self.assertEqual(process.returncode, 4, frames)
                self.assertEqual(frames[-1]["event"], "done")
                self.assertEqual(frames[-1]["exitCode"], 4)
                self.assertEqual(self.text(frames),
                                 "rerun\nb'bGVhc2VkAGJ5dGVz'\n参数😀\n")
                self.assertEqual(self.text(frames, "stderr"), "")

    def test_escaped_semantic_nul_matrix_is_correlated(self):
        self.source("open('sentinel','w').close()\n")
        encoded = json.dumps(self.request, separators=(",", ":")).encode()
        # Escaped NUL decodes to a length-bearing string, so it must survive JSON
        # parsing and fail semantic validation after accepted.
        for value in ("main.py\0", "\0main.py", "main\0.py"):
            for key in ("entry", "argv"):
                with self.subTest(key=key, value=repr(value)):
                    request = copy.deepcopy(self.request)
                    request[key] = [value] if key == "argv" else value
                    frames = self.rejected(request)
                    self.assertEqual([frame["event"] for frame in frames],
                                     ["accepted", "error"])
                    self.assertEqual(frames[-1]["code"], "bad_request")
                    self.assertEqual(frames[-1]["exitCode"], 1)
                    self.assertFalse((self.project / "sentinel").exists())
                    self.assertFalse(list(self.output.iterdir()))
            with self.subTest(key="argv", escaped=True, value=repr(value)):
                # Exactly one argument, spelled only with escapes; no other byte moves.
                raw = replace_field_value(
                    encoded, "argv", ("[\"" + escaped(value) + "\"]").encode("utf-8"))
                self.assertIn(b"\\u0000", raw)
                self.assertEqual(json.loads(raw)["argv"], [value])
                frames = self.rejected(raw=raw)
                self.assertEqual([frame["event"] for frame in frames], ["accepted", "error"])
                self.assertEqual(frames[-1]["code"], "bad_request")
        # A literal NUL byte is invalid JSON, so it has no accepted envelope.
        for value in (b"main.py\x00", b"\x00main.py", b"main\x00.py"):
            with self.subTest(raw_nul=value):
                self.assertIn(b'"main.py"', encoded)
                raw = encoded.replace(b'"main.py"', b'"' + value + b'"', 1)
                self.assertEqual(self.rejected(raw=raw), [])
                self.assertFalse((self.project / "sentinel").exists())
        # The same decoded NUL in protocol/session/lease is preaccept, not semantic.
        for key in ("protocol", "sessionId"):
            with self.subTest(preaccept=key):
                raw = escaped_field(encoded, key, self.request[key] + "\0")
                self.assertIn(b"\\u0000", raw)
                self.assertEqual(self.rejected(raw=raw), [])
        escaped_lease = replace_field_value(
            encoded, "packageName", b"\\u0000" + self.lease["packageName"].encode())
        self.assertIn(b"\\u0000", escaped_lease)
        self.assertEqual(self.rejected(raw=escaped_lease), [])
        self.assertFalse(list(self.output.iterdir()))

    def test_cli_reads_bytes_already_buffered_behind_a_closed_writer(self):
        # The writer closes before the CLI starts, so the descriptor is already
        # hung up while unread bytes remain. Those bytes must still reach the
        # program, and the CLI must finish on its own instead of polling forever.
        self.source("import sys\nsys.stdout.buffer.write(sys.stdin.buffer.read(4096))\n"
                    "sys.exit(11)\n")
        payload = (b"A\0B\r\n" * 1024)[:4096]
        read_end, write_end = os.pipe()
        try:
            self.assertEqual(os.write(write_end, payload), len(payload))
            os.close(write_end)
            write_end = None
            with os.fdopen(read_end, "rb") as reader:
                read_end = None
                child = subprocess.run([str(CONFIG.cli), "main.py", "参数😀"],
                                       stdin=reader, cwd=self.project, env=self.env,
                                       capture_output=True, timeout=10, check=False)
        finally:
            for handle in (read_end, write_end):
                if handle is not None:
                    os.close(handle)
        self.assertEqual(child.returncode, 11, child.stderr)
        self.assertEqual(child.stdout, payload)
        self.assertEqual(child.stderr, b"")

    def test_sha_boundary_vectors_against_hashlib(self):
        binary = CONFIG.driver.parent / "qfli_toolchain_primitives_test"
        self.assertTrue(binary.is_file(), "build QFLI_TOOLCHAIN_BUILD_TESTS=ON on the runner")
        subprocess.run([str(binary)], check=True, timeout=20, env=self.env)
        for size in (0, 1, 55, 56, 63, 64, 65, 127, 128, 1000000):
            digest = subprocess.check_output([str(binary), "--hash-a", str(size)],
                                             env=self.env, timeout=20).decode().strip()
            self.assertEqual(digest, hashlib.sha256(b"a" * size).hexdigest())


def main():
    global CONFIG
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("driver", "cli", "runtime", "assets"):
        parser.add_argument("--" + option, required=True, type=lambda p: Path(p).resolve(strict=True))
    CONFIG, rest = parser.parse_known_args()
    if not sys.platform.startswith("linux"):
        parser.error("Run this real POSIX corpus on a GitHub-hosted Linux runner")
    if not CONFIG.assets.is_dir() or not (CONFIG.assets / "base64.py").is_file():
        parser.error("--assets must be the exact leased Python module root containing base64.py")
    # Load the same imported binary explicitly: no fallback to an installed interpreter.
    runtime = ctypes.CDLL(str(CONFIG.runtime))
    runtime.qfli_py_version.restype = ctypes.c_char_p
    if not runtime.qfli_py_version():
        parser.error("The supplied real runtime has no version")
    unittest.main(argv=[sys.argv[0]] + rest, verbosity=2)


if __name__ == "__main__":
    main()
