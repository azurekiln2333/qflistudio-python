#!/usr/bin/env python3
"""Extract PythonTopic code/output pairs from a Dart authoring file and run the
embedded (MicroPython) samples on the real DLL, diffing stdout.

This is a local authoring aid for the 061-120 advanced module; the authoritative
check is tool/verify_python_content.dart. Usage:

  python extract_and_run.py <advanced.dart> <dll> [--cpython] [--ids 61,62]
"""
import argparse
import ctypes
import json
import os
import re
import subprocess
import sys
import tempfile


class Result(ctypes.Structure):
    _fields_ = [
        ("exit_code", ctypes.c_int),
        ("output", ctypes.c_char_p),
        ("error", ctypes.c_char_p),
        ("truncated", ctypes.c_int),
    ]


def load(dll):
    lib = ctypes.CDLL(os.path.abspath(dll))
    lib.qfli_py_run_into.argtypes = [
        ctypes.POINTER(Result), ctypes.c_char_p, ctypes.c_char_p, ctypes.c_int,
        ctypes.c_char_p, ctypes.c_char_p, ctypes.c_int,
    ]
    lib.qfli_py_result_free.argtypes = [ctypes.POINTER(Result)]
    return lib


def run_embedded(lib, project, code, stdin):
    r = Result()
    lib.qfli_py_run_into(
        ctypes.byref(r), code.encode("utf-8"), stdin.encode("utf-8"), 8192,
        project.encode("utf-8"),
        os.path.join(project, "main.py").encode("utf-8"), 0,
    )
    out = r.output.decode("utf-8", "replace") if r.output else ""
    err = r.error.decode("utf-8", "replace") if r.error else ""
    ec = r.exit_code
    lib.qfli_py_result_free(ctypes.byref(r))
    return ec, out, err


def split_topics(src):
    """Return (id, runtime, code, output) for each PythonTopic(...) block."""
    topics = []
    # Find each "PythonTopic(" ... matching by scanning for id: near start.
    # Simpler: split on "\n  PythonTopic(\n".
    parts = re.split(r"\n  PythonTopic\(", src)
    for part in parts[1:]:
        m = re.search(r"\bid:\s*(\d+)", part)
        if not m:
            continue
        tid = int(m.group(1))
        rm = re.search(r"runtime:\s*PythonRuntime\.(\w+)", part)
        runtime = rm.group(1) if rm else "embedded"
        code = extract_string(part, "code")
        output = extract_string(part, "output")
        topics.append((tid, runtime, code, output))
    return topics


def extract_string(part, field):
    # raw triple-quoted r''' ... ''' or regular ''' ... '''
    pat = re.compile(r"\b" + field + r":\s*\n?\s*(r?)'''(.*?)'''", re.S)
    m = pat.search(part)
    if not m:
        pat = re.compile(r"\b" + field + r":\s*\n?\s*(r?)\"\"\"(.*?)\"\"\"", re.S)
        m = pat.search(part)
        if not m:
            raise SystemExit("field %s not found near %s" % (field, part[:80]))
        return m.group(2)
    return m.group(2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dart")
    ap.add_argument("dll")
    ap.add_argument("--ids", default="")
    ap.add_argument("--cpython", action="store_true")
    ap.add_argument("--dump", default="")
    args = ap.parse_args()

    with open(args.dart, encoding="utf-8") as fh:
        src = fh.read()
    topics = split_topics(src)
    if args.ids:
        want = {int(x) for x in args.ids.split(",")}
        topics = [t for t in topics if t[0] in want]

    failures = []
    lib = load(args.dll)
    with tempfile.TemporaryDirectory(prefix="adv_verify_") as project:
        for tid, runtime, code, expected in topics:
            exp = expected.replace("\r\n", "\n").rstrip("\n")
            if runtime == "cpython":
                with tempfile.NamedTemporaryFile(
                    "w", suffix=".py", delete=False, encoding="utf-8"
                ) as fh:
                    fh.write(code)
                    path = fh.name
                proc = subprocess.run(
                    [sys.executable, path], capture_output=True, text=True
                )
                got = proc.stdout.replace("\r\n", "\n").rstrip("\n")
                ec = proc.returncode
                err = proc.stderr
                os.unlink(path)
                tag = "cpython"
            else:
                ec, out, err = run_embedded(lib, project, code, "")
                got = out.replace("\r\n", "\n").rstrip("\n")
                tag = "embedded"
            status = "OK" if (ec == 0 and got == exp) else "FAIL"
            if status == "FAIL":
                failures.append(tid)
            print("[%s] %d (%s) exit=%s" % (status, tid, tag, ec))
            if status == "FAIL":
                print("  expected: %r" % exp)
                print("  actual  : %r" % got)
                if err:
                    print("  error   : %s" % err.strip()[:300])
    print("--- %d topics, %d failures: %s" % (
        len(topics), len(failures), failures))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
