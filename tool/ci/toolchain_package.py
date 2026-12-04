#!/usr/bin/env python3
"""Stage and inspect a hosted Python toolchain APK without publishing it.

This helper never uploads artifacts or downloads inputs. Diagnostic inventories
and checksums are not contract provenance, gate receipts or promotion evidence.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile

APPLICATION_ID = "com.azurekiln.qfli.pyflow.toolchain"
APP_APPLICATION_ID = "com.azurekiln.qfli.pyflow"
PROTOCOL = "qfli-toolchain/1"
ABIS = ("arm64-v8a", "x86_64")
RUNTIME = "libqfli_py.so"
DRIVERS = {
    "libqfli_toolchain.so": "pie",
    "libqfli_python.so": "pie",
}
SYSTEM_NEEDED = {"libc.so", "libm.so", "libdl.so", "liblog.so"}
ANDROID_NS = "http://schemas.android.com/apk/res/android"
ET.register_namespace("android", ANDROID_NS)


class PackageError(Exception):
    """A candidate failed a closed packaging rule."""


def fail(message: str) -> None:
    raise PackageError(message)


def no_duplicates(pairs: list[tuple[str, object]]) -> dict[str, object]:
    value: dict[str, object] = {}
    for key, item in pairs:
        if key in value:
            fail(f"duplicate JSON key: {key}")
        value[key] = item
    return value


def reject_number(_value: str) -> object:
    fail("floating-point and non-finite JSON values are forbidden")


def load_json(path: Path) -> object:
    try:
        value = json.loads(
            path.read_text(encoding="utf-8"),
            object_pairs_hook=no_duplicates,
            parse_float=reject_number,
            parse_constant=reject_number,
        )
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        fail(f"cannot read strict UTF-8 JSON {path}: {error}")
    if _contains_invalid_unicode(value):
        fail(f"JSON values contain an unpaired surrogate: {path}")
    if _contains_nul(value):
        fail(f"JSON values contain a NUL character: {path}")
    return value


def _contains_invalid_unicode(value: object) -> bool:
    if isinstance(value, str):
        return any(0xD800 <= ord(character) <= 0xDFFF for character in value)
    if isinstance(value, list):
        return any(_contains_invalid_unicode(item) for item in value)
    if isinstance(value, dict):
        return any(_contains_invalid_unicode(key) or _contains_invalid_unicode(item)
                   for key, item in value.items())
    return False


def _contains_nul(value: object) -> bool:
    if isinstance(value, str):
        return "\0" in value
    if isinstance(value, list):
        return any(_contains_nul(item) for item in value)
    if isinstance(value, dict):
        return any(_contains_nul(key) or _contains_nul(item)
                   for key, item in value.items())
    return False


def canonical_json(value: object) -> bytes:
    if _contains_invalid_unicode(value):
        fail("canonical JSON values contain an unpaired surrogate")
    if _contains_nul(value):
        fail("canonical JSON values contain a NUL character")
    try:
        text = json.dumps(value, ensure_ascii=False, sort_keys=True,
                          separators=(",", ":"), allow_nan=False)
        encoded = text.encode("utf-8", errors="strict")
    except (TypeError, ValueError, UnicodeError) as error:
        fail(f"value is not canonical UTF-8 JSON: {error}")
    return encoded


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def require_regular(path: Path) -> None:
    if path.is_symlink() or not path.is_file():
        fail(f"expected a no-follow regular file: {path}")


def safe_relative(value: object) -> str:
    if not isinstance(value, str) or not value or len(value.encode("utf-8")) > 240:
        fail("inventory path must contain 1..240 UTF-8 bytes")
    if "\\" in value or ":" in value or "\0" in value or any(ord(ch) < 0x20 or ord(ch) == 0x7f for ch in value):
        fail(f"unsafe inventory path: {value!r}")
    posix = PurePosixPath(value)
    if posix.is_absolute() or any(part in ("", ".", "..") for part in value.split("/")):
        fail(f"unsafe inventory path: {value!r}")
    return posix.as_posix()


def validate_capabilities(path: Path) -> tuple[dict[str, object], bytes, str]:
    value = load_json(path)
    if not isinstance(value, dict) or set(value) != {
        "schema", "protocol", "revision", "language", "languages", "platforms"
    }:
        fail("capability document does not match the closed revision-1 root schema")
    if value["schema"] != 1 or type(value["schema"]) is not int or value["protocol"] != PROTOCOL:
        fail("capability schema or protocol is unsupported")
    if type(value["revision"]) is not int or not 1 <= value["revision"] <= 2147483647:
        fail("capability revision must be a positive signed-32-bit integer")
    languages = value["languages"]
    if (not isinstance(languages, list) or not languages or len(languages) > 16
            or any(not isinstance(item, str) or not item for item in languages)
            or languages != sorted(set(languages)) or value["language"] not in languages):
        fail("capability languages must be unique, sorted and include the primary language")
    platforms = value["platforms"]
    if not isinstance(platforms, dict) or set(platforms) != {"android", "ohos"}:
        fail("capabilities must include exactly Android and OHOS profiles")
    for name, profile in platforms.items():
        if not isinstance(profile, dict) or set(profile) != {
            "actions", "commands", "delivery", "presentation", "nestedPath"
        }:
            fail(f"{name} profile does not match the closed profile schema")
        if (not isinstance(profile["actions"], list) or len(profile["actions"]) > 7
                or not isinstance(profile["commands"], dict)
                or type(profile["nestedPath"]) is not bool):
            fail(f"{name} profile has invalid action, command or PATH data")
        delivery = profile["delivery"]
        presentation = profile["presentation"]
        if (not isinstance(delivery, str) or delivery not in {"jsonl", "final", "none"}
                or not isinstance(presentation, str)
                or presentation not in {"caller", "receiver"}):
            fail(f"{name} profile has an unknown delivery or presentation value")
    android = platforms["android"]
    ohos = platforms["ohos"]
    expected_actions = ["run", "analyze", "compile"]
    if value["language"] != "python" or languages != ["python"]:
        fail("Python capability document must declare only Python")
    if [item.get("action") if isinstance(item, dict) else None for item in android["actions"]] != expected_actions:
        fail("Android profile must preserve the run/analyze/compile action order")
    if android["commands"] != {} or android["delivery"] != "jsonl" or android["presentation"] != "caller" or android["nestedPath"] is not False:
        fail("Android commands, delivery, presentation or nested PATH are not approved")
    if ohos["actions"] != [] or ohos["commands"] != {} or ohos["delivery"] != "none" or ohos["presentation"] != "receiver" or ohos["nestedPath"] is not False:
        fail("OHOS must remain unavailable until its Core receiver is delivered")
    android_actions = android["actions"]
    expected_action_fields = {
        "run": {"action", "languages", "engine", "mode", "inputs", "outputs", "acceptedExtensions", "stdinPolicy", "commands"},
        "analyze": {"action", "languages", "engine", "mode", "inputs", "outputs", "analysisLevel", "acceptedExtensions", "stdinPolicy", "commands"},
        "compile": {"action", "languages", "engine", "mode", "inputs", "outputs", "acceptedExtensions", "stdinPolicy", "commands"},
    }
    for action, expected in zip(android_actions, expected_actions, strict=True):
        if not isinstance(action, dict) or set(action) != expected_action_fields[expected]:
            fail(f"Python {expected} descriptor has unknown or missing fields")
        if (action["action"] != expected or action["languages"] != ["python"]
                or action["engine"] != "micropython-1.24.1-ecfdd5d"
                or action["commands"] != []):
            fail(f"Python {expected} engine, language, action or command claims are unapproved")
    if (android_actions[0]["mode"] != "vm"
            or android_actions[0]["inputs"] != ["source", "micropython-bytecode"]
            or android_actions[0]["outputs"] != []
            or android_actions[0]["acceptedExtensions"] != [".mpy", ".py"]
            or android_actions[0]["stdinPolicy"] != "request-only"):
        fail("Python run descriptor differs from the supported source/bytecode contract")
    if (android_actions[1]["mode"] != "diagnostics"
            or android_actions[1]["analysisLevel"] != "syntax"
            or android_actions[1]["inputs"] != ["source"]
            or android_actions[1]["outputs"] != ["diagnostics"]
            or android_actions[1]["acceptedExtensions"] != [".py"]
            or android_actions[1]["stdinPolicy"] != "none"):
        fail("Python analyze descriptor differs from nonexecuting syntax analysis")
    if (android_actions[2]["mode"] != "artifact"
            or android_actions[2]["inputs"] != ["source"]
            or android_actions[2]["outputs"] != ["micropython-bytecode"]
            or android_actions[2]["acceptedExtensions"] != [".py"]
            or android_actions[2]["stdinPolicy"] != "none"):
        fail("Python compile descriptor differs from nonexecuting bytecode compilation")
    canonical = canonical_json(value)
    if len(canonical) > 16384:
        fail("canonical capability document exceeds 16 KiB")
    return value, canonical, sha256(canonical)


def parse_version(root: Path) -> tuple[str, int]:
    match = re.search(r"^version:\s*([0-9][A-Za-z0-9._-]{0,63})\+([0-9]+)\s*$",
                      (root / "pubspec.yaml").read_text(encoding="utf-8"), re.MULTILINE)
    if not match:
        fail("pubspec.yaml version must contain a release version and numeric build code")
    version, code_text = match.groups()
    code = int(code_text)
    if not 1 <= code <= 2100000000:
        fail("Android version code must be within 1..2100000000")
    return version, code


def validate_stdlib(source: Path) -> tuple[dict[str, object], list[str]]:
    if source.is_symlink() or not source.is_dir():
        fail("stdlib input must be a no-follow directory")
    manifest_path = source / "manifest.json"
    require_regular(manifest_path)
    manifest = load_json(manifest_path)
    if not isinstance(manifest, dict) or manifest.get("formatVersion") != 1 or manifest.get("bundleVersion") != "v1":
        fail("stdlib manifest schema or bundle version is unsupported")
    modules = manifest.get("modules")
    if not isinstance(modules, list) or len(modules) != 10:
        fail("the leased Python stdlib must contain exactly ten hash-inventoried modules")
    declared: dict[str, str] = {}
    for module in modules:
        if not isinstance(module, dict) or not isinstance(module.get("files"), list):
            fail("stdlib module record is malformed")
        for item in module["files"]:
            if not isinstance(item, dict):
                fail("stdlib file record is malformed")
            relative = safe_relative(item.get("path"))
            digest = item.get("sha256")
            if not relative.endswith(".py") or not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest) or relative in declared:
                fail("stdlib module file path or digest is invalid or duplicated")
            declared[relative] = digest
    expected_modules = {
        "base64.py", "bisect.py", "contextlib.py", "copy.py", "csv.py",
        "functools.py", "itertools.py", "statistics.py", "string.py", "textwrap.py",
    }
    if set(declared) != expected_modules:
        fail("stdlib manifest does not inventory the ten approved MicroPython modules")
    actual_py: set[str] = set()
    for item in source.rglob("*.py"):
        require_regular(item)
        actual_py.add(item.relative_to(source).as_posix())
    if actual_py != set(declared):
        fail("stdlib Python files do not exactly match the ten-module inventory")
    for relative, expected in declared.items():
        path = source / relative
        require_regular(path)
        if sha256_file(path) != expected:
            fail(f"stdlib module SHA-256 mismatch: {relative}")
    files = []
    for item in sorted(source.rglob("*")):
        if item.is_symlink():
            fail(f"stdlib bundle contains a link: {item.relative_to(source)}")
        relative = item.relative_to(source).as_posix()
        if item.is_file():
            files.append(relative)
        elif item.is_dir():
            fail(f"stdlib bundle contains an unapproved directory: {relative}")
        else:
            fail(f"stdlib bundle contains a nonregular entry: {relative}")
    expected_bundle_files = expected_modules | {
        "LICENSE-micropython-lib.txt", "LICENSE-qfli.txt", "PROVENANCE.md",
        "manifest.json", "upstream.json",
    }
    if set(files) != expected_bundle_files:
        fail("stdlib lease must contain the ten modules and exact five inventoried metadata/license files")
    return manifest, files


def zip_entries(archive: zipfile.ZipFile) -> dict[str, zipfile.ZipInfo]:
    entries: dict[str, zipfile.ZipInfo] = {}
    for info in archive.infolist():
        name = info.filename
        if name in entries:
            fail(f"duplicate APK ZIP member: {name}")
        if (name.startswith("/") or "\\" in name or "\0" in name
                or any(ord(char) < 0x20 or ord(char) == 0x7f for char in name)
                or any(part in ("", ".", "..") for part in name.rstrip("/").split("/"))):
            fail(f"unsafe APK ZIP member: {name}")
        entries[name] = info
    return entries


def stage(args: argparse.Namespace) -> None:
    root = Path(__file__).resolve().parents[2]
    version, version_code = parse_version(root)
    if args.version != version or args.version_code != version_code:
        fail("explicit candidate version differs from pubspec.yaml")
    capabilities, canonical, capability_hash = validate_capabilities(Path(args.capabilities))
    source = Path(args.stdlib)
    if source.is_symlink():
        fail("stdlib input root must not be a symlink")
    source = source.resolve(strict=True)
    stdlib_manifest, asset_paths = validate_stdlib(source)
    app_apk = Path(args.app_apk)
    require_regular(app_apk)
    stage_root = Path(args.stage)
    stage_root.mkdir(parents=True, exist_ok=False)
    for relative in ("runtime", "module/assets/qfli-toolchain/stdlib"):
        (stage_root / relative).mkdir(parents=True, exist_ok=True)
    (stage_root / "module/assets/qfli-toolchain/capabilities.json").write_bytes(canonical)
    target = stage_root / "module/assets/qfli-toolchain/stdlib"
    for relative in asset_paths:
        source_file = source / relative
        destination = target / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source_file, destination, follow_symlinks=False)
        if sha256_file(destination) != sha256_file(source_file):
            fail(f"staged stdlib bytes changed: {relative}")
    with zipfile.ZipFile(app_apk, "r") as apk:
        entries = zip_entries(apk)
        for abi in ABIS:
            member = f"lib/{abi}/{RUNTIME}"
            if member not in entries:
                fail(f"app APK has no exact runtime member {member}")
            data = apk.read(member)
            if not data:
                fail(f"app runtime is empty: {member}")
            runtime = stage_root / "runtime" / abi / RUNTIME
            runtime.parent.mkdir(parents=True, exist_ok=True)
            runtime.write_bytes(data)
            if runtime.read_bytes() != data:
                fail(f"same-run runtime extraction mismatch: {abi}")
    (stage_root / "stage.json").write_bytes(canonical_json({
        "schema": 1,
        "version": version,
        "versionCode": str(version_code),
        "stdlibBundleVersion": stdlib_manifest["bundleVersion"],
        "capabilitySha256": capability_hash,
        "assetPaths": asset_paths,
        "runtimeInputs": {
            abi: {"file": RUNTIME, "size": (stage_root / "runtime" / abi / RUNTIME).stat().st_size,
                  "sha256": sha256_file(stage_root / "runtime" / abi / RUNTIME)}
            for abi in ABIS
        },
    }) + b"\n")
    print(f"Staged exact app runtime bytes and {len(asset_paths)} inventoried lease files under {stage_root}")


def android_manifest(version: str, actions: list[str], assets_version: str) -> bytes:
    manifest = ET.Element("manifest")
    ET.SubElement(manifest, "uses-sdk", {f"{{{ANDROID_NS}}}minSdkVersion": "29"})
    app = ET.SubElement(manifest, "application", {
        f"{{{ANDROID_NS}}}label": "QFLI Python Toolchain",
        f"{{{ANDROID_NS}}}hasCode": "false",
        f"{{{ANDROID_NS}}}extractNativeLibs": "true",
    })
    metadata = {
        "protocol": PROTOCOL,
        "language": "python",
        "version": version,
        "actions": json.dumps(actions, ensure_ascii=False, separators=(",", ":")),
        "commands": "{}",
        "assetsVersion": assets_version,
        "manifest": "qfli-toolchain/manifest.json",
    }
    for key, value in metadata.items():
        ET.SubElement(app, "meta-data", {
            f"{{{ANDROID_NS}}}name": f"com.azurekiln.qfli.toolchain.{key}",
            f"{{{ANDROID_NS}}}value": value,
        })
    return ET.tostring(manifest, encoding="utf-8", xml_declaration=True) + b"\n"


def prepare(args: argparse.Namespace) -> None:
    stage_root = Path(args.stage).resolve(strict=True)
    stage_meta = load_json(stage_root / "stage.json")
    capabilities, canonical, capability_hash = validate_capabilities(Path(args.capabilities))
    if (stage_root / "module/assets/qfli-toolchain/capabilities.json").read_bytes() != canonical:
        fail("staged canonical capability asset changed before module preparation")
    version = stage_meta["version"]
    version_code = stage_meta["versionCode"]
    module = stage_root / "module"
    manifest = {
        "schema": 1,
        "platform": "android",
        "packageName": APPLICATION_ID,
        "languages": ["python"],
        "toolchainVersion": version,
        "capabilities": capabilities,
        "actions": [item["action"] for item in capabilities["platforms"]["android"]["actions"]],
        "commands": {},
        "driver": {"file": "libqfli_toolchain.so", "kind": "pie"},
        "nativeFiles": [],
        "assets": {"version": stage_meta["stdlibBundleVersion"], "archives": [], "files": [], "links": []},
        "limits": {
            "assetBytes": 2147483648,
            "assetFiles": 100000,
            "stdinBytes": 1048576,
            "argvCount": 64,
            "argvBytes": 16384,
            "timeoutMs": 120000,
            "eventLineBytes": 65536,
            "retainedOutputBytes": 131072,
            "artifactBytes": 33554432,
            "artifactFiles": 64,
        },
    }
    for abi in ABIS:
        native_dir = module / "jniLibs" / abi
        native_dir.mkdir(parents=True, exist_ok=True)
        runtime_src = stage_root / "runtime" / abi / RUNTIME
        require_regular(runtime_src)
        runtime_dst = native_dir / RUNTIME
        shutil.copyfile(runtime_src, runtime_dst, follow_symlinks=False)
        if runtime_dst.read_bytes() != runtime_src.read_bytes():
            fail(f"runtime changed while staging jniLibs: {abi}")
        native_files = [(RUNTIME, "shared", runtime_dst)]
        for filename, kind in DRIVERS.items():
            source = Path(args.driver_root) / abi / filename
            require_regular(source)
            target = native_dir / filename
            shutil.copyfile(source, target, follow_symlinks=False)
            native_files.append((filename, kind, target))
        for filename, kind, path in native_files:
            manifest["nativeFiles"].append({
                "file": filename, "abi": abi, "kind": kind,
                "size": path.stat().st_size, "sha256": sha256_file(path),
            })
    asset_root = module / "assets/qfli-toolchain"
    declared_asset_paths = stage_meta["assetPaths"]
    capability_path = asset_root / "capabilities.json"
    require_regular(capability_path)
    manifest["assets"]["files"].append({
        "path": "capabilities.json", "size": capability_path.stat().st_size,
        "sha256": sha256_file(capability_path), "abi": "common",
        "source": {"assetPath": "qfli-toolchain/capabilities.json"},
    })
    for relative in declared_asset_paths:
        path = asset_root / "stdlib" / safe_relative(relative)
        require_regular(path)
        manifest["assets"]["files"].append({
            "path": f"stdlib/{relative}", "size": path.stat().st_size,
            "sha256": sha256_file(path), "abi": "common",
            "source": {"assetPath": f"qfli-toolchain/stdlib/{relative}"},
        })
    manifest["nativeFiles"].sort(key=lambda item: (item["abi"], item["file"]))
    manifest["assets"]["files"].sort(key=lambda item: item["path"])
    manifest_bytes = canonical_json(manifest)
    if len(manifest_bytes) > 32 * 1024 * 1024:
        fail("installed manifest exceeds 32 MiB")
    (asset_root / "manifest.json").write_bytes(manifest_bytes)
    (module / "AndroidManifest.xml").write_bytes(android_manifest(
        version, manifest["actions"], manifest["assets"]["version"]))
    (stage_root / "prepared.json").write_bytes(canonical_json({
        "schema": 1,
        "version": version,
        "versionCode": version_code,
        "applicationId": APPLICATION_ID,
        "manifestSha256": sha256(manifest_bytes),
        "capabilitySha256": capability_hash,
        "nativeFiles": manifest["nativeFiles"],
    }) + b"\n")
    print(f"Prepared pure AGP module with {len(manifest['nativeFiles'])} native records and {len(manifest['assets']['files'])} lease files")


def run_tool(argv: list[str], label: str) -> str:
    try:
        completed = subprocess.run(argv, check=False, stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    except OSError as error:
        fail(f"cannot execute {label}: {error}")
    if completed.returncode != 0:
        fail(f"{label} failed ({completed.returncode}): {completed.stdout[-12000:]}")
    return completed.stdout


def inspect_elf(path: Path, readelf: str, kind: str, abi: str, expected_runtime_needed: bool) -> None:
    report = run_tool([readelf, "-h", "-l", "-d", "-W", str(path)], "llvm-readelf")
    if kind not in {"pie", "shared"}:
        fail(f"{path.name} has an unknown native inventory kind")
    type_match = re.search(r"^\s*Type:\s*(\S+)", report, re.MULTILINE)
    if not type_match or type_match.group(1) != "DYN":
        fail(f"{path.name} is not ELF ET_DYN")
    entry_match = re.search(r"^\s*Entry point address:\s*(0x[0-9a-fA-F]+)", report, re.MULTILINE)
    if not entry_match:
        fail(f"{path.name} has no ELF entry-point record")
    if kind == "pie" and int(entry_match.group(1), 16) == 0:
        fail(f"{path.name} has no executable entry point")
    machine_match = re.search(r"^\s*Machine:\s*(.+?)\s*$", report, re.MULTILINE)
    expected_machines = {"arm64-v8a": "AArch64", "x86_64": "X86-64"}
    expected_machine = expected_machines.get(abi)
    actual_machine = machine_match.group(1) if machine_match else ""
    if not expected_machine or actual_machine.split()[-1:] != [expected_machine]:
        fail(f"{path.name} ELF machine is {actual_machine!r}, expected {expected_machine!r}")
    loads = [line.split() for line in report.splitlines() if line.strip().startswith("LOAD ")]
    if not loads or any(len(fields) < 7 or int(fields[-1], 16) < 16384 for fields in loads):
        fail(f"{path.name} has a LOAD segment below 16 KiB alignment")
    has_interp = re.search(r"^\s*INTERP\s+", report, re.MULTILINE) is not None
    if kind == "pie":
        if not has_interp:
            fail(f"{path.name} is missing the ELF PT_INTERP segment")
        interpreter = re.search(
            r"Requesting program interpreter:\s*([^\]]+)", report)
        if not interpreter or interpreter.group(1) != "/system/bin/linker64":
            fail(f"{path.name} has an unexpected Android ELF interpreter")
    if kind == "shared" and has_interp:
        fail(f"{path.name} shared runtime unexpectedly has PT_INTERP")
    if re.search(r"\(TEXTREL\)|\bTEXTREL\b", report):
        fail(f"{path.name} declares forbidden TEXTREL")
    needed = set(re.findall(r"\(NEEDED\).*?\[(.*?)\]", report))
    allowed = SYSTEM_NEEDED | ({RUNTIME} if kind == "pie" else set())
    if not needed <= allowed:
        fail(f"{path.name} has unexpected dynamic dependencies: {sorted(needed - allowed)}")
    if expected_runtime_needed and RUNTIME not in needed:
        fail(f"{path.name} does not link the exact Python runtime")
    pie_flag = re.search(r"\(FLAGS_1\).*?\bPIE\b", report) is not None
    if kind == "pie" and not pie_flag:
        fail(f"{path.name} is missing the ELF DF_1_PIE flag")
    if kind == "shared" and pie_flag:
        fail(f"{path.name} shared runtime unexpectedly has the ELF DF_1_PIE flag")


def validate_native_records(records: object) -> dict[str, dict[str, object]]:
    if not isinstance(records, list):
        fail("native inventory must be an array")
    expected_files = {RUNTIME: "shared", **{name: "pie" for name in DRIVERS}}
    expected_members = {f"lib/{abi}/{filename}"
                        for abi in ABIS for filename in expected_files}
    indexed: dict[str, dict[str, object]] = {}
    for record in records:
        if not isinstance(record, dict) or set(record) != {"file", "abi", "kind", "size", "sha256"}:
            fail("native inventory record has unknown or missing fields")
        filename, abi, kind = record["file"], record["abi"], record["kind"]
        if (not isinstance(filename, str) or not isinstance(abi, str)
                or abi not in ABIS or filename not in expected_files
                or kind != expected_files[filename]):
            fail("native inventory contains an unapproved ABI, file or ELF kind")
        size, digest = record["size"], record["sha256"]
        if (type(size) is not int or not 1 <= size <= 2147483648 or not isinstance(digest, str)
                or not re.fullmatch(r"[0-9a-f]{64}", digest)):
            fail("native inventory size or SHA-256 is invalid")
        member = f"lib/{abi}/{filename}"
        if member in indexed:
            fail(f"native inventory contains duplicate member: {member}")
        indexed[member] = record
    if set(indexed) != expected_members:
        fail("native inventory must contain the exact six runtime and driver members")
    return indexed


def parse_aapt2_xmltree(report: str) -> ET.Element:
    """Keep attribute ownership and exact Android namespace identity."""
    root: ET.Element | None = None
    stack: list[tuple[int, ET.Element]] = []
    android_prefix_scopes: list[int] = []
    for line in report.splitlines():
        indent = len(line) - len(line.lstrip(" "))
        if re.match(r" *[NEA]:", line):
            while android_prefix_scopes and android_prefix_scopes[-1] >= indent:
                android_prefix_scopes.pop()
        namespace = re.fullmatch(
            r" *N:\s+([A-Za-z_][A-Za-z0-9_.-]*|)=([^\s]+)(?:\s+\(line=-?[0-9]+\))?\s*", line)
        if namespace:
            # Namespace declarations precede their element and add indentation.
            # Close prior siblings before the following E: chooses its parent.
            while stack and stack[-1][0] >= indent:
                stack.pop()
            if namespace.group(1) == "android":
                if namespace.group(2) != ANDROID_NS:
                    fail("aapt2 android prefix is not bound to the Android namespace")
                android_prefix_scopes.append(indent)
            continue
        if re.match(r"\s*N:", line):
            fail("aapt2 manifest contains a malformed namespace declaration")
        element = re.fullmatch(
            r"( *)E:\s+([A-Za-z_][A-Za-z0-9_.:-]*)(?:\s+\(line=-?[0-9]+\))?\s*", line)
        if element:
            indent, name = len(element.group(1)), element.group(2)
            while stack and stack[-1][0] >= indent:
                stack.pop()
            node = ET.Element(name)
            if stack:
                stack[-1][1].append(node)
            elif root is None:
                root = node
            else:
                fail("aapt2 manifest contains more than one root element")
            stack.append((indent, node))
            continue
        if re.match(r"\s*A:", line):
            attribute = re.fullmatch(
                r"( *)A:\s+([^\s=(]+)(?:\(0x[0-9a-fA-F]+\))?\s*=\s*(.+?)\s*", line)
            if not attribute:
                fail("aapt2 manifest contains a malformed attribute")
            indent, key, value = len(attribute.group(1)), attribute.group(2), attribute.group(3)
            # AAPT2 Debug.cpp prints namespace_uri, not its declared prefix.
            # Keep the legacy android: spelling only with an exact binding.
            if key.startswith(f"{ANDROID_NS}:"):
                key = "android:" + key[len(ANDROID_NS) + 1:]
            elif key.startswith("android:"):
                if not android_prefix_scopes:
                    fail("aapt2 manifest uses an unbound android attribute prefix")
            elif ":" in key:
                fail(f"aapt2 manifest has an unapproved attribute namespace: {key}")
            if key.startswith("android:") and not re.fullmatch(r"android:[A-Za-z_][A-Za-z0-9_.-]*", key):
                fail("aapt2 manifest contains a malformed Android attribute name")
            while stack and stack[-1][0] >= indent:
                stack.pop()
            if not stack:
                fail("aapt2 manifest attribute has no owning element")
            node = stack[-1][1]
            if key in node.attrib:
                fail(f"aapt2 manifest contains a duplicate attribute: {key}")
            node.set(key, value)
        elif re.match(r"\s*[EC]:", line):
            fail("aapt2 manifest contains unsupported element or text output")
    if root is None or root.tag != "manifest":
        fail("aapt2 manifest has no unique manifest root")
    return root


def aapt2_boolean_matches(value: str, expected: bool) -> bool:
    # TYPE_INT_BOOLEAN is 0x12. Integer/string zero is not a boolean false.
    literal = "true" if expected else "false"
    if value in {literal, f'{literal} (Raw: "{literal}")'}:
        return True
    typed = re.fullmatch(
        r'\(type 0x12\)0x([0-9a-fA-F]{1,8})(?:\s+\(Raw: "(true|false)"\))?', value)
    if not typed:
        return False
    actual = int(typed.group(1), 16) != 0
    return actual is expected and typed.group(2) in {None, literal}


def aapt2_string_matches(value: str, expected: str) -> bool:
    # aapt/aapt2 printers differ in whether embedded quotes are escaped.
    # Compare the complete printed value and optional Raw value, never substrings.
    forms = {f'"{expected}"', json.dumps(expected, ensure_ascii=False)}
    return value in forms or value in {
        f"{printed} (Raw: {raw})" for printed in forms for raw in forms
    }


def validate_android_xmltree(report: str, metadata: dict[str, str]) -> None:
    root = parse_aapt2_xmltree(report)
    applications = list(root.iter("application"))
    if len(applications) != 1 or applications[0] not in list(root):
        fail("pure extension must contain exactly one direct application element")
    app = applications[0]
    if not aapt2_boolean_matches(app.get("android:hasCode", ""), False):
        fail("extension application must set boolean hasCode=false")
    if not aapt2_boolean_matches(app.get("android:extractNativeLibs", ""), True):
        fail("extension application must enable legacy native-library extraction")
    if "android:name" in app.attrib:
        fail("pure extension must not declare an application class")
    forbidden = {
        "activity", "activity-alias", "service", "receiver", "provider",
        "instrumentation", "permission", "permission-group", "permission-tree",
    }
    for node in root.iter():
        if node.tag in forbidden or node.tag == "uses-permission" or node.tag.startswith("uses-permission-"):
            fail(f"pure extension manifest declares forbidden {node.tag}")
    seen: set[str] = set()
    metadata_nodes = list(root.iter("meta-data"))
    for node in metadata_nodes:
        if node not in list(app) or set(node.attrib) != {"android:name", "android:value"}:
            fail("toolchain metadata must be direct application name/value strings")
        matches = [key for key in metadata if aapt2_string_matches(
            node.get("android:name", ""), f"com.azurekiln.qfli.toolchain.{key}")]
        if len(matches) != 1:
            fail("extension manifest contains unknown or non-string metadata")
        key = matches[0]
        if key in seen or not aapt2_string_matches(node.get("android:value", ""), metadata[key]):
            fail(f"Android manifest metadata has a duplicate or wrong node-local value: {key}")
        seen.add(key)
    if seen != set(metadata):
        fail(f"Android manifest metadata is missing keys: {sorted(set(metadata) - seen)}")


def dump_aapt2_manifest_failure(report: str) -> None:
    """Expose generated manifest text on failure without unbounded log output."""
    excerpt = report.encode("utf-8", errors="replace")[:32768].decode("utf-8", errors="ignore")
    excerpt = "\n".join(excerpt.splitlines()[:200])
    print("--- aapt2 AndroidManifest.xml raw dump (max 200 lines / 32768 bytes) ---", file=sys.stderr)
    print(excerpt, file=sys.stderr)
    if excerpt != report.rstrip("\r\n"):
        print("[manifest dump truncated]", file=sys.stderr)
    print("--- end aapt2 AndroidManifest.xml raw dump ---", file=sys.stderr)


def inspect(args: argparse.Namespace) -> None:
    apk_path = Path(args.apk)
    app_apk = Path(args.app_apk)
    stage_root = Path(args.stage).resolve(strict=True)
    require_regular(apk_path)
    require_regular(app_apk)
    prepared = load_json(stage_root / "prepared.json")
    manifest_path = stage_root / "module/assets/qfli-toolchain/manifest.json"
    manifest = load_json(manifest_path)
    if manifest["assets"]["archives"] != []:
        fail("Python candidate must not declare asset archives")
    if sha256_file(manifest_path) != prepared["manifestSha256"]:
        fail("generated manifest bytes changed after module preparation")
    with zipfile.ZipFile(apk_path, "r") as apk, zipfile.ZipFile(app_apk, "r") as source_apk:
        entries = zip_entries(apk)
        app_entries = zip_entries(source_apk)
        capabilities_bytes = canonical_json(manifest["capabilities"])
        _, expected_capabilities, cap_hash = validate_capabilities(Path(args.capabilities))
        if capabilities_bytes != expected_capabilities or cap_hash != prepared["capabilitySha256"]:
            fail("installed manifest capability bytes differ from the canonical source")
        manifest_member = "assets/qfli-toolchain/manifest.json"
        if manifest_member not in entries or apk.read(manifest_member) != manifest_path.read_bytes():
            fail("APK does not contain the prepared exact manifest bytes")
        expected_native = validate_native_records(manifest.get("nativeFiles"))
        actual_native = {name for name in entries if name.startswith("lib/") and not name.endswith("/")}
        if actual_native != set(expected_native):
            fail(f"APK native members differ from the six-record manifest: {sorted(actual_native)}")
        actual_abis = {name.split("/")[1] for name in actual_native}
        if actual_abis != set(ABIS):
            fail(f"APK ABI set is {sorted(actual_abis)}, expected {list(ABIS)}")
        for member, record in expected_native.items():
            payload = apk.read(member)
            if len(payload) != record["size"] or sha256(payload) != record["sha256"]:
                fail(f"APK native bytes differ from final inventory: {member}")
            local = stage_root / "module/jniLibs" / record["abi"] / record["file"]
            require_regular(local)
            if local.read_bytes() != payload:
                fail(f"APK JNI member changed after inventory: {member}")
            source_member = f"lib/{record['abi']}/{RUNTIME}"
            if record["file"] == RUNTIME:
                if source_member not in app_entries or source_apk.read(source_member) != payload:
                    fail(f"packaged runtime is not byte-identical to same-run app: {record['abi']}")
            extracted = stage_root / "inspect" / record["abi"] / record["file"]
            extracted.parent.mkdir(parents=True, exist_ok=True)
            extracted.write_bytes(payload)
            inspect_elf(extracted, args.readelf, record["kind"], record["abi"], record["kind"] == "pie")
        expected_assets = {manifest_member, "assets/qfli-toolchain/capabilities.json"}
        capabilities_member = "assets/qfli-toolchain/capabilities.json"
        if capabilities_member not in entries or apk.read(capabilities_member) != expected_capabilities:
            fail("APK does not contain the canonical capability document at the lease root")
        for record in manifest["assets"]["files"]:
            relative = safe_relative(record["path"])
            source_path = record["source"].get("assetPath")
            if relative == "capabilities.json":
                expected_source = "qfli-toolchain/capabilities.json"
                asset_path = "assets/qfli-toolchain/capabilities.json"
            elif relative.startswith("stdlib/"):
                expected_source = f"qfli-toolchain/{relative}"
                asset_path = f"assets/qfli-toolchain/{relative}"
            else:
                fail(f"unapproved lease asset path: {relative}")
            if source_path != expected_source:
                fail(f"asset source/layout mismatch: {relative}")
            if asset_path not in entries:
                fail(f"APK omits inventoried lease input: {asset_path}")
            payload = apk.read(asset_path)
            if len(payload) != record["size"] or sha256(payload) != record["sha256"]:
                fail(f"APK asset bytes differ from lease inventory: {asset_path}")
            expected_assets.add(asset_path)
        actual_assets = {name for name in entries if name.startswith("assets/qfli-toolchain/") and not name.endswith("/")}
        if actual_assets != expected_assets:
            fail(f"APK assets differ from the exact lease inventory: {sorted(actual_assets ^ expected_assets)}")
        forbidden = [name for name in entries if name.endswith(".dex") or name.startswith(("assets/flutter_assets/", "lib/armeabi-v7a/"))]
        if forbidden:
            fail(f"pure extension APK contains forbidden code or extra ABI members: {forbidden}")
        for name in entries:
            if name not in {"AndroidManifest.xml", "resources.arsc"} and not name.startswith(("assets/qfli-toolchain/", "lib/", "META-INF/")):
                fail(f"unexpected pure-module APK member: {name}")
    badging = run_tool([args.aapt2, "dump", "badging", str(apk_path)], "aapt2 badging")
    package = re.search(r"^package: name='([^']+)' versionCode='([^']+)' versionName='([^']*)'", badging, re.MULTILINE)
    if not package or package.groups() != (APPLICATION_ID, prepared["versionCode"], prepared["version"]):
        fail("candidate APK ID/version differs from release metadata")
    xmltree = run_tool([args.aapt2, "dump", "xmltree", str(apk_path), "--file", "AndroidManifest.xml"], "aapt2 manifest")
    metadata = {
        "protocol": PROTOCOL, "language": "python", "version": prepared["version"],
        "actions": json.dumps(manifest["actions"], separators=(",", ":")),
        "commands": "{}", "assetsVersion": manifest["assets"]["version"],
        "manifest": "qfli-toolchain/manifest.json",
    }
    try:
        validate_android_xmltree(xmltree, metadata)
    except PackageError:
        dump_aapt2_manifest_failure(xmltree)
        raise
    run_tool([args.zipalign, "-c", "-P", "16", "-v", "4", str(apk_path)], "zipalign 16 KiB check")
    print(f"PASS candidate APK {apk_path.name}: app runtime bytes unchanged, two ABI inventories, true PIE, 16 KiB ELF/ZIP alignment and pure manifest")


def diagnostics(args: argparse.Namespace) -> None:
    """Hash diagnostic staging only; never emit a provisional release record."""
    stage_root = Path(args.stage).resolve(strict=True)
    diagnostic_root = Path(args.diagnostic_root).resolve(strict=True)
    prepared = load_json(stage_root / "prepared.json")
    apk = diagnostic_root / "packages" / f"qfli-toolchain-pyflow-{prepared['version']}-android-arm64-x64.apk"
    require_regular(apk)
    if {item.name for item in diagnostic_root.iterdir()} != {"packages"}:
        fail("diagnostic staging must not contain old provenance, receipts or other members")
    if (diagnostic_root / "packages").is_symlink() or {item.name for item in apk.parent.iterdir()} != {apk.name}:
        fail("diagnostic package directory must contain exactly one regular APK")
    manifest_path = stage_root / "module/assets/qfli-toolchain/manifest.json"
    if sha256_file(manifest_path) != prepared["manifestSha256"]:
        fail("diagnostic manifest changed after preparation")
    validate_native_records(prepared["nativeFiles"])
    report_path = diagnostic_root / "toolchain-diagnostics.json"
    report_path.write_bytes(canonical_json({
        "format": "qfli-python-toolchain-diagnostics/1",
        "releaseEligible": False,
        "publication": "blocked",
        "recordScope": "Diagnostic staging only; not contract provenance, a gate receipt or promotion evidence",
        "pendingExternalGates": [
            "Reviewed green Core receiver revision",
            "Reviewed green Next reusable gate revision and two-APK Next-UID probes",
            "Reviewed green upload-wrapper revision",
            "Reviewed green attestation-verifier revision",
            "Same-run/attempt candidate, gate and unchanged-member promotion wiring",
        ],
        "stagedApk": {
            "path": f"packages/{apk.name}", "size": apk.stat().st_size,
            "sha256": sha256_file(apk),
        },
        "preparedManifestSha256": prepared["manifestSha256"],
        "canonicalCapabilitySha256": prepared["capabilitySha256"],
        "nativeFiles": prepared["nativeFiles"],
    }) + b"\n")
    checksums = [
        f"{sha256_file(path)}  {path.relative_to(diagnostic_root).as_posix()}"
        for path in sorted((apk, report_path), key=lambda item: item.relative_to(diagnostic_root).as_posix())
    ]
    (diagnostic_root / "DIAGNOSTIC-SHA256SUMS").write_text(
        "\n".join(checksums) + "\n", encoding="ascii", newline="\n")
    print(f"Recorded diagnostic staging checksums under {diagnostic_root}; no contract receipt or release upload is authorized")


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(description=__doc__)
    commands = root.add_subparsers(dest="command", required=True)
    stage_parser = commands.add_parser("stage")
    stage_parser.add_argument("--app-apk", required=True)
    stage_parser.add_argument("--stdlib", required=True)
    stage_parser.add_argument("--capabilities", required=True)
    stage_parser.add_argument("--stage", required=True)
    stage_parser.add_argument("--version", required=True)
    stage_parser.add_argument("--version-code", required=True, type=int)
    prepare_parser = commands.add_parser("prepare")
    prepare_parser.add_argument("--stage", required=True)
    prepare_parser.add_argument("--capabilities", required=True)
    prepare_parser.add_argument("--driver-root", required=True)
    inspect_parser = commands.add_parser("inspect")
    inspect_parser.add_argument("--stage", required=True)
    inspect_parser.add_argument("--apk", required=True)
    inspect_parser.add_argument("--app-apk", required=True)
    inspect_parser.add_argument("--capabilities", required=True)
    inspect_parser.add_argument("--readelf", required=True)
    inspect_parser.add_argument("--aapt2", required=True)
    inspect_parser.add_argument("--zipalign", required=True)
    diagnostic_parser = commands.add_parser("diagnostics")
    diagnostic_parser.add_argument("--stage", required=True)
    diagnostic_parser.add_argument("--diagnostic-root", required=True)
    return root


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    operations = {"stage": stage, "prepare": prepare, "inspect": inspect, "diagnostics": diagnostics}
    try:
        operations[args.command](args)
    except (PackageError, OSError, KeyError, TypeError, ValueError, zipfile.BadZipFile, ET.ParseError) as error:
        print(f"toolchain candidate failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
