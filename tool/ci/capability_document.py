#!/usr/bin/env python3
"""Decode one canonical Python capability document into two platform projections.

Next amendment 5 at `67b384e0be946af43796852ceb920f15ee0b5c42` owns the schema.
This helper is the single Python validator and the single source of the Android
and OHOS projections. The packaging helper, the OHOS resource check and hosted
tests import it instead of re-decoding capability data on their own.

The helper reads and writes only local files. It never uploads, downloads,
executes a driver or proves action availability in a running application.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

PROTOCOL = "qfli-toolchain/1"
LANGUAGE = "python"
SCHEMA = 1
MAX_CANONICAL_BYTES = 16 * 1024
MAX_REVISION = 2147483647
PLATFORMS = ("android", "ohos")
ROOT_KEYS = ("schema", "protocol", "revision", "language", "languages", "platforms")
PROFILE_KEYS = ("actions", "commands", "delivery", "presentation", "nestedPath")
ACTIONS = {"compile", "run", "analyze", "validate", "format", "query", "preview"}
MODES = {
    "artifact", "source-interpreter", "vm", "native-shared-object",
    "diagnostics", "document", "project-engine", "document-preview",
}
DELIVERIES = {"jsonl", "final", "none"}
PRESENTATIONS = {"caller", "receiver"}
STDIN_POLICIES = {
    "request-only", "request-preferred-project-input-file-fallback",
    "project-input-file", "none",
}
ANALYSIS_LEVELS = {"syntax", "semantic"}
QUERY_MODES = {"statement", "script"}
TOKEN = re.compile(r"[a-z][a-z0-9-]{0,47}")
NAME = re.compile(r"[a-z][a-z0-9+._-]{0,47}")
ENGINE = re.compile(r"[\x21-\x7e]{1,64}")
EXTENSION = re.compile(r"\.[a-z0-9][a-z0-9+_-]*")
COMMAND_FILE = re.compile(r"lib[A-Za-z0-9][A-Za-z0-9+._-]{0,119}\.so")

REQUIRED_ACTION_KEYS = frozenset(
    {"action", "languages", "engine", "mode", "inputs", "outputs"})
OPTIONAL_ACTION_KEYS = frozenset(
    {"analysisLevel", "queryModes", "stdinPolicy", "acceptedExtensions", "commands"})
COMMAND_KINDS = frozenset({"pie"})
APPROVED_ENGINE = "micropython-1.24.1-ecfdd5d"

# Python advertises these three actions and no command or query route. A later
# change to this table is a capability-content change and needs a new revision.
FROZEN_ANDROID_ACTIONS = tuple(
    (item["action"], item["mode"], tuple(item["inputs"]), tuple(item["outputs"]),
     tuple(item["acceptedExtensions"]), item["stdinPolicy"], item.get("analysisLevel"))
    for item in (
        {"action": "run", "mode": "vm", "inputs": ["source", "micropython-bytecode"],
         "outputs": [], "acceptedExtensions": [".mpy", ".py"], "stdinPolicy": "request-only"},
        {"action": "analyze", "mode": "diagnostics", "inputs": ["source"],
         "outputs": ["diagnostics"], "acceptedExtensions": [".py"], "stdinPolicy": "none",
         "analysisLevel": "syntax"},
        {"action": "compile", "mode": "artifact", "inputs": ["source"],
         "outputs": ["micropython-bytecode"], "acceptedExtensions": [".py"],
         "stdinPolicy": "none"},
    )
)

# A single-project profile check needs the other platform's reviewed shape.
_EMPTY_OHOS: dict[str, object] = {
    "actions": [], "commands": {}, "delivery": "none",
    "presentation": "receiver", "nestedPath": False,
}
_FROZEN_ANDROID: dict[str, object] = {
    "actions": [
        {"action": "run", "languages": [LANGUAGE], "engine": APPROVED_ENGINE,
         "mode": "vm", "inputs": ["source", "micropython-bytecode"], "outputs": [],
         "acceptedExtensions": [".mpy", ".py"], "stdinPolicy": "request-only",
         "commands": []},
        {"action": "analyze", "languages": [LANGUAGE], "engine": APPROVED_ENGINE,
         "mode": "diagnostics", "inputs": ["source"], "outputs": ["diagnostics"],
         "analysisLevel": "syntax", "acceptedExtensions": [".py"],
         "stdinPolicy": "none", "commands": []},
        {"action": "compile", "languages": [LANGUAGE], "engine": APPROVED_ENGINE,
         "mode": "artifact", "inputs": ["source"],
         "outputs": ["micropython-bytecode"], "acceptedExtensions": [".py"],
         "stdinPolicy": "none", "commands": []},
    ],
    "commands": {}, "delivery": "jsonl", "presentation": "caller",
    "nestedPath": False,
}

# Frozen per-action field sets. The packaging helper turns these descriptors into
# the installed manifest, the tapped metadata strings and the capability asset,
# so an added or missing key changes reviewed bytes.
FROZEN_ACTION_KEYS = {
    "run": frozenset({"action", "languages", "engine", "mode", "inputs", "outputs",
                      "acceptedExtensions", "stdinPolicy", "commands"}),
    "analyze": frozenset({"action", "languages", "engine", "mode", "inputs", "outputs",
                          "analysisLevel", "acceptedExtensions", "stdinPolicy", "commands"}),
    "compile": frozenset({"action", "languages", "engine", "mode", "inputs", "outputs",
                          "acceptedExtensions", "stdinPolicy", "commands"}),
}


class CapabilityError(Exception):
    """The capability document or one projection violates the closed schema."""


def fail(message: str) -> None:
    raise CapabilityError(message)


def no_duplicates(pairs: list[tuple[str, object]]) -> dict[str, object]:
    value: dict[str, object] = {}
    for key, item in pairs:
        if key in value:
            fail(f"duplicate JSON key: {key}")
        value[key] = item
    return value


def reject_number(_value: str) -> object:
    fail("floating-point and non-finite JSON values are forbidden")


def unpaired_surrogate(value: object) -> bool:
    if isinstance(value, str):
        return any(0xD800 <= ord(character) <= 0xDFFF for character in value)
    if isinstance(value, list):
        return any(unpaired_surrogate(item) for item in value)
    if isinstance(value, dict):
        return any(unpaired_surrogate(key) or unpaired_surrogate(item)
                   for key, item in value.items())
    return False


def contains_nul(value: object) -> bool:
    if isinstance(value, str):
        return "\0" in value
    if isinstance(value, list):
        return any(contains_nul(item) for item in value)
    if isinstance(value, dict):
        return any(contains_nul(key) or contains_nul(item)
                   for key, item in value.items())
    return False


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
    if unpaired_surrogate(value):
        fail(f"JSON values contain an unpaired surrogate: {path}")
    if contains_nul(value):
        fail(f"JSON values contain a NUL character: {path}")
    return value


def canonical_json(value: object) -> bytes:
    """Next amendment 3 spelling: sorted decoded keys, literal Unicode, no NUL."""
    if unpaired_surrogate(value):
        fail("canonical JSON values contain an unpaired surrogate")
    if contains_nul(value):
        fail("canonical JSON values contain a NUL character")
    try:
        text = json.dumps(value, ensure_ascii=False, sort_keys=True,
                          separators=(",", ":"), allow_nan=False)
        return text.encode("utf-8", errors="strict")
    except (TypeError, ValueError, UnicodeError) as error:
        fail(f"value is not canonical UTF-8 JSON: {error}")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _string(value: object, label: str, pattern: re.Pattern[str] | None = None,
            allow_empty: bool = False) -> str:
    if not isinstance(value, str) or (not allow_empty and not value):
        fail(f"{label} must be a string")
    if pattern is not None and not pattern.fullmatch(value):
        fail(f"{label} does not match its grammar")
    return value


def _string_list(value: object, label: str, minimum: int, maximum: int,
                 pattern: re.Pattern[str] | None = None,
                 allow_empty: bool = False) -> list[str]:
    if not isinstance(value, list) or not minimum <= len(value) <= maximum:
        fail(f"{label} must contain {minimum}..{maximum} items")
    items = [_string(item, label, pattern, allow_empty) for item in value]
    if len(set(items)) != len(items):
        fail(f"{label} must not repeat values")
    return items


def _boolean(value: object, label: str) -> bool:
    if type(value) is not bool:
        fail(f"{label} must be a boolean")
    return value


def _integer(value: object, label: str, low: int, high: int) -> int:
    if type(value) is not int or not low <= value <= high:
        fail(f"{label} must be an integer in {low}..{high}")
    return value


def _object(value: object, label: str, keys: frozenset[str]) -> dict[str, object]:
    if not isinstance(value, dict) or set(value) != set(keys):
        fail(f"{label} does not match its closed object schema")
    return value


def _profile_object(value: object, label: str) -> dict[str, object]:
    if not isinstance(value, dict):
        fail(f"{label} must be an object")
    return value


def parse_descriptor(value: object, languages: list[str],
                     label: str) -> dict[str, object]:
    """Validate one ActionDescriptor and return it unchanged."""
    item = _profile_object(value, label)
    keys = set(item)
    if not REQUIRED_ACTION_KEYS <= keys or not keys <= REQUIRED_ACTION_KEYS | OPTIONAL_ACTION_KEYS:
        fail(f"{label} has unknown or missing fields")
    action = _string(item["action"], f"{label}.action")
    if action not in ACTIONS:
        fail(f"{label}.action is not a schema action")
    action_languages = _string_list(item["languages"], f"{label}.languages", 1, 16,
                                    allow_empty=True)
    if any(language not in languages for language in action_languages):
        fail(f"{label}.languages is not a subset of the root languages")
    _string(item["engine"], f"{label}.engine", ENGINE)
    mode = _string(item["mode"], f"{label}.mode")
    if mode not in MODES:
        fail(f"{label}.mode is not a schema mode")
    if ((action == "compile" and mode != "artifact")
            or (action == "run" and mode not in {"source-interpreter", "vm", "native-shared-object"})
            or (action == "analyze" and mode != "diagnostics")
            or (action in {"validate", "format"} and mode != "document")
            or (action == "query" and mode != "project-engine")
            or (action == "preview" and mode != "document-preview")):
        fail(f"{label} pairs action {action} with an unsupported mode {mode}")
    _string_list(item["inputs"], f"{label}.inputs", 1, 16, TOKEN)
    _string_list(item["outputs"], f"{label}.outputs", 0, 16, TOKEN)
    if "analysisLevel" in item:
        if item["analysisLevel"] not in ANALYSIS_LEVELS:
            fail(f"{label}.analysisLevel is not syntax or semantic")
    elif action == "analyze":
        fail(f"{label} must declare analysisLevel for analyze")
    # queryModes is mandatory for query and forbidden everywhere else. Python
    # announces no query action, so this key must stay absent.
    if action == "query":
        if "queryModes" not in item:
            fail(f"{label} must declare queryModes for query")
        modes_value = item["queryModes"]
        if (not isinstance(modes_value, list) or not 1 <= len(modes_value) <= 2
                or any(mode not in QUERY_MODES for mode in modes_value)):
            fail(f"{label}.queryModes is not a schema query-mode array")
        _string_list(modes_value, f"{label}.queryModes", 1, 2,
                     re.compile(r"(?:statement|script)"))
    elif "queryModes" in item:
        fail(f"{label}.queryModes is forbidden on nonquery action {action}")
    if "stdinPolicy" in item and item["stdinPolicy"] not in STDIN_POLICIES:
        fail(f"{label}.stdinPolicy is not a schema policy")
    # The suffix grammar already forbids uppercase; canonical spelling needs no
    # second case-fold that would diverge from the Core codec.
    if "acceptedExtensions" in item:
        _string_list(item["acceptedExtensions"], f"{label}.acceptedExtensions",
                     0, 16384, EXTENSION)
    if "commands" in item:
        _string_list(item["commands"], f"{label}.commands", 0, 16384, NAME)
    return item


def parse_profile(value: object, languages: list[str], platform: str,
                  label: str) -> dict[str, object]:
    """Validate one platform profile and return it unchanged."""
    profile = _object(value, label, frozenset(PROFILE_KEYS))
    actions_value = profile["actions"]
    if not isinstance(actions_value, list) or len(actions_value) > 7:
        fail(f"{label}.actions must be an array of at most seven descriptors")
    actions: list[dict[str, object]] = []
    names: set[str] = set()
    for index, item in enumerate(actions_value):
        descriptor = parse_descriptor(item, languages, f"{label}.actions[{index}]")
        if descriptor["action"] in names:
            fail(f"{label}.actions repeats action {descriptor['action']}")
        names.add(descriptor["action"])
        actions.append(descriptor)
    commands = profile["commands"]
    if not isinstance(commands, dict) or len(commands) > 128:
        fail(f"{label}.commands must be an object with at most 128 entries")
    for public_name, command_value in commands.items():
        if not NAME.fullmatch(public_name):
            fail(f"{label}.commands has a public name outside its grammar: {public_name!r}")
        command = _object(command_value, f"{label}.commands.{public_name}",
                          frozenset({"file", "kind"}))
        _string(command["file"], f"{label}.commands.{public_name}.file", COMMAND_FILE)
        if command["kind"] not in COMMAND_KINDS:
            fail(f"{label}.commands.{public_name}.kind is not pie")
    delivery = profile["delivery"]
    if delivery not in DELIVERIES:
        fail(f"{label}.delivery is not a schema delivery")
    if profile["presentation"] not in PRESENTATIONS:
        fail(f"{label}.presentation is not a schema presentation")
    nested_path = _boolean(profile["nestedPath"], f"{label}.nestedPath")
    if not actions and not commands:
        if delivery != "none" or nested_path:
            fail(f"{label} declares no operation but advertises delivery or nested PATH")
    elif delivery != ("jsonl" if platform == "android" else "final"):
        fail(f"{label}.delivery does not match the {platform} delivery rule")
    for descriptor in actions:
        for command_name in descriptor.get("commands", []):
            if command_name not in commands:
                fail(f"{label} action {descriptor['action']} names an undeclared command")
    return profile


def validate_document(value: object) -> dict[str, object]:
    """Validate the closed revision-1 Python document and return it unchanged."""
    document = _object(value, "capability document", frozenset(ROOT_KEYS))
    if type(document["schema"]) is not int or document["schema"] != SCHEMA:
        fail("capability document schema must be the integer 1")
    if document["protocol"] != PROTOCOL:
        fail(f"capability document protocol must be {PROTOCOL}")
    _integer(document["revision"], "capability revision", 1, MAX_REVISION)
    primary = _string(document["language"], "capability language",
                      re.compile(r"(?:cpp|dart|go|java|json|lua|note|python|rust|sql|web)"))
    languages = _string_list(document["languages"], "capability languages", 1, 16,
                             allow_empty=True)
    if languages != sorted(languages) or len(set(languages)) != len(languages):
        fail("capability languages must be unique and sorted by Unicode scalar value")
    if primary not in languages:
        fail("capability languages must include the primary language")
    if primary != LANGUAGE or languages != [LANGUAGE]:
        fail("the Python capability document must declare only Python")
    platforms = document["platforms"]
    if not isinstance(platforms, dict) or set(platforms) != set(PLATFORMS):
        fail("capabilities must include exactly Android and OHOS profiles")
    android = parse_profile(platforms["android"], languages, "android", "android profile")
    ohos = parse_profile(platforms["ohos"], languages, "ohos", "ohos profile")
    verify_python_profiles(android, ohos)
    return document


def verify_python_profiles(android: dict[str, object], ohos: dict[str, object]) -> None:
    """Pin the Python action set and keep OHOS unavailable.

    Android descriptors through `project_android_profile` enter the installed
    manifest, the manifest metadata action list and the capability asset. The
    frozen rows below keep those bytes identical to the reviewed document. OHOS
    stays empty until Core's receiver and the Python adapter are wired; library
    presence in the language app never becomes an advertised operation.
    """
    observed = tuple(
        (item["action"], item["mode"], tuple(item["inputs"]), tuple(item["outputs"]),
         tuple(item.get("acceptedExtensions", ())), item.get("stdinPolicy"),
         item.get("analysisLevel"))
        for item in android["actions"]
    )
    if observed != FROZEN_ANDROID_ACTIONS:
        fail("Android profile must preserve the run/analyze/compile action contract")
    for item in android["actions"]:
        expected_keys = FROZEN_ACTION_KEYS[item["action"]]
        if set(item) != expected_keys:
            fail(f"Python {item['action']} descriptor has unknown or missing fields")
        if item["languages"] != [LANGUAGE] or item["commands"] != []:
            fail(f"Python {item['action']} language or command claims are unapproved")
        if item["engine"] != APPROVED_ENGINE:
            fail(f"Python {item['action']} engine is not the approved MicroPython engine")
        if "queryModes" in item:
            fail(f"Python {item['action']} must not advertise queryModes")
    if android["commands"] != {} or android["delivery"] != "jsonl":
        fail("Android commands or delivery are not approved")
    if android["presentation"] != "caller" or android["nestedPath"] is not False:
        fail("Android presentation or nested PATH is not approved")
    if (ohos["actions"] != [] or ohos["commands"] != {} or ohos["delivery"] != "none"
            or ohos["presentation"] != "receiver" or ohos["nestedPath"] is not False):
        fail("OHOS must remain unavailable until its Core receiver and adapter are wired")


def _projected_profile(profile: object, platform: str) -> dict[str, object]:
    """Validate one profile on its own and expose only its declared operations."""
    validated = parse_profile(profile, [LANGUAGE], platform, f"{platform} projection")
    if platform == "android":
        verify_python_profiles(validated, _EMPTY_OHOS)
    else:
        verify_python_profiles(_FROZEN_ANDROID, validated)
    return validated


def project_android_profile(document: dict[str, object]) -> dict[str, object]:
    """Return the Android projection used by the installed manifest and metadata."""
    validate_document(document)
    return _projected_profile(document["platforms"]["android"], "android")


def project_ohos_profile(document: dict[str, object]) -> dict[str, object]:
    """Return the OHOS projection used by the receiver resource and availability."""
    validate_document(document)
    return _projected_profile(document["platforms"]["ohos"], "ohos")


def load_document(path: Path) -> dict[str, object]:
    """Load and validate one capability document from a file."""
    return validate_document(load_json(path))


def load_capabilities(path: Path) -> tuple[dict[str, object], bytes, str]:
    """Load, validate and canonicalize one document; return value, bytes, digest."""
    document = validate_document(load_json(path))
    canonical = canonical_json(document)
    if len(canonical) > MAX_CANONICAL_BYTES:
        fail("canonical capability document exceeds 16 KiB")
    return document, canonical, sha256(canonical)


def verify_receiver_resource(resource: Path, canonical: bytes) -> str:
    """Compare one shipped OHOS resource byte-for-byte with canonical content."""
    if resource.is_symlink() or not resource.is_file():
        fail(f"OHOS capability resource must be a no-follow regular file: {resource}")
    shipped = resource.read_bytes()
    if shipped != canonical:
        fail(f"OHOS capability resource differs from the canonical document: {resource}")
    return sha256(shipped)


def _emit(path: Path, value: object) -> None:
    path.write_bytes(canonical_json(value))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    validate_parser = commands.add_parser("validate")
    validate_parser.add_argument("--capabilities", required=True, type=Path)
    project_parser = commands.add_parser("project")
    project_parser.add_argument("--capabilities", required=True, type=Path)
    project_parser.add_argument("--platform", required=True, choices=PLATFORMS)
    project_parser.add_argument("--output", required=True, type=Path)
    resource_parser = commands.add_parser("verify-resource")
    resource_parser.add_argument("--capabilities", required=True, type=Path)
    resource_parser.add_argument("--resource", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "validate":
            document, canonical, digest = load_capabilities(args.capabilities)
            android = document["platforms"]["android"]
            ohos = document["platforms"]["ohos"]
            print(f"capability revision {document['revision']} canonical bytes "
                  f"{len(canonical)} sha256 {digest}")
            print(f"android actions {[item['action'] for item in android['actions']]} "
                  f"delivery {android['delivery']}")
            print(f"ohos actions {[item['action'] for item in ohos['actions']]} "
                  f"delivery {ohos['delivery']}")
            print("PASS canonical Python capability document and both platform projections")
        elif args.command == "project":
            document, _, _ = load_capabilities(args.capabilities)
            projection = _projected_profile(document["platforms"][args.platform],
                                            args.platform)
            _emit(args.output, projection)
            print(f"Wrote {args.platform} projection with "
                  f"{len(projection['actions'])} actions to {args.output}")
        else:
            _, canonical, digest = load_capabilities(args.capabilities)
            verify_receiver_resource(args.resource, canonical)
            print(f"PASS OHOS resource bytes equal canonical document {digest}")
    except CapabilityError as error:
        print(f"capability document failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
