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

# One canonical capability module owns decoding, canonical bytes and the Android
# and OHOS projections. Resolve it from this file so unit tests can load the
# packaging helper by path.
_TOOL_DIR = Path(__file__).resolve().parent
if str(_TOOL_DIR) not in sys.path:
    sys.path.insert(0, str(_TOOL_DIR))
import capability_document  # noqa: E402  (path bootstrap precedes the import)

APPLICATION_ID = "com.azurekiln.qfli.pyflow.toolchain"
APP_APPLICATION_ID = "com.azurekiln.qfli.pyflow"
PROTOCOL = capability_document.PROTOCOL
ABIS = ("arm64-v8a", "x86_64")
RUNTIME = "libqfli_py.so"
DRIVERS = {
    "libqfli_toolchain.so": "pie",
    "libqfli_python.so": "pie",
}
SYSTEM_NEEDED = {"libc.so", "libm.so", "libdl.so", "liblog.so"}
# Both drivers call these runtime entry points. libqfli_py.so exports them with
# default visibility (native/src/qfli_py_bridge.h). A shipped driver that
# resolves anything else from the runtime has diverged from the accepted ABI.
DRIVER_RUNTIME_SYMBOLS = {
    "libqfli_toolchain.so": {"qfli_py_execute_options", "qfli_py_result_free"},
    "libqfli_python.so": {"qfli_py_version", "qfli_py_execute_options", "qfli_py_result_free"},
}
# llvm-readelf prints undefined dynamic symbols as " <N>: <addr>    0 FUNC ...
# UND <name>". Keep the name column and the undefined marker tied to one row.
UNDEFINED_SYMBOL = re.compile(
    r"^\s*[0-9]+:\s+[0-9a-fA-F]+\s+[0-9a-fA-F]+\s+\S+\s+\S+\s+\S+\s+UND\s+(.+?)\s*$",
    re.MULTILINE)
# A negative hosted PNG first byte stays printable ASCII; a real ELF file does not.
ANDROID_NS = "http://schemas.android.com/apk/res/android"
ET.register_namespace("android", ANDROID_NS)


class PackageError(Exception):
    """A candidate failed a closed packaging rule."""


def fail(message: str) -> None:
    raise PackageError(message)


def no_duplicates(pairs: list[tuple[str, object]]) -> dict[str, object]:
    """Keep the packaging helper's duplicate-key rule in one implementation."""
    return capability_document.no_duplicates(pairs)


def reject_number(_value: str) -> object:
    fail("floating-point and non-finite JSON values are forbidden")


def load_json(path: Path) -> object:
    """Read strict UTF-8 JSON through the shared strict loader."""
    try:
        return capability_document.load_json(path)
    except capability_document.CapabilityError as error:
        fail(str(error))


def _contains_invalid_unicode(value: object) -> bool:
    return capability_document.unpaired_surrogate(value)


def _contains_nul(value: object) -> bool:
    return capability_document.contains_nul(value)


def canonical_json(value: object) -> bytes:
    """Canonical UTF-8 bytes through the shared writer."""
    try:
        return capability_document.canonical_json(value)
    except capability_document.CapabilityError as error:
        fail(str(error))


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
    """Validate one canonical Python document through the single capability module."""
    try:
        document, canonical, digest = capability_document.load_capabilities(path)
    except capability_document.CapabilityError as error:
        fail(str(error))
    return document, canonical, digest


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


