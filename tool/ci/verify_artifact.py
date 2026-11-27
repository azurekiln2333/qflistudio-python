#!/usr/bin/env python3
"""Verify every artifact member on a hosted runner without downloading locally."""

import hashlib
import json
from pathlib import Path
import re
import sys


def verify_checksums(directory):
    root = Path(directory).resolve()
    listed = set()
    members = []
    for line in (root / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        match = re.fullmatch(r"([0-9a-f]{64}) [ *](.+)", line)
        if not match:
            raise ValueError("Malformed checksum line")
        expected, name = match.groups()
        path = (root / name).resolve()
        if not path.is_relative_to(root) or not path.is_file() or name in listed:
            raise ValueError("Unsafe or repeated checksum member")
        digest = hashlib.sha256()
        size = 0
        with path.open("rb") as stream:
            while chunk := stream.read(1024 * 1024):
                digest.update(chunk)
                size += len(chunk)
        if digest.hexdigest() != expected:
            raise ValueError(f"Checksum mismatch: {name}")
        listed.add(name)
        members.append({"name": name, "sha256": expected, "bytes": size})
    actual = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file() and p.name != "SHA256SUMS"}
    if not listed or listed != actual:
        raise ValueError("Checksums do not cover the complete artifact")
    return members


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: verify_artifact.py <artifact-dir>")
    print(json.dumps({"checksum_verification": "passed", "members": verify_checksums(sys.argv[1])}, sort_keys=True))
