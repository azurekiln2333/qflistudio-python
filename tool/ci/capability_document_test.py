#!/usr/bin/env python3
"""Hosted tests for the single canonical capability document and its projections.

The four primitives in `fixtures/capability-canonical-vectors.json` are the
normative Next amendment 3 vectors. They are byte-identical to
`.trellis/tasks/12-02-cross-app-toolchains/research/capability-canonical-vectors.json`
at Next `67b384e0be946af43796852ceb920f15ee0b5c42`, Git blob
`e08296014837f5095f462db3e62af126d8a6bb85`. That file records the blob identity;
this suite executes the bytes.
"""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

MODULE_PATH = Path(__file__).with_name("capability_document.py")
SPEC = importlib.util.spec_from_file_location("capability_document_test_target", MODULE_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("cannot load the capability document helper")
document = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(document)

VECTOR_PATH = Path(__file__).with_name("fixtures") / "capability-canonical-vectors.json"
VECTOR_BLOB = "e08296014837f5095f462db3e62af126d8a6bb85"
CAPABILITIES = MODULE_PATH.parents[2] / "toolchain/capabilities.json"
OHOS_RESOURCE = (MODULE_PATH.parents[2]
                 / "ohos/entry/src/main/resources/rawfile/qfli-toolchain-capabilities.json")


class CapabilityVectorsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="qfli-capability-vectors-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def write(self, name, text):
        path = self.root / name
        path.write_text(text, encoding="utf-8")
        return path

    def test_frozen_vectors_are_the_authored_next_blob(self):
        data = VECTOR_PATH.read_bytes()
        blob = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
        self.assertEqual(blob, VECTOR_BLOB)
        vectors = document.load_json(VECTOR_PATH)
        self.assertEqual(vectors["fixture"], "qfli-capability-canonical-strings/1")
        self.assertEqual(len(vectors["valid"]), 4)
        self.assertEqual(len(vectors["reject"]), 7)

    def test_four_canonical_vectors_execute_on_the_shared_canonicalizer(self):
        vectors = document.load_json(VECTOR_PATH)
        for vector in vectors["valid"]:
            with self.subTest(vector=vector["id"]):
                value = document.load_json(self.write(vector["id"] + ".json",
                                                     vector["inputJson"]))
                canonical = document.canonical_json(value)
                self.assertEqual(canonical, vector["canonical"].encode("utf-8"))
                self.assertEqual(len(canonical), vector["byteLength"])
                self.assertEqual(canonical.hex(), vector["utf8Hex"])
                self.assertEqual(document.sha256(canonical), vector["sha256"])
                self.assertFalse(canonical.startswith(b"\xef\xbb\xbf"))
                self.assertFalse(canonical.endswith(b"\n"))
                self.assertNotIn(b"\0", canonical)

    def test_vector_rejects_execute_on_the_shared_loader(self):
        vectors = document.load_json(VECTOR_PATH)
        for vector in vectors["reject"]:
            with self.subTest(vector=vector["id"]):
                path = self.write(vector["id"] + ".json", vector["inputJson"])
                with self.assertRaises(document.CapabilityError):
                    document.load_json(path)

    def test_invalid_utf8_nul_and_unpaired_surrogates_are_rejected(self):
        path = self.root / "invalid-utf8.json"
        path.write_bytes(b'{"s":"\xff"}')
        with self.assertRaises(document.CapabilityError):
            document.load_json(path)
        with self.assertRaisesRegex(document.CapabilityError, "NUL"):
            document.canonical_json({"s": "bad\0value"})
        for value in ({"s": "bad\ud800"}, {"bad\udc00": True}, {"a": [{"b": "\ud83d"}]}):
            with self.subTest(value=value):
                with self.assertRaisesRegex(document.CapabilityError, "unpaired surrogate"):
                    document.canonical_json(value)

    def test_canonicalizer_matches_the_next_spelling_rules(self):
        # Short escapes, lowercase unicode escapes, literal slash/DEL/U+2028/U+2029.
        self.assertEqual(document.canonical_json({"s": "\b\t\n\f\r"}),
                         b'{"s":"\\b\\t\\n\\f\\r"}')
        self.assertEqual(document.canonical_json({"s": "\x01\x1f"}),
                         b'{"s":"\\u0001\\u001f"}')
        self.assertEqual(document.canonical_json({"s": "\"\\/"}),
                         b'{"s":"\\"\\\\/"}')
        self.assertEqual(document.canonical_json({"s": "\x7f\u2028\u2029"}),
                         '{"s":"\x7f\u2028\u2029"}'.encode("utf-8"))
        self.assertEqual(document.canonical_json({"b": 1, "a": 2}), b'{"a":2,"b":1}')


class CapabilityDocumentTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="qfli-capability-document-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.value = json.loads(CAPABILITIES.read_text(encoding="utf-8"))

    def candidate(self, label, value):
        path = self.root / f"{label}.json"
        path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
        return path

    def test_repository_document_projects_android_and_ohos_separately(self):
        value, canonical, digest = document.load_capabilities(CAPABILITIES)
        self.assertEqual(digest, document.sha256(canonical))
        self.assertEqual(canonical, document.canonical_json(value))
        self.assertEqual(len(canonical), CAPABILITIES.stat().st_size,
                         "the committed document is already canonical")
        android = document.project_android_profile(value)
        ohos = document.project_ohos_profile(value)
        self.assertEqual([item["action"] for item in android["actions"]],
                         ["run", "analyze", "compile"])
        self.assertEqual(android["delivery"], "jsonl")
        self.assertEqual(android["presentation"], "caller")
        self.assertIs(android["nestedPath"], False)
        self.assertEqual(android["commands"], {})
        self.assertEqual(ohos["actions"], [])
        self.assertEqual(ohos["commands"], {})
        self.assertEqual(ohos["delivery"], "none")
        self.assertEqual(ohos["presentation"], "receiver")
        self.assertIs(ohos["nestedPath"], False)
        self.assertEqual(set(value), set(document.ROOT_KEYS))

    def test_ohos_resource_equals_the_canonical_document(self):
        _, canonical, digest = document.load_capabilities(CAPABILITIES)
        self.assertTrue(OHOS_RESOURCE.is_file(), "the shipped OHOS resource is missing")
        self.assertEqual(document.verify_receiver_resource(OHOS_RESOURCE, canonical), digest)
        tampered = self.root / "tampered.json"
        tampered.write_bytes(canonical + b"\n")
        with self.assertRaisesRegex(document.CapabilityError, "differs from the canonical"):
            document.verify_receiver_resource(tampered, canonical)
        with self.assertRaisesRegex(document.CapabilityError, "no-follow regular file"):
            document.verify_receiver_resource(self.root / "absent.json", canonical)

    def test_query_modes_are_rejected_on_every_python_nonquery_action(self):
        for index, action in enumerate(self.value["platforms"]["android"]["actions"]):
            for modes in (["statement"], ["script"], ["statement", "script"], []):
                with self.subTest(action=action["action"], modes=modes):
                    candidate = copy.deepcopy(self.value)
                    candidate["platforms"]["android"]["actions"][index]["queryModes"] = modes
                    with self.assertRaisesRegex(document.CapabilityError, "queryModes"):
                        document.load_document(self.candidate("query-modes", candidate))

    def test_no_query_action_or_query_route_is_advertised(self):
        advertised = {item["action"] for item in self.value["platforms"]["android"]["actions"]}
        self.assertNotIn("query", advertised)
        self.assertEqual(self.value["platforms"]["android"]["actions"][0]["commands"], [])
        for platform in document.PLATFORMS:
            self.assertEqual(self.value["platforms"][platform]["commands"], {})

    def test_ohos_never_inherits_android_availability(self):
        candidate = copy.deepcopy(self.value)
        candidate["platforms"]["ohos"] = copy.deepcopy(candidate["platforms"]["android"])
            with self.assertRaisesRegex(
                    document.CapabilityError,
                    "OHOS must remain unavailable|delivery does not match"):
                document.load_document(self.candidate("ohos-copy", candidate))
        for label, change in (
            ("action", lambda ohos: ohos.update(actions=[copy.deepcopy(
                self.value["platforms"]["android"]["actions"][0])])),
            ("delivery", lambda ohos: ohos.update(delivery="final")),
            ("command", lambda ohos: ohos.update(
                commands={"python": {"file": "libqfli_python.so", "kind": "pie"}})),
            ("nested-path", lambda ohos: ohos.update(nestedPath=True)),
            ("presentation", lambda ohos: ohos.update(presentation="caller")),
        ):
            candidate = copy.deepcopy(self.value)
            change(candidate["platforms"]["ohos"])
            with self.subTest(change=label):
                with self.assertRaises(document.CapabilityError):
                    document.load_document(self.candidate(f"ohos-{label}", candidate))

    def test_android_actions_stay_the_frozen_run_analyze_compile_contract(self):
        changes = (
            ("action-order", lambda actions: actions.reverse()),
            ("extra-action", lambda actions: actions.append(copy.deepcopy(actions[2]))),
            ("run-mode", lambda actions: actions[0].update(mode="source-interpreter")),
            ("run-stdin", lambda actions: actions[0].update(stdinPolicy="none")),
            ("run-extensions", lambda actions: actions[0].update(acceptedExtensions=[".py"])),
            ("compile-output", lambda actions: actions[2].update(outputs=[])),
            ("analyze-level", lambda actions: actions[1].update(analysisLevel="semantic")),
            ("engine", lambda actions: actions[0].update(engine="cpython-3.13")),
            ("command", lambda actions: actions[0].update(commands=["python"])),
            ("languages", lambda actions: actions[1].update(languages=["lua"])),
        )
        for label, change in changes:
            candidate = copy.deepcopy(self.value)
            change(candidate["platforms"]["android"]["actions"])
            with self.subTest(change=label):
                with self.assertRaises(document.CapabilityError):
                    document.load_document(self.candidate(label, candidate))
        candidate = copy.deepcopy(self.value)
        candidate["platforms"]["android"]["commands"] = {
            "python": {"file": "libqfli_python.so", "kind": "pie"}}
        with self.assertRaisesRegex(document.CapabilityError, "Android commands"):
            document.load_document(self.candidate("android-command", candidate))

    def test_closed_schema_rejects_unknown_or_mistyped_fields(self):
        changes = (
            ("schema-2", lambda item: item.update(schema=2)),
            ("schema-bool", lambda item: item.update(schema=True)),
            ("protocol", lambda item: item.update(protocol="qfli-toolchain/2")),
            ("revision-zero", lambda item: item.update(revision=0)),
            ("revision-float", lambda item: item.update(revision=1.5)),
            ("language", lambda item: item.update(language="lua", languages=["lua"])),
            ("languages-mixed", lambda item: item.update(languages=["lua", "python"])),
            ("root-extra", lambda item: item.update(verified=True)),
            ("platform-missing", lambda item: item["platforms"].pop("ohos")),
            ("platform-extra", lambda item: item["platforms"].update(web={})),
            ("profile-extra", lambda item: item["platforms"]["android"].update(extra=1)),
            ("delivery", lambda item: item["platforms"]["android"].update(delivery="final")),
            ("presentation", lambda item: item["platforms"]["android"].update(presentation="receiver")),
            ("nested-path-int", lambda item: item["platforms"]["android"].update(nestedPath=0)),
            ("descriptor-extra", lambda item: item["platforms"]["android"]["actions"][0].update(
                verified=True)),
            ("descriptor-missing", lambda item: item["platforms"]["android"]["actions"][0].pop("outputs")),
            ("duplicate-action", lambda item: item["platforms"]["android"]["actions"].append(
                copy.deepcopy(item["platforms"]["android"]["actions"][0]))),
            ("duplicate-language", lambda item: item["platforms"]["android"]["actions"][0].update(
                languages=["python", "python"])),
            ("analysis-on-run", lambda item: item["platforms"]["android"]["actions"][0].update(
                analysisLevel="syntax")),
            ("bad-extension", lambda item: item["platforms"]["android"]["actions"][0].update(
                acceptedExtensions=["py"])),
            ("repeated-extension", lambda item: item["platforms"]["android"]["actions"][0].update(
                acceptedExtensions=[".py", ".py"])),
            ("bad-command-name", lambda item: item["platforms"]["android"].update(commands={
                "Bad Name": {"file": "libqfli_python.so", "kind": "pie"}})),
            ("bad-command-kind", lambda item: item["platforms"]["android"].update(commands={
                "python": {"file": "libqfli_python.so", "kind": "shared"}})),
        )
        for label, change in changes:
            candidate = copy.deepcopy(self.value)
            change(candidate)
            with self.subTest(change=label):
                with self.assertRaises(document.CapabilityError):
                    document.load_document(self.candidate(label, candidate))

    def test_canonical_bytes_bounds_and_number_tokens(self):
        candidate = copy.deepcopy(self.value)
        candidate["platforms"]["android"]["actions"][0]["inputs"] = [
            f"token-{index}" for index in range(1, 400)]
        with self.assertRaises(document.CapabilityError):
            document.load_document(self.candidate("oversize", candidate))
        text = json.dumps(self.value)
        for label, mutated in (
            ("float", text.replace('"revision": 1', '"revision": 1.0', 1)),
            ("exponent", text.replace('"revision": 1', '"revision": 1e0', 1)),
            ("duplicate", text.replace('"schema": 1', '"schema": 1, "schema": 1', 1)),
        ):
            self.assertNotEqual(mutated, text, f"{label} fixture did not change the document")
            path = self.root / f"{label}.json"
            path.write_text(mutated, encoding="utf-8")
            with self.subTest(input=label):
                with self.assertRaises(document.CapabilityError):
                    document.load_json(path)

    def test_projections_reject_single_platform_mutation(self):
        android = document.project_android_profile(self.value)
        mutated = copy.deepcopy(android)
        mutated["actions"] = mutated["actions"][:2]
        with self.assertRaises(document.CapabilityError):
            document._projected_profile(mutated, "android")
        for label, change in (
            ("delivery", lambda item: item.update(delivery="final")),
            ("action", lambda item: item["actions"].append(
                copy.deepcopy(self.value["platforms"]["android"]["actions"][0]))),
        ):
            ohos = copy.deepcopy(document._EMPTY_OHOS)
            change(ohos)
            with self.subTest(change=label):
                with self.assertRaises(document.CapabilityError):
                    document._projected_profile(ohos, "ohos")
        accepted = document._projected_profile(copy.deepcopy(document._EMPTY_OHOS), "ohos")
        self.assertEqual(accepted["actions"], [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