def android_manifest(version: str, actions: list[str], commands: dict[str, object],
                     assets_version: str) -> bytes:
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
        "commands": json.dumps(commands, ensure_ascii=False, sort_keys=True,
                               separators=(",", ":")),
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
    android = capability_document.project_android_profile(capabilities)
    ohos = capability_document.project_ohos_profile(capabilities)
    # Bind the packaged runtime to the same-run extraction record instead of a
    # second command-line argument the caller could desynchronize.
    runtime_inputs = stage_meta["runtimeInputs"]
    if set(runtime_inputs) != set(ABIS):
        fail("stage record does not bind exactly the two packaged ABIs")
    module = stage_root / "module"
    manifest = {
        "schema": 1,
        "platform": "android",
        "packageName": APPLICATION_ID,
        "languages": ["python"],
        "toolchainVersion": version,
        "capabilities": capabilities,
        "actions": [item["action"] for item in android["actions"]],
        # A consumer resolves a command by its stable library name. Every entry
        # must equal an inventoried PIE driver; capability data declares none.
        "commands": dict(android["commands"]),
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
        # The driver is imported into the same APK as the extracted runtime, so
        # its NEEDED name and its undefined runtime symbols must match that file.
        binding = runtime_inputs[abi]
        if (not isinstance(binding, dict)
                or set(binding) != {"file", "size", "sha256"}
                or binding["file"] != RUNTIME
                or type(binding["size"]) is not int
                or not 1 <= binding["size"] <= 2147483648
                or not isinstance(binding["sha256"], str)
                or not re.fullmatch(r"[0-9a-f]{64}", binding["sha256"]) ):
            fail(f"stage record runtime binding is malformed: {abi}")
        if runtime_dst.stat().st_size != binding["size"] or sha256_file(runtime_dst) != binding["sha256"]:
            fail(f"staged runtime differs from the same-run extraction record: {abi}")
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
        version, manifest["actions"], manifest["commands"], manifest["assets"]["version"]))
    (stage_root / "prepared.json").write_bytes(canonical_json({
        "schema": 1,
        "version": version,
        "versionCode": version_code,
        "applicationId": APPLICATION_ID,
        "manifestSha256": sha256(manifest_bytes),
        "capabilitySha256": capability_hash,
        "nativeFiles": manifest["nativeFiles"],
        "runtimeInputs": {
            abi: {
                "file": RUNTIME,
                "size": (module / "jniLibs" / abi / RUNTIME).stat().st_size,
                "sha256": sha256_file(module / "jniLibs" / abi / RUNTIME),
            }
            for abi in ABIS
        },
        "projections": {
            "android": {
                "actions": [item["action"] for item in android["actions"]],
                "commands": sorted(android["commands"]),
                "delivery": android["delivery"],
                "presentation": android["presentation"],
                "nestedPath": android["nestedPath"],
            },
            "ohos": {
                "actions": [item["action"] for item in ohos["actions"]],
                "commands": sorted(ohos["commands"]),
                "delivery": ohos["delivery"],
                "presentation": ohos["presentation"],
                "nestedPath": ohos["nestedPath"],
            },
        },
    }) + b"\n")
    print(f"Prepared pure AGP module with {len(manifest['nativeFiles'])} native records and "
          f"{len(manifest['assets']['files'])} lease files; Android advertises "
          f"{manifest['actions']}, OHOS advertises {ohos['actions']}")


