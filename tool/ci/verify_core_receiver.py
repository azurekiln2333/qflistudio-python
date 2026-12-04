#!/usr/bin/env python3
"""Verify the immutable Core OHOS receiver source handoff without writing files."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
from typing import Any

SOURCE_REVISION = "97cad7ed134f6f9f3f1dae00a1a4a51586b4a524"
SOURCE_PATH = "interop/ohos/receiver/v1"
MANIFEST_SHA256 = "075d71ab737c731414a804c094583484210efeb0ddd045df2e9f045a68c497de"
MANIFEST_NAME = "CORE-SOURCE-MANIFEST.json"
DIGEST_NAME = "CORE-SOURCE.sha256"
MANIFEST_LENGTH = 1300
SOURCE_FILES = (
    "capability_codec.ets",
    "event_writer.ets",
    "identity.ets",
    "index.ets",
    "payload_grants.ets",
    "receiver_host.ets",
    "request_codec.ets",
    "session_registry.ets",
    "strict_json.ets",
    "types.ets",
)
DEFAULT_ROOT = Path("interop/shared/core/ohos/receiver/v1")
REPARSE_POINT = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)


class VerificationError(ValueError):
    """The pinned Core source handoff is missing, unsafe, or has drifted."""


def _is_reparse(info: os.stat_result) -> bool:
    return bool(getattr(info, "st_file_attributes", 0) & REPARSE_POINT)


def _lstat(path: Path, label: str) -> os.stat_result:
    try:
        return os.lstat(path)
    except OSError as error:
        detail = error.strerror or type(error).__name__
        raise VerificationError(f"cannot inspect {label}: {detail}") from None


def _absolute_root(root: Path) -> Path:
    try:
        candidate = Path(root)
    except (TypeError, ValueError) as error:
        raise VerificationError(f"invalid receiver root: {error}") from None
    if ".." in candidate.parts:
        raise VerificationError("receiver root must not contain parent traversal")
    if not candidate.is_absolute():
        candidate = Path.cwd() / candidate
    return Path(os.path.abspath(os.fspath(candidate)))


def _check_root_chain(root: Path) -> None:
    # lstat every component: is_dir()/resolve() alone would follow a linked parent.
    components = (*reversed(root.parents), root)
    for component in components:
        info = _lstat(component, "receiver root or parent")
        if stat.S_ISLNK(info.st_mode) or _is_reparse(info):
            raise VerificationError("receiver root or parent is a symlink/reparse point")
        if not stat.S_ISDIR(info.st_mode):
            raise VerificationError("receiver root or parent is not a directory")


def _inventory(root: Path) -> dict[str, os.stat_result]:
    expected = {*SOURCE_FILES, MANIFEST_NAME, DIGEST_NAME}
    entries: dict[str, os.stat_result] = {}
    try:
        with os.scandir(root) as scan:
            for entry in scan:
                name = entry.name
                try:
                    info = entry.stat(follow_symlinks=False)
                except OSError as error:
                    detail = error.strerror or type(error).__name__
                    raise VerificationError(f"cannot inspect entry {name}: {detail}") from None
                if stat.S_ISLNK(info.st_mode) or _is_reparse(info):
                    raise VerificationError(f"linked or reparse entry: {name}")
                if not stat.S_ISREG(info.st_mode):
                    raise VerificationError(f"entry is not a regular file: {name}")
                entries[name] = info
    except OSError as error:
        detail = error.strerror or type(error).__name__
        raise VerificationError(f"cannot list receiver directory: {detail}") from None

    missing = sorted(expected - entries.keys())
    extra = sorted(entries.keys() - expected)
    if missing:
        raise VerificationError("missing required files: " + ", ".join(missing))
    if extra:
        raise VerificationError("unexpected files: " + ", ".join(extra))
    return entries


def _read_file(root: Path, name: str, maximum: int) -> bytes:
    path = root / name
    info = _lstat(path, name)
    if stat.S_ISLNK(info.st_mode) or _is_reparse(info):
        raise VerificationError(f"linked or reparse entry: {name}")
    if not stat.S_ISREG(info.st_mode):
        raise VerificationError(f"entry is not a regular file: {name}")

    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(path, flags)
    except OSError as error:
        detail = error.strerror or type(error).__name__
        raise VerificationError(f"cannot read {name}: {detail}") from None
    try:
        opened = os.fstat(descriptor)
        if not stat.S_ISREG(opened.st_mode) or _is_reparse(opened):
            raise VerificationError(f"entry changed to a non-regular file: {name}")
        with os.fdopen(descriptor, "rb", closefd=False) as stream:
            data = stream.read(maximum + 1)
    except OSError as error:
        detail = error.strerror or type(error).__name__
        raise VerificationError(f"cannot read {name}: {detail}") from None
    finally:
        os.close(descriptor)
    if len(data) > maximum:
        raise VerificationError(f"file exceeds expected size: {name}")
    return data


def _validated_manifest(raw: bytes) -> list[dict[str, Any]]:
    try:
        document = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise VerificationError(f"trusted manifest is invalid JSON: {error}") from None
    if not isinstance(document, dict):
        raise VerificationError("trusted manifest root is not an object")
    if document.get("schema") != 1 or type(document.get("schema")) is not int:
        raise VerificationError("manifest schema does not match the pinned source")
    if document.get("sourceRevision") != SOURCE_REVISION:
        raise VerificationError("manifest source revision does not match the pin")
    if document.get("sourcePath") != SOURCE_PATH:
        raise VerificationError("manifest source path does not match the pin")
    records = document.get("files")
    if not isinstance(records, list) or len(records) != len(SOURCE_FILES):
        raise VerificationError("manifest file count does not match the pinned source")

    by_path: dict[str, dict[str, Any]] = {}
    for record in records:
        if not isinstance(record, dict) or set(record) != {"path", "length", "sha256"}:
            raise VerificationError("manifest contains an invalid file record")
        name = record["path"]
        length = record["length"]
        digest = record["sha256"]
        if not isinstance(name, str) or name not in SOURCE_FILES:
            raise VerificationError("manifest contains an unexpected source path")
        if name in by_path:
            raise VerificationError(f"manifest contains a duplicate source path: {name}")
        if type(length) is not int or length < 0:
            raise VerificationError(f"manifest has an invalid byte length: {name}")
        if not isinstance(digest, str) or len(digest) != 64 or any(
            character not in "0123456789abcdef" for character in digest
        ):
            raise VerificationError(f"manifest has an invalid SHA-256: {name}")
        by_path[name] = record
    if set(by_path) != set(SOURCE_FILES):
        raise VerificationError("manifest source inventory does not match the pin")
    return [by_path[name] for name in SOURCE_FILES]


def verify(root: Path) -> dict[str, Any]:
    """Verify exact pinned bytes and the closed source/provenance inventory."""
    absolute_root = _absolute_root(root)
    _check_root_chain(absolute_root)
    _inventory(absolute_root)

    manifest = _read_file(absolute_root, MANIFEST_NAME, MANIFEST_LENGTH)
    manifest_digest = hashlib.sha256(manifest).hexdigest()
    if len(manifest) != MANIFEST_LENGTH or manifest_digest != MANIFEST_SHA256:
        raise VerificationError("manifest raw bytes do not match the immutable Core pin")

    digest_file = _read_file(absolute_root, DIGEST_NAME, 65)
    expected_digest_file = (MANIFEST_SHA256 + "\n").encode("ascii")
    if digest_file != expected_digest_file:
        raise VerificationError("CORE-SOURCE.sha256 does not match the pinned manifest digest")

    records = _validated_manifest(manifest)
    for record in records:
        name = record["path"]
        content = _read_file(absolute_root, name, record["length"])
        if len(content) != record["length"]:
            raise VerificationError(f"source byte length mismatch: {name}")
        if hashlib.sha256(content).hexdigest() != record["sha256"]:
            raise VerificationError(f"source SHA-256 mismatch: {name}")

    return {
        "sourceRevision": SOURCE_REVISION,
        "sourcePath": SOURCE_PATH,
        "fileCount": len(records),
        "manifestSha256": manifest_digest,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, help="receiver source directory to verify")
    arguments = parser.parse_args(argv)
    if arguments.root is None:
        repository_root = Path(__file__).absolute().parents[2]
        root = repository_root / DEFAULT_ROOT
    else:
        root = arguments.root
    try:
        summary = verify(root)
    except VerificationError as error:
        print(f"Core receiver verification failed: {error}", file=sys.stderr)
        return 1
    print(json.dumps(summary, sort_keys=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
