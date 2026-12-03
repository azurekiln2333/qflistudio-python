#!/usr/bin/env python3
"""Hosted-only synthetic ZIP profile regressions; never execute locally."""
from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest import mock
import zlib

MODULE_PATH = Path(__file__).with_name("apk_zip_profile.py")
SPEC = importlib.util.spec_from_file_location("apk_zip_profile", MODULE_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("cannot load APK ZIP profile helper")
profile = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(profile)

LOCAL = struct.Struct("<IHHHHHIIIHH")
CENTRAL = struct.Struct("<IHHHHHHIIIHHHHHII")
EOCD = struct.Struct("<IHHHHIIH")
LOCAL_SIGNATURE = 0x04034B50
CENTRAL_SIGNATURE = 0x02014B50
EOCD_SIGNATURE = 0x06054B50
ZIP64_LOCATOR_SIGNATURE = 0x07064B50


def make_zip(entries: list[dict], *, eocd: dict | None = None,
             locator: bool = False, gap: bytes = b"") -> tuple[bytes, dict]:
    """Build classic ZIP records directly, allowing intentional field mismatch."""
    blob = bytearray()
    local_offsets = []
    normalized = []
    for entry in entries:
        name = entry.get("name", b"entry.bin")
        data = entry.get("data", b"x")
        crc32 = entry.get("crc32", zlib.crc32(data) & 0xFFFFFFFF)
        central_values = {
            "versionNeeded": 20,
            "flags": 0,
            "compressionMethod": 0,
            "crc32": crc32,
            "compressedSize": len(data),
            "uncompressedSize": len(data),
        }
        central_values.update(entry.get("central", {}))
        local_values = dict(central_values)
        local_values.update(entry.get("local", {}))
        local_name = entry.get("local_name", name)
        central_name = entry.get("central_name", name)
        local_extra = entry.get("local_extra", b"")
        central_extra = entry.get("central_extra", b"")
        central_comment = entry.get("comment", b"")
        local_offset = len(blob)
        local_offsets.append(local_offset)
        blob += LOCAL.pack(
            LOCAL_SIGNATURE,
            local_values["versionNeeded"], local_values["flags"],
            local_values["compressionMethod"], 0, 0, local_values["crc32"],
            local_values["compressedSize"], local_values["uncompressedSize"],
            len(local_name), len(local_extra),
        )
        blob += local_name + local_extra + data
        normalized.append({
            "entry": entry,
            "name": central_name,
            "extra": central_extra,
            "comment": central_comment,
            "values": central_values,
            "localOffset": entry.get("central", {}).get("localHeaderOffset", local_offset),
        })

    central_offset = len(blob)
    central_offsets = []
    for item in normalized:
        entry = item["entry"]
        central_offsets.append(len(blob))
        values = item["values"]
        version_made_by = entry.get("versionMadeBy", 0x0314)
        disk_start = entry.get("diskStart", 0)
        blob += CENTRAL.pack(
            CENTRAL_SIGNATURE,
            version_made_by, values["versionNeeded"], values["flags"],
            values["compressionMethod"], 0, 0, values["crc32"],
            values["compressedSize"], values["uncompressedSize"],
            len(item["name"]), len(item["extra"]), len(item["comment"]),
            disk_start, entry.get("internalAttributes", 0),
            entry.get("externalAttributes", 0), item["localOffset"],
        )
        blob += item["name"] + item["extra"] + item["comment"]
    central_end = len(blob)
    central_size = central_end - central_offset
    blob += gap
    if locator:
        blob += struct.pack("<IIQI", ZIP64_LOCATOR_SIGNATURE, 0, 0, 1)
    eocd_offset = len(blob)
    eocd_values = {
        "diskNumber": 0,
        "centralDirectoryDisk": 0,
        "entriesOnDisk": len(entries),
        "entriesTotal": len(entries),
        "centralDirectorySize": central_size,
        "centralDirectoryOffset": central_offset,
        "comment": b"",
    }
    if eocd:
        eocd_values.update(eocd)
    comment = eocd_values.pop("comment")
    blob += EOCD.pack(
        EOCD_SIGNATURE,
        eocd_values["diskNumber"], eocd_values["centralDirectoryDisk"],
        eocd_values["entriesOnDisk"], eocd_values["entriesTotal"],
        eocd_values["centralDirectorySize"],
        eocd_values["centralDirectoryOffset"], len(comment),
    ) + comment
    return bytes(blob), {
        "localOffsets": local_offsets,
        "centralOffsets": central_offsets,
        "centralOffset": central_offset,
        "centralEnd": central_end,
        "eocdOffset": eocd_offset,
    }


class ApkZipProfileTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="qfli-apk-zip-profile-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.apk = self.root / "candidate.apk"

    def write_zip(self, entries: list[dict], **kwargs) -> tuple[bytes, dict]:
        data, layout = make_zip(entries, **kwargs)
        self.apk.write_bytes(data)
        return data, layout

    def assert_profile_error(self, data: bytes, message: str | None = None):
        self.apk.write_bytes(data)
        before = self.apk.read_bytes()
        if message:
            with self.assertRaisesRegex(profile.ProfileError, message):
                profile.profile_apk(self.apk)
        else:
            with self.assertRaises(profile.ProfileError):
                profile.profile_apk(self.apk)
        self.assertEqual(self.apk.read_bytes(), before, "profiling must not mutate the APK")

    def test_empty_zip_reports_closed_diagnostic_contract_and_stable_hash(self):
        data, _ = self.write_zip([])
        before = hashlib.sha256(data).hexdigest()
        report = profile.profile_apk(self.apk)
        self.assertEqual(set(report), {
            "format", "diagnosticOnly", "releaseEligible", "scope", "limits",
            "eocd", "centralDirectory", "entries", "apk",
        })
        self.assertEqual(report["format"], "qfli-apk-zip-profile/1")
        self.assertIs(report["diagnosticOnly"], True)
        self.assertIs(report["releaseEligible"], False)
        self.assertEqual(report["scope"],
                         "ZIP metadata observations only; no payload inventory, signature classification or policy acceptance")
        self.assertEqual(report["limits"], {
            "apkBytes": 536870912, "entries": 8192, "metadataBytes": 4194304,
            "extraFieldRecords": 32768, "reportBytes": 16777216,
        })
        self.assertEqual(report["eocd"]["entriesTotal"], 0)
        self.assertEqual(report["centralDirectory"]["entryCount"], 0)
        self.assertEqual(report["entries"], [])
        self.assertEqual(report["apk"], {
            "sizeBefore": len(data), "sizeAfter": len(data),
            "sha256Before": before, "sha256After": before, "stable": True,
        })

    def test_preserves_duplicate_names_directories_and_empty_regular_entries(self):
        entries = [
            {"name": b"META-INF/", "data": b"", "externalAttributes": 0x10},
            {"name": b"META-INF/USED.SF", "data": b"first"},
            {"name": b"META-INF/USED.SF", "data": b"second"},
            {"name": b"empty.bin", "data": b""},
        ]
        self.write_zip(entries)
        report = profile.profile_apk(self.apk)
        self.assertEqual([item["ordinal"] for item in report["entries"]], [0, 1, 2, 3])
        self.assertEqual([item["central"]["decodedName"] for item in report["entries"]],
                         ["META-INF/", "META-INF/USED.SF", "META-INF/USED.SF", "empty.bin"])
        self.assertEqual(report["entries"][0]["central"]["dosDirectoryBit"], True)
        self.assertEqual(report["entries"][3]["central"]["uncompressedSize"], 0)
        self.assertEqual(report["entries"][1]["central"]["crc32"],
                         zlib.crc32(b"first") & 0xFFFFFFFF)
        self.assertEqual(report["entries"][1]["differences"], [])

    def test_reports_raw_name_decoding_creator_attributes_and_compression_fields(self):
        entries = [
            {"name": "café.txt".encode("utf-8"), "data": b"one", "central": {"flags": 1 << 11,
                "compressionMethod": 8}, "versionMadeBy": 0x0314,
                "externalAttributes": (0x81A4 << 16)},
            {"name": "café.txt".encode("cp437"), "data": b"two", "versionMadeBy": 0x0014},
            {"name": b"bad-\xff", "data": b"three", "central": {"flags": 1 << 11}},
        ]
        self.write_zip(entries)
        report = profile.profile_apk(self.apk)
        first, second, third = report["entries"]
        self.assertEqual(first["central"]["nameEncoding"], "utf-8")
        self.assertEqual(first["central"]["decodedName"], "café.txt")
        self.assertEqual(first["central"]["compressionMethod"], 8)
        self.assertEqual(first["central"]["unixMode"], 0x81A4)
        self.assertEqual(first["central"]["unixTypeBits"], 0x8000)
        self.assertEqual(second["central"]["nameEncoding"], "cp437")
        self.assertEqual(second["central"]["decodedName"], "café.txt")
        self.assertIsNone(second["central"]["unixMode"])
        self.assertIsNone(second["central"]["unixTypeBits"])
        self.assertIsNone(third["central"]["decodedName"])
        self.assertEqual(third["central"]["nameHex"], b"bad-\xff".hex())

    def test_reports_central_local_mismatch_in_frozen_field_order(self):
        entry = {
            "name": b"central-name", "local_name": b"local-name", "data": b"payload",
            "central": {"versionNeeded": 20, "flags": 0, "compressionMethod": 0,
                        "crc32": 0x11223344, "compressedSize": 7, "uncompressedSize": 7},
            "local": {"versionNeeded": 21, "flags": 1, "compressionMethod": 8,
                      "crc32": 0x55667788, "compressedSize": 8, "uncompressedSize": 9},
        }
        self.write_zip([entry])
        result = profile.profile_apk(self.apk)["entries"][0]
        self.assertEqual(result["central"]["nameHex"], b"central-name".hex())
        self.assertEqual(result["local"]["nameHex"], b"local-name".hex())
        self.assertEqual(result["differences"], [
            "name", "versionNeeded", "flags", "compressionMethod", "crc32",
            "compressedSize", "uncompressedSize",
        ])
        self.assertEqual(result["data"]["endOffsetFromCentralSize"],
                         result["data"]["offset"] + 7)

    def test_reports_extra_fields_declared_available_and_short_tail(self):
        central_extra = struct.pack("<HH", 0x1234, 5) + b"xy"
        local_extra = b"\xaa\xbb\xcc"
        self.write_zip([{"name": b"x", "data": b"y",
                         "central_extra": central_extra, "local_extra": local_extra}])
        result = profile.profile_apk(self.apk)["entries"][0]
        self.assertEqual(result["central"]["extraHex"], central_extra.hex())
        self.assertEqual(result["central"]["extraFields"], [
            {"offset": 0, "id": 0x1234, "size": 5, "availableSize": 2},
        ])
        self.assertEqual(result["central"]["extraTailHex"], "")
        self.assertEqual(result["local"]["extraFields"], [])
        self.assertEqual(result["local"]["extraTailHex"], local_extra.hex())

    def test_reports_alignment_extra_padding_and_data_offsets_without_interpreting_descriptor(self):
        name = b"lib/arm64-v8a/example.so"
        local_offset = 0
        field = struct.pack("<HHH", 0xD935, 2, 4096)
        padding = (-(local_offset + LOCAL.size + len(name) + len(field))) % 4096
        local_extra = field + (b"\0" * padding)
        self.assertEqual((local_offset + LOCAL.size + len(name) + len(local_extra)) % 4096, 0)
        self.write_zip([{"name": name, "data": b"ELF", "local_extra": local_extra,
                         "central": {"flags": 1 << 3},
                         "local": {"flags": 0}}])
        result = profile.profile_apk(self.apk)["entries"][0]
        self.assertEqual(result["local"]["extraHex"], local_extra.hex())
        self.assertEqual(result["local"]["extraFields"][0], {
            "offset": 0, "id": 0xD935, "size": 2, "availableSize": 2,
        })
        self.assertEqual(result["data"]["offset"] % 4096, 0)
        self.assertEqual(result["data"]["alignmentRemainders"]["4096"], 0)
        self.assertEqual(result["data"]["alignmentRemainders"]["4"], 0)
        self.assertLessEqual(len(result["data"]["afterDataPrefixHex"]), 48)
        self.assertEqual(bytes.fromhex(result["data"]["afterDataPrefixHex"][:8]),
                         struct.pack("<I", CENTRAL_SIGNATURE))
        self.assertIn("flags", result["differences"])

    def test_reports_eocd_comment_central_gap_and_entry_order(self):
        gap = b"CENTRAL-DIRECTORY-GAP-OBSERVATION"
        self.write_zip([{"name": b"z"}, {"name": b"a"}], eocd={"comment": b"comment"}, gap=gap)
        report = profile.profile_apk(self.apk)
        self.assertEqual(report["eocd"]["commentHex"], b"comment".hex())
        self.assertEqual(report["centralDirectory"]["gapBeforeEocd"], len(gap))
        self.assertEqual([entry["central"]["decodedName"] for entry in report["entries"]], ["z", "a"])

    def test_rejects_truncated_and_structurally_invalid_archives(self):
        valid, layout = make_zip([{"name": b"entry", "data": b"data"}])
        cases = {}
        cases["missing-eocd"] = b"PK\x03\x04"
        cases["truncated-eocd"] = valid[:-1]
        bad = bytearray(valid)
        bad[layout["centralOffset"]] ^= 0xFF
        cases["bad-central-signature"] = bytes(bad)
        bad = bytearray(valid)
        struct.pack_into("<H", bad, layout["localOffsets"][0] + 26, 0xFFFF)
        cases["truncated-local-name"] = bytes(bad)
        bad = bytearray(valid)
        struct.pack_into("<I", bad, layout["centralOffsets"][0] + 42, layout["centralOffset"] - 2)
        cases["truncated-local-header"] = bytes(bad)
        bad = bytearray(valid)
        struct.pack_into("<I", bad, layout["centralOffsets"][0] + 20, 1000)
        cases["entry-data-outside-range"] = bytes(bad)
        bad = bytearray(valid)
        struct.pack_into("<I", bad, layout["eocdOffset"] + 12, layout["centralDirectorySize"] - 1
                         if "centralDirectorySize" in layout else layout["centralEnd"] - layout["centralOffset"] - 1)
        cases["central-size-mismatch"] = bytes(bad)
        for label, data in cases.items():
            with self.subTest(case=label):
                self.assert_profile_error(data)

    def test_rejects_zip64_sentinels_locator_extras_and_multidisk(self):
        valid, layout = make_zip([{"name": b"entry", "data": b"data"}])
        cases = {
            "zip64-total-count": make_zip([], eocd={"entriesTotal": 0xFFFF})[0],
            "zip64-central-size": make_zip([], eocd={"centralDirectorySize": 0xFFFFFFFF})[0],
            "zip64-locator": make_zip([], locator=True)[0],
            "zip64-central-extra": make_zip([{"name": b"x", "central_extra": struct.pack("<HH", 1, 0)}])[0],
            "zip64-local-extra": make_zip([{"name": b"x", "local_extra": struct.pack("<HH", 1, 0)}])[0],
            "multi-disk-eocd": make_zip([], eocd={"diskNumber": 1})[0],
            "multi-disk-central": make_zip([{"name": b"x", "diskStart": 1}])[0],
        }
        for label, data in cases.items():
            with self.subTest(case=label):
                self.assert_profile_error(data)

    def test_rejects_entry_count_and_metadata_limits(self):
        too_many = make_zip([], eocd={"entriesTotal": 8193, "entriesOnDisk": 8193})[0]
        self.assert_profile_error(too_many, "entry count")
        large_comments = [{"name": b"x", "comment": b"c" * 65535} for _ in range(65)]
        metadata, _ = make_zip(large_comments)
        self.assert_profile_error(metadata, "metadata")

    def test_cli_writes_only_compact_diagnostic_report_and_preserves_apk(self):
        data, _ = self.write_zip([{"name": b"assets/", "data": b"", "externalAttributes": 0x10},
                                  {"name": b"zero.bin", "data": b""}])
        original = hashlib.sha256(data).hexdigest()
        output = self.root / "profile.json"
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            status = profile.main(["--apk", str(self.apk), "--output", str(output)])
        self.assertEqual(status, 0, stderr.getvalue())
        self.assertEqual(stderr.getvalue(), "")
        report_bytes = output.read_bytes()
        self.assertTrue(report_bytes.endswith(b"\n"))
        self.assertNotIn(b"\n", report_bytes[:-1])
        report = json.loads(report_bytes)
        self.assertEqual(len(report["entries"]), 2)
        self.assertIn("diagnostic-only", stdout.getvalue())
        self.assertEqual(hashlib.sha256(self.apk.read_bytes()).hexdigest(), original)
        self.assertEqual(report["apk"]["sha256Before"], original)
        self.assertEqual(report["apk"]["sha256After"], original)

    def test_cli_rejects_aliases_existing_output_and_missing_parent_without_changes(self):
        data, _ = self.write_zip([{"name": b"entry", "data": b"source"}])
        source_hash = hashlib.sha256(data).hexdigest()
        normalized_alias = self.root / "nested" / ".." / self.apk.name
        hardlink = self.root / "candidate-hardlink.apk"
        symlink = self.root / "candidate-symlink.apk"
        aliases = [self.apk, normalized_alias]
        try:
            os.link(self.apk, hardlink)
            aliases.append(hardlink)
        except OSError:
            pass
        try:
            symlink.symlink_to(self.apk)
            aliases.append(symlink)
        except (OSError, NotImplementedError):
            pass
        for alias in aliases:
            with self.subTest(alias=str(alias)):
                stdout, stderr = io.StringIO(), io.StringIO()
                with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                    status = profile.main(["--apk", str(self.apk), "--output", str(alias)])
                self.assertEqual(status, 1)
                self.assertLessEqual(len(stderr.getvalue()), 540)
                self.assertEqual(hashlib.sha256(self.apk.read_bytes()).hexdigest(), source_hash)

        existing = self.root / "existing.json"
        existing.write_bytes(b"preserve-this")
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            status = profile.main(["--apk", str(self.apk), "--output", str(existing)])
        self.assertEqual(status, 1)
        self.assertEqual(existing.read_bytes(), b"preserve-this")

        missing_parent = self.root / "missing" / "profile.json"
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            status = profile.main(["--apk", str(self.apk), "--output", str(missing_parent)])
        self.assertEqual(status, 1)
        self.assertFalse(missing_parent.parent.exists())
        self.assertEqual(hashlib.sha256(self.apk.read_bytes()).hexdigest(), source_hash)

    def test_cli_profile_failure_and_partial_output_failure_leave_no_destination(self):
        self.apk.write_bytes(b"not a zip")
        source_bytes = self.apk.read_bytes()
        destination = self.root / "bad.json"
        stderr = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr):
            status = profile.main(["--apk", str(self.apk), "--output", str(destination)])
        self.assertEqual(status, 1)
        self.assertLessEqual(len(stderr.getvalue()), 540)
        self.assertFalse(destination.exists())
        self.assertEqual(self.apk.read_bytes(), source_bytes)

        self.write_zip([{"name": b"entry"}])
        destination = self.root / "partial.json"
        stderr = io.StringIO()
        with mock.patch.object(profile.os, "write", side_effect=OSError("fixture short write")):
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr):
                status = profile.main(["--apk", str(self.apk), "--output", str(destination)])
        self.assertEqual(status, 1)
        self.assertFalse(destination.exists())

    def test_detects_unstable_hash_without_modifying_fixture(self):
        data, _ = self.write_zip([{"name": b"entry", "data": b"stable"}])
        original = hashlib.sha256(data).hexdigest()
        real_hash = profile._hash_stream
        calls = 0

        def change_second_digest(stream, expected_size):
            nonlocal calls
            calls += 1
            size, digest = real_hash(stream, expected_size)
            return (size, "0" * 64) if calls == 2 else (size, digest)

        with mock.patch.object(profile, "_hash_stream", side_effect=change_second_digest):
            with self.assertRaisesRegex(profile.ProfileError, "changed"):
                profile.profile_apk(self.apk)
        self.assertEqual(hashlib.sha256(self.apk.read_bytes()).hexdigest(), original)


if __name__ == "__main__":
    unittest.main(verbosity=2)