def run_tool(argv: list[str], label: str) -> str:
    try:
        completed = subprocess.run(argv, check=False, stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    except OSError as error:
        fail(f"cannot execute {label}: {error}")
    if completed.returncode != 0:
        fail(f"{label} failed ({completed.returncode}): {completed.stdout[-12000:]}")
    return completed.stdout


def inspect_elf(path: Path, readelf: str, kind: str, abi: str, expected_runtime_needed: bool) -> str:
    report = run_tool([readelf, "-h", "-l", "-d", "--dyn-syms", "-W", str(path)], "llvm-readelf")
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
    return report


def validate_manifest_commands(commands: object,
                               records: object) -> dict[str, dict[str, object]]:
    """Require every installed command to name an inventoried PIE driver member.

    Capability data declares no command today, so an empty map stays valid. A
    nonempty map must resolve to a packaged driver for both ABIs. A name that
    exists only as prose would make an installed consumer promise air.
    """
    indexed = validate_native_records(records)
    if not isinstance(commands, dict) or len(commands) > 128:
        fail("installed manifest commands must be an object of at most 128 entries")
    for name, command in commands.items():
        if not isinstance(name, str) or not re.fullmatch(r"[a-z][a-z0-9+._-]{0,47}", name):
            fail(f"installed command name is outside its grammar: {name!r}")
        if not isinstance(command, dict) or set(command) != {"file", "kind"}:
            fail(f"installed command has unknown or missing fields: {name}")
        filename, kind = command["file"], command["kind"]
        if kind != "pie" or filename not in DRIVERS:
            fail(f"installed command does not name an approved PIE driver: {name}")
        for abi in ABIS:
            member = f"lib/{abi}/{filename}"
            if member not in indexed or indexed[member]["kind"] != "pie":
                fail(f"installed command driver is not inventoried for {abi}: {name}")
    return indexed


def check_driver_runtime_symbols(path: Path, report: str) -> set[str]:
    """Require every driver runtime import to come from the inventoried runtime.

    The inventory records bytes and a NEEDED name. Byte identity alone cannot
    prove the driver and the packaged runtime share the accepted ABI, so the
    undefined dynamic symbols are compared with the literal call site list.
    """
    expected = DRIVER_RUNTIME_SYMBOLS.get(path.name)
    if expected is None:
        return set()
    # llvm-readelf prints undefined dynamic symbols as one row each; a blank
    # name column ends the symbol, never the start of the next row.  A
    # versioned import prints as NAME@VERSION (IDX); the symbol identity is the
    # first whitespace token of the name column before the @version suffix.
    observed: set[str] = set()
    for line in report.splitlines():
        match = UNDEFINED_SYMBOL.match(line)
        if not match:
            continue
        tokens = match.group(1).split()
        if not tokens:
            continue
        name = tokens[0].split("@", 1)[0]
        if name.startswith("qfli_py_"):
            observed.add(name)
    if observed != expected:
        fail(f"{path.name} runtime imports are {sorted(observed)}, expected {sorted(expected)}")
    return observed


def validate_runtime_source(records: object) -> dict[str, str]:
    """Require the installed runtime to stay byte-identical to the same-run app."""
    if not isinstance(records, dict) or set(records) != set(ABIS):
        fail("prepared record must bind the same-run runtime for both packaged ABIs")
    digests: dict[str, str] = {}
    for abi, record in records.items():
        if (not isinstance(record, dict) or set(record) != {"file", "size", "sha256"}
                or record["file"] != RUNTIME or type(record["size"]) is not int
                or not 1 <= record["size"] <= 2147483648
                or not isinstance(record["sha256"], str)
                or not re.fullmatch(r"[0-9a-f]{64}", record["sha256"])):
            fail(f"prepared runtime source record is malformed: {abi}")
        digests[abi] = record["sha256"]
    return digests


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
        document, expected_capabilities, cap_hash = validate_capabilities(Path(args.capabilities))
        if capabilities_bytes != expected_capabilities or cap_hash != prepared["capabilitySha256"]:
            fail("installed manifest capability bytes differ from the canonical source")
        android = capability_document.project_android_profile(document)
        ohos = capability_document.project_ohos_profile(document)
        if manifest["actions"] != [item["action"] for item in android["actions"]]:
            fail("installed manifest action list differs from the Android projection")
        if manifest["commands"] != android["commands"]:
            fail("installed manifest commands differ from the Android projection")
        validate_manifest_commands(manifest["commands"], manifest["nativeFiles"])
        if ohos["actions"] or ohos["commands"] or ohos["delivery"] != "none":
            fail("OHOS projection advertises an operation without a wired receiver")
        # Only the prepared stage record may vouch for the packaged runtime, so a
        # stale record cannot make a replaced library look byte-identical.
        runtime_sources = validate_runtime_source(prepared.get("runtimeInputs"))
        expected_native = validate_native_records(manifest.get("nativeFiles"))
        manifest_member = "assets/qfli-toolchain/manifest.json"
        if manifest_member not in entries or apk.read(manifest_member) != manifest_path.read_bytes():
            fail("APK does not contain the prepared exact manifest bytes")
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
                if runtime_sources[record["abi"]] != record["sha256"]:
                    fail(f"packaged runtime differs from the prepared same-run binding: {record['abi']}")
            extracted = stage_root / "inspect" / record["abi"] / record["file"]
            extracted.parent.mkdir(parents=True, exist_ok=True)
            extracted.write_bytes(payload)
            report = inspect_elf(extracted, args.readelf, record["kind"], record["abi"],
                                 record["kind"] == "pie")
            if record["file"] != RUNTIME:
                check_driver_runtime_symbols(extracted, report)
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
        "commands": json.dumps(manifest["commands"], sort_keys=True, separators=(",", ":")),
        "assetsVersion": manifest["assets"]["version"],
        "manifest": "qfli-toolchain/manifest.json",
    }
    try:
        validate_android_xmltree(xmltree, metadata)
    except PackageError:
        dump_aapt2_manifest_failure(xmltree)
        raise
    run_tool([args.zipalign, "-c", "-P", "16", "-v", "4", str(apk_path)], "zipalign 16 KiB check")
    print(f"PASS candidate APK {apk_path.name}: same-run runtime bytes, six native records, "
          f"driver/runtime symbol ABI, true PIE, 16 KiB ELF/ZIP alignment and pure manifest")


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
