#!/usr/bin/env python3
"""Inspect an unsigned APP against the separately inspected, same-run HAP.

Run package inspection on a GitHub-hosted runner. No archive is extracted and
no SDK tool is invoked. All HAP payload files must match, including module.json,
assets and every native library. ZIP order, timestamps and compression may vary.
Only pack.info may be replaced by APP packing; validate that metadata separately.
The OpenHarmony packing-tool README documents --replace-pack-info=true:
https://gitcode.com/openharmony/developtools_packing_tool
"""

import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import stat
import sys
import zipfile


def sha256(stream):
    digest = hashlib.sha256()
    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
        digest.update(chunk)
    return digest.hexdigest()


def entries(archive, label):
    """Reject ambiguous ZIP membership and check every entry's CRC."""
    members = {}
    seen = set()
    for entry in archive.infolist():
        name = entry.filename
        path = PurePosixPath(name)
        if (not name or path.is_absolute() or ".." in path.parts
                or "\\" in name or ":" in name
                or path.as_posix() != name.rstrip("/")):
            raise ValueError(f"{label} has an unsafe ZIP entry: {name!r}")
        if name in seen:
            raise ValueError(f"{label} has a duplicate ZIP entry: {name}")
        seen.add(name)
        if stat.S_ISLNK(entry.external_attr >> 16):
            raise ValueError(f"{label} has a linked ZIP entry: {name}")
        if not entry.is_dir():
            members[name] = entry
    if not members:
        raise ValueError(f"{label} is an empty ZIP archive")
    damaged = archive.testzip()
    if damaged:
        raise ValueError(f"{label} entry fails its CRC check: {damaged}")
    return members


def object_value(value, label):
    if not isinstance(value, dict):
        raise ValueError(f"{label} must be a JSON object")
    return value


def read_object(archive, members, name, label):
    if name not in members or members[name].file_size == 0:
        raise ValueError(f"{label} lacks a non-empty {name}")
    try:
        value = json.loads(archive.read(name))
    except (ValueError, UnicodeError) as error:
        raise ValueError(f"{label} has invalid {name}: {error}") from error
    return object_value(value, f"{label} {name}")


def pack_identity(pack, app, bundle_name, label):
    summary = object_value(pack.get("summary"), f"{label} summary")
    packed_app = object_value(summary.get("app"), f"{label} summary.app")
    if packed_app.get("bundleName") != bundle_name:
        raise ValueError(f"{label} bundle name is not {bundle_name!r}")
    version = object_value(packed_app.get("version"), f"{label} version")
    if version.get("code") != app["versionCode"] or version.get("name") != app["versionName"]:
        raise ValueError(f"{label} version differs from the standalone HAP")


def hap_payload(archive, bundle_name, label):
    members = entries(archive, label)
    module = read_object(archive, members, "module.json", label)
    app = object_value(module.get("app"), f"{label} module.json app")
    if app.get("bundleName") != bundle_name:
        raise ValueError(f"{label} bundle name is not {bundle_name!r}")
    if (type(app.get("versionCode")) is not int
            or not isinstance(app.get("versionName"), str) or not app["versionName"]):
        raise ValueError(f"{label} has no valid app version")
    pack = read_object(archive, members, "pack.info", label)
    pack_identity(pack, app, bundle_name, f"{label} pack.info")
    payload = {}
    for name in sorted(members):
        if name != "pack.info":
            with archive.open(name) as stream:
                payload[name] = (members[name].file_size, sha256(stream))
    return payload, app, pack


def require_file(path, label):
    if path.is_symlink() or not path.is_file() or path.stat().st_size == 0:
        raise ValueError(f"{label} is missing, empty or linked: {path}")


def inspect_app(app_path, hap_path, bundle_name):
    """Return compact facts only after APP and embedded-HAP checks pass.

    This supplements, rather than replaces, the workflow's HAP ELF/ABI and
    same-run native LOAD-segment inspection. Payload equality propagates those
    checks to the embedded HAP without accepting a different native library.
    """
    app_path, hap_path = Path(app_path), Path(hap_path)
    require_file(app_path, "APP")
    require_file(hap_path, "Standalone HAP")
    with zipfile.ZipFile(hap_path) as hap:
        expected_payload, app, _ = hap_payload(hap, bundle_name, "Standalone HAP")
    with zipfile.ZipFile(app_path) as archive:
        members = entries(archive, "APP")
        pack = read_object(archive, members, "pack.info", "APP")
        pack_identity(pack, app, bundle_name, "APP pack.info")
        haps = [name for name in members if name.endswith(".hap")]
        if len(haps) != 1 or any(name.endswith(".hsp") for name in members):
            raise ValueError("APP must contain exactly one HAP and no HSP")
        embedded_name = haps[0]
        if members[embedded_name].file_size == 0:
            raise ValueError("APP contains an empty embedded HAP")
        embedded_bytes = archive.read(embedded_name)
        with zipfile.ZipFile(io.BytesIO(embedded_bytes)) as embedded:
            actual_payload, _, embedded_pack = hap_payload(embedded, bundle_name, "Embedded HAP")
        # APP packing replaces the embedded pack.info by default. Require its
        # complete parsed contents to equal the APP's metadata, not just its ID.
        if embedded_pack != pack:
            raise ValueError("Embedded HAP pack.info differs from APP pack.info")
        if expected_payload != actual_payload:
            changed = sorted(name for name in expected_payload.keys() | actual_payload.keys()
                             if expected_payload.get(name) != actual_payload.get(name))
            raise ValueError(f"Embedded HAP payload differs from standalone HAP: {', '.join(changed[:10])}")
        app_entries = len(members)
    with hap_path.open("rb") as stream:
        hap_digest = sha256(stream)
    with app_path.open("rb") as stream:
        app_digest = sha256(stream)
    payload_digest = hashlib.sha256(json.dumps(expected_payload, sort_keys=True).encode("utf-8")).hexdigest()
    return {
        "app_bundle": bundle_name,
        "app_version_code": app["versionCode"],
        "app_version_name": app["versionName"],
        "app_entries": app_entries,
        "app_sha256": app_digest,
        "app_embedded_hap": embedded_name,
        "app_embedded_hap_sha256": hashlib.sha256(embedded_bytes).hexdigest(),
        "app_standalone_hap_sha256": hap_digest,
        "app_hap_payload_entries": len(expected_payload),
        "app_hap_payload_sha256": payload_digest,
        "app_hap_payload": "identical to inspected standalone HAP; all files except validated pack.info",
        "app_pack_info": "bundle and version match HAP; embedded metadata equals APP metadata",
    }


def main(arguments=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("app", type=Path)
    parser.add_argument("hap", type=Path)
    parser.add_argument("bundle_name")
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args(arguments)
    try:
        facts = inspect_app(args.app, args.hap, args.bundle_name)
        text = "".join(f"{key}={value}\n" for key, value in facts.items())
        args.report.write_text(text, encoding="utf-8")
    except (OSError, ValueError, RuntimeError, zipfile.BadZipFile) as error:
        print(f"APP inspection failed: {error}", file=sys.stderr)
        return 1
    print(text, end="")
    print("PASS APP ZIP, bundle, version and embedded HAP payload identity")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
