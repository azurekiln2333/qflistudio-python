#!/usr/bin/env python3
"""Verify raw bytes for the bundled Python stdlib assets on hosted runners."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sys


MAX_ASSETS = 4096
MAX_ASSET_BYTES = 2 * 1024 * 1024


def _linked(path: Path) -> bool:
    return path.is_symlink() or path.is_junction()


def _read_asset(assets: Path, relative: str) -> bytes:
    path = assets
    for part in PurePosixPath(relative).parts:
        path = path / part
        if _linked(path):
            raise ValueError("linked asset or parent directory")
    if not path.is_file():
        raise ValueError("missing asset or not a regular file")
    with path.open("rb") as stream:
        data = stream.read(MAX_ASSET_BYTES + 1)
    if len(data) > MAX_ASSET_BYTES:
        raise ValueError("asset exceeds byte limit")
    return data


def verify_assets(root: str | Path) -> list[dict[str, object]]:
    assets = Path(root)
    if _linked(assets):
        raise ValueError("linked asset directory")
    manifest_path = assets / "manifest.json"
    if _linked(manifest_path):
        raise ValueError("linked asset manifest")
    if manifest_path.stat().st_size > MAX_ASSET_BYTES:
        raise ValueError("manifest exceeds byte limit")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if (not isinstance(manifest, dict) or manifest.get("formatVersion") != 1
            or manifest.get("bundleVersion") != "v1"):
        raise ValueError("unsupported bundle schema/version")
    entries = manifest.get("files")
    if not isinstance(entries, list) or not 0 < len(entries) <= MAX_ASSETS:
        raise ValueError("manifest must declare a bounded nonempty asset list")
    declared: dict[str, str] = {}
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError("manifest entry must be an object")
        relative = entry.get("path")
        expected = entry.get("sha256")
        if not isinstance(relative, str) or not isinstance(expected, str):
            raise ValueError("manifest entry must contain path and sha256")
        posix = PurePosixPath(relative)
        if (posix.is_absolute() or any(part in ("", ".", "..") for part in relative.split("/"))
                or any(character in relative for character in ("\\", ":", "\0"))
                or posix.suffix != ".py"):
            raise ValueError(f"unsafe asset path: {relative}")
        if re.fullmatch(r"[0-9a-f]{64}", expected) is None:
            raise ValueError(f"invalid asset digest: {relative}")
        if relative in declared:
            raise ValueError(f"duplicate asset: {relative}")
        declared[relative] = expected

    reports: list[dict[str, object]] = []
    failures: list[str] = []
    for relative, expected in sorted(declared.items()):
        report: dict[str, object] = {
            "path": relative,
            "expected": expected,
            "actual": None,
            "bytes": None,
            "crlf": None,
            "lone_lf": None,
            "lone_cr": None,
        }
        try:
            data = _read_asset(assets, relative)
            crlf = data.count(b"\r\n")
            actual = hashlib.sha256(data).hexdigest()
            report.update(actual=actual, bytes=len(data), crlf=crlf,
                          lone_lf=data.count(b"\n") - crlf,
                          lone_cr=data.count(b"\r") - crlf)
            if actual != expected:
                report["error"] = "asset digest mismatch"
        except (OSError, ValueError) as error:
            report["error"] = str(error)
        reports.append(report)
        print(json.dumps(report, sort_keys=True))
        if "error" in report:
            failures.append(f"{relative}: {report['error']}")

    actual_paths = {
        path.relative_to(assets).as_posix()
        for path in assets.rglob("*.py")
        if path.is_file() or _linked(path)
    }
    extra = sorted(actual_paths - set(declared))
    if extra:
        failures.append(f"unlisted Python assets: {extra}")
    if failures:
        raise ValueError("; ".join(failures))
    return reports


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    if len(args) != 1:
        print("usage: verify_python_assets.py <assets/python_stdlib>", file=sys.stderr)
        return 2
    try:
        verify_assets(args[0])
    except (OSError, ValueError) as error:
        print(f"bundled Python asset verification failed: {error}", file=sys.stderr)
        return 1
    print("bundled Python asset verification passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
