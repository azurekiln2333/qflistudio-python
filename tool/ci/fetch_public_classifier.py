#!/usr/bin/env python3
"""Fetch the pinned public classifier source pair on a hosted runner.

This helper is limited to public GitHub Contents and commit metadata. It
verifies immutable source identity before writing the two execution files and
never executes or canonicalizes the classifier.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
from urllib import error as urllib_error
from urllib import request as urllib_request


REPOSITORY = "azurekiln2333/qflistudio-signing-tools"
REPOSITORY_ID = 1482418527
OWNER_ID = 43383580
COMMIT_SHA = "a41ff44c81426da2fd8f0ace5d152984e6bbad8c"

API_ROOT = "https://api.github.com"
USER_AGENT = "qfli-python-public-classifier-fetch/1"
REQUEST_TIMEOUT_SECONDS = 20
READ_CHUNK_BYTES = 64 * 1024
MAX_REPOSITORY_RESPONSE_BYTES = 256 * 1024
MAX_COMMIT_RESPONSE_BYTES = 512 * 1024
MAX_CONTENTS_RESPONSE_BYTES = 2 * 1024 * 1024
MAX_CONTENT_BYTES = 1024 * 1024
MAX_METADATA_BYTES = 64 * 1024

FORMAT = "qfli-public-classifier-source/1"

# Git blob IDs are SHA-1 over b"blob <size>\\0" plus the raw file bytes.
SOURCES = (
    {
        "path": "scripts/android_signing.py",
        "blobSha1": "e67af3ffe94ace80e3a53cfe587f4355929f9ec0",
        "size": 32241,
        "sha256": "0676d17520a6b9bb292baaf865cc42d60fea7dacdf5f37dd46ff6903d88de595",
    },
    {
        "path": "scripts/VerifiedJarMetadata.java",
        "blobSha1": "9303eae8579e2c4beab91a93c64c49a9612d5e15",
        "size": 7273,
        "sha256": "dfcac1891adde25a6fadcbe26e27863fa3f9429cba325132d7aaf790336ec037",
    },
)


class FetchError(RuntimeError):
    """A public source identity, transport, or filesystem invariant failed."""


class _NoRedirect(urllib_request.HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, new_url):  # type: ignore[override]
        raise FetchError("GitHub API redirect is not allowed")


OPENER = urllib_request.build_opener(_NoRedirect())


def _strict_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise FetchError("GitHub API returned duplicate JSON keys")
        result[key] = value
    return result


def _json_object(data: bytes, label: str) -> dict[str, object]:
    try:
        value = json.loads(data.decode("utf-8"), object_pairs_hook=_strict_object)
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
        raise FetchError(f"{label} returned invalid JSON") from exc
    if not isinstance(value, dict):
        raise FetchError(f"{label} returned a non-object")
    return value


def _read_bounded(response: object, limit: int, label: str) -> bytes:
    headers = getattr(response, "headers", None)
    content_length = headers.get("Content-Length") if headers is not None else None
    if content_length is not None:
        try:
            if int(content_length) > limit:
                raise FetchError(f"{label} response exceeds the bounded size")
        except ValueError as exc:
            raise FetchError(f"{label} returned an invalid Content-Length") from exc

    chunks: list[bytes] = []
    total = 0
    read = getattr(response, "read")
    while True:
        chunk = read(READ_CHUNK_BYTES)
        if not chunk:
            break
        total += len(chunk)
        if total > limit:
            raise FetchError(f"{label} response exceeds the bounded size")
        chunks.append(chunk)
    return b"".join(chunks)


def _get_json(url: str, limit: int, label: str) -> dict[str, object]:
    request = urllib_request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": USER_AGENT,
            "X-GitHub-Api-Version": "2022-11-28",
        },
        method="GET",
    )
    try:
        with OPENER.open(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
            if getattr(response, "status", None) != 200:
                raise FetchError(f"{label} returned HTTP status {response.status}")
            body = _read_bounded(response, limit, label)
    except FetchError:
        raise
    except urllib_error.HTTPError as exc:
        raise FetchError(f"{label} returned HTTP status {exc.code}") from exc
    except (urllib_error.URLError, TimeoutError, OSError) as exc:
        raise FetchError(f"{label} request failed") from exc
    return _json_object(body, label)


def _require_text(value: object, label: str) -> str:
    if not isinstance(value, str) or not value:
        raise FetchError(f"{label} is missing or invalid")
    return value


def _verify_repository() -> dict[str, object]:
    repository = _get_json(
        f"{API_ROOT}/repos/{REPOSITORY}",
        MAX_REPOSITORY_RESPONSE_BYTES,
        "repository endpoint",
    )
    owner = repository.get("owner")
    if (
        repository.get("full_name") != REPOSITORY
        or repository.get("id") != REPOSITORY_ID
        or repository.get("private") is not False
        or not isinstance(owner, dict)
        or owner.get("id") != OWNER_ID
    ):
        raise FetchError("public repository identity does not match the freeze")
    return {
        "fullName": REPOSITORY,
        "repositoryId": REPOSITORY_ID,
        "ownerId": OWNER_ID,
        "private": False,
    }


def _verify_commit(repository: dict[str, object]) -> dict[str, object]:
    commit_url = f"{API_ROOT}/repos/{REPOSITORY}/commits/{COMMIT_SHA}"
    commit = _get_json(
        commit_url,
        MAX_COMMIT_RESPONSE_BYTES,
        "commit endpoint",
    )
    if commit.get("sha") != COMMIT_SHA or commit.get("url") != commit_url:
        raise FetchError("commit endpoint identity does not match the freeze")
    commit_repository = commit.get("repository")
    if commit_repository is not None:
        if (
            not isinstance(commit_repository, dict)
            or commit_repository.get("full_name") != REPOSITORY
            or commit_repository.get("id") != REPOSITORY_ID
        ):
            raise FetchError("commit endpoint repository identity does not match the freeze")
        commit_owner = commit_repository.get("owner")
        if not isinstance(commit_owner, dict) or commit_owner.get("id") != OWNER_ID:
            raise FetchError("commit endpoint owner does not match the freeze")
    return {
        "endpoint": commit_url,
        "sha": COMMIT_SHA,
        "repositoryId": repository["repositoryId"],
        "ownerId": repository["ownerId"],
    }


def _git_blob_sha1(data: bytes) -> str:
    header = f"blob {len(data)}\0".encode("ascii")
    return hashlib.sha1(header + data).hexdigest()


def _fetch_source(source: dict[str, object]) -> bytes:
    path = _require_text(source.get("path"), "source path")
    url = f"{API_ROOT}/repos/{REPOSITORY}/contents/{path}?ref={COMMIT_SHA}"
    response = _get_json(url, MAX_CONTENTS_RESPONSE_BYTES, f"contents endpoint for {path}")
    if (
        response.get("type") != "file"
        or response.get("path") != path
        or response.get("encoding") != "base64"
        or response.get("sha") != source["blobSha1"]
        or response.get("size") != source["size"]
    ):
        raise FetchError(f"contents identity does not match the freeze for {path}")
    content = response.get("content")
    if not isinstance(content, str):
        raise FetchError(f"contents payload is missing for {path}")
    try:
        encoded = content.replace("\r", "").replace("\n", "")
        data = base64.b64decode(encoded, validate=True)
    except (ValueError, base64.binascii.Error) as exc:
        raise FetchError(f"contents payload is not valid base64 for {path}") from exc
    if len(data) > MAX_CONTENT_BYTES:
        raise FetchError(f"source file exceeds the bounded size for {path}")
    if (
        len(data) != source["size"]
        or _git_blob_sha1(data) != source["blobSha1"]
        or hashlib.sha256(data).hexdigest() != source["sha256"]
    ):
        raise FetchError(f"source bytes do not match the freeze for {path}")
    return data


def _identity(info: os.stat_result) -> tuple[int, int]:
    return info.st_dev, info.st_ino


def _lstat(path: Path) -> os.stat_result | None:
    try:
        return os.lstat(path)
    except FileNotFoundError:
        return None
    except OSError as exc:
        raise FetchError(f"cannot inspect path: {path}") from exc


def _reject_symlink_components(path: Path, *, allow_missing: bool) -> None:
    current = Path(os.path.abspath(os.fspath(path))).anchor
    for part in Path(os.path.abspath(os.fspath(path))).parts[1:]:
        current = os.path.join(current, part)
        info = _lstat(Path(current))
        if info is None:
            if allow_missing:
                continue
            raise FetchError(f"path component is missing: {current}")
        if stat.S_ISLNK(info.st_mode):
            raise FetchError(f"path component is a symlink: {current}")


def _require_output_dir(path: Path) -> None:
    _reject_symlink_components(path, allow_missing=True)
    info = _lstat(path)
    if info is None:
        try:
            path.mkdir(mode=0o700, parents=True, exist_ok=False)
        except OSError as exc:
            raise FetchError("cannot create output directory") from exc
        info = _lstat(path)
    if info is None or stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
        raise FetchError("output directory must be a non-symlink directory")


def _require_absent(path: Path, label: str) -> None:
    if _lstat(path) is not None:
        raise FetchError(f"{label} already exists")


def _is_inside(path: Path, directory: Path) -> bool:
    try:
        path.resolve(strict=False).relative_to(directory.resolve(strict=True))
        return True
    except (OSError, ValueError):
        return False


def _prepare_paths(output_dir: Path, metadata: Path) -> list[Path]:
    _require_output_dir(output_dir)
    _reject_symlink_components(metadata.parent, allow_missing=False)
    if _is_inside(metadata, output_dir):
        raise FetchError("metadata path must be outside the source directory")
    metadata_parent = metadata.parent
    parent_info = _lstat(metadata_parent)
    if (
        parent_info is None
        or stat.S_ISLNK(parent_info.st_mode)
        or not stat.S_ISDIR(parent_info.st_mode)
    ):
        raise FetchError("metadata parent must be an existing non-symlink directory")
    _require_absent(metadata, "metadata output")

    scripts_dir = output_dir / "scripts"
    scripts_info = _lstat(scripts_dir)
    if scripts_info is None:
        try:
            scripts_dir.mkdir(mode=0o700)
        except OSError as exc:
            raise FetchError("cannot create source directory") from exc
        scripts_info = _lstat(scripts_dir)
    if (
        scripts_info is None
        or stat.S_ISLNK(scripts_info.st_mode)
        or not stat.S_ISDIR(scripts_info.st_mode)
    ):
        raise FetchError("source directory must be a non-symlink directory")

    targets = [output_dir / str(source["path"]) for source in SOURCES]
    for target in targets:
        _require_absent(target, f"source output {target}")
    return targets


def _write_exclusive(path: Path, data: bytes) -> None:
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0)
    descriptor = -1
    created_identity: tuple[int, int] | None = None
    try:
        descriptor = os.open(path, flags, 0o600)
        created_identity = _identity(os.fstat(descriptor))
        # Windows does not expose POSIX mode bits or os.fchmod.
        if os.name == "posix":
            os.fchmod(descriptor, 0o600)
        view = memoryview(data)
        while view:
            written = os.write(descriptor, view)
            if written <= 0:
                raise OSError("short write")
            view = view[written:]
        os.fsync(descriptor)
    except OSError as exc:
        if descriptor >= 0:
            try:
                os.close(descriptor)
            except OSError:
                pass
            descriptor = -1
        if created_identity is not None:
            try:
                current = path.lstat()
                if _identity(current) == created_identity and stat.S_ISREG(current.st_mode):
                    path.unlink()
            except OSError:
                pass
        raise FetchError(f"cannot write output: {path}") from exc
    finally:
        if descriptor >= 0:
            try:
                os.close(descriptor)
            except OSError:
                pass
    info = _lstat(path)
    if (
        info is None
        or stat.S_ISLNK(info.st_mode)
        or not stat.S_ISREG(info.st_mode)
        or (os.name == "posix" and (info.st_mode & 0o777) != 0o600)
    ):
        try:
            if created_identity is not None:
                current = path.lstat()
                if _identity(current) == created_identity and stat.S_ISREG(current.st_mode):
                    path.unlink()
        except OSError:
            pass
        raise FetchError(f"output is not a regular file with required permissions: {path}")


def _metadata(repository: dict[str, object], commit: dict[str, object]) -> dict[str, object]:
    return {
        "format": FORMAT,
        "frozen": True,
        "transport": "github-public-contents-api",
        "repository": repository,
        "commit": commit,
        "sourceCount": len(SOURCES),
        "files": [
            {
                "path": source["path"],
                "blobSha1": source["blobSha1"],
                "size": source["size"],
                "sha256": source["sha256"],
            }
            for source in SOURCES
        ],
    }


def _write_metadata(path: Path, value: dict[str, object]) -> None:
    try:
        encoded = (
            json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
            .encode("utf-8")
            + b"\n"
        )
    except (TypeError, ValueError, UnicodeError) as exc:
        raise FetchError("metadata cannot be serialized") from exc
    if len(encoded) > MAX_METADATA_BYTES:
        raise FetchError("metadata exceeds the bounded size")
    _write_exclusive(path, encoded)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--metadata", required=True, type=Path)
    args = parser.parse_args(argv)
    created: list[Path] = []
    try:
        output_dir = args.output_dir
        metadata_path = args.metadata
        targets = _prepare_paths(output_dir, metadata_path)
        repository = _verify_repository()
        commit = _verify_commit(repository)
        payloads = [_fetch_source(source) for source in SOURCES]
        for target, payload in zip(targets, payloads):
            _write_exclusive(target, payload)
            created.append(target)
        _write_metadata(metadata_path, _metadata(repository, commit))
        created.append(metadata_path)
    except (FetchError, OSError) as exc:
        for path in reversed(created):
            try:
                path.unlink()
            except OSError:
                pass
        print(f"public classifier fetch failed: {exc}", file=sys.stderr)
        return 1
    print(
        f"Fetched {len(SOURCES)} frozen classifier source files at {COMMIT_SHA}; "
        f"metadata={metadata_path}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
