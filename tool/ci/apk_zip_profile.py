#!/usr/bin/env python3
"""Emit bounded, diagnostic-only observations of classic APK ZIP metadata.

This module does not validate APK admission policy, decompress entries, or
produce payload inventories. Run its CLI only on a hosted validation runner.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import struct
import sys
from typing import BinaryIO

FORMAT = "qfli-apk-zip-profile/1"
MAX_APK_BYTES = 512 * 1024 * 1024
MAX_ENTRIES = 8192
MAX_METADATA_BYTES = 4 * 1024 * 1024
MAX_EXTRA_FIELDS = 32768
MAX_REPORT_BYTES = 16 * 1024 * 1024
HASH_CHUNK_BYTES = 1024 * 1024
DATA_PREFIX_BYTES = 24
EOCD_BYTES = 22
EOCD_MAX_COMMENT = 65535
EOCD_SIGNATURE = 0x06054B50
ZIP64_LOCATOR_SIGNATURE = 0x07064B50
CENTRAL_SIGNATURE = 0x02014B50
LOCAL_SIGNATURE = 0x04034B50
CENTRAL_HEADER = struct.Struct("<IHHHHHHIIIHHHHHII")
LOCAL_HEADER = struct.Struct("<IHHHHHIIIHH")
EOCD_HEADER = struct.Struct("<IHHHHIIH")
ZIP64_SENTINEL_16 = 0xFFFF
ZIP64_SENTINEL_32 = 0xFFFFFFFF
DIFFERENCE_FIELDS = (
    ("name", "nameHex"),
    ("versionNeeded", "versionNeeded"),
    ("flags", "flags"),
    ("compressionMethod", "compressionMethod"),
    ("crc32", "crc32"),
    ("compressedSize", "compressedSize"),
    ("uncompressedSize", "uncompressedSize"),
)


class ProfileError(ValueError):
    """The bounded ZIP profile could not be read as a classic single-disk ZIP."""


class _Budget:
    def __init__(self) -> None:
        self.metadata_bytes = 0
        self.extra_fields = 0

    def add_metadata(self, amount: int) -> None:
        self.metadata_bytes += amount
        if self.metadata_bytes > MAX_METADATA_BYTES:
            raise ProfileError("ZIP metadata exceeds the 4 MiB profile limit")

    def add_extra_fields(self, amount: int) -> None:
        self.extra_fields += amount
        if self.extra_fields > MAX_EXTRA_FIELDS:
            raise ProfileError("ZIP extra-field count exceeds the profile limit")


def _identity(info: os.stat_result) -> tuple[int, int]:
    return info.st_dev, info.st_ino


def _hash_stream(stream: BinaryIO, expected_size: int) -> tuple[int, str]:
    stream.seek(0)
    digest = hashlib.sha256()
    total = 0
    while True:
        block = stream.read(HASH_CHUNK_BYTES)
        if not block:
            break
        total += len(block)
        if total > MAX_APK_BYTES:
            raise ProfileError("APK exceeds the 512 MiB profile limit")
        digest.update(block)
    if total != expected_size:
        raise ProfileError("APK size changed while hashing")
    return total, digest.hexdigest()


def _read_at(stream: BinaryIO, offset: int, amount: int, file_size: int, label: str) -> bytes:
    if offset < 0 or amount < 0 or offset > file_size or amount > file_size - offset:
        raise ProfileError(f"truncated ZIP structure: {label}")
    stream.seek(offset)
    data = stream.read(amount)
    if len(data) != amount:
        raise ProfileError(f"truncated ZIP structure: {label}")
    return data


def _parse_extra(data: bytes, budget: _Budget, label: str) -> tuple[list[dict[str, int]], str]:
    fields: list[dict[str, int]] = []
    cursor = 0
    while len(data) - cursor >= 4:
        field_id, declared_size = struct.unpack_from("<HH", data, cursor)
        available_size = min(declared_size, len(data) - cursor - 4)
        fields.append({
            "offset": cursor,
            "id": field_id,
            "size": declared_size,
            "availableSize": available_size,
        })
        budget.add_extra_fields(1)
        cursor += 4 + available_size
        if available_size != declared_size:
            break
    tail = data[cursor:]
    if any(item["id"] == 0x0001 for item in fields):
        raise ProfileError(f"ZIP64 extra field is unsupported ({label})")
    return fields, tail.hex()


def _find_eocd(stream: BinaryIO, file_size: int) -> tuple[int, dict[str, int | str]]:
    tail_size = min(file_size, EOCD_BYTES + EOCD_MAX_COMMENT)
    tail_offset = file_size - tail_size
    tail = _read_at(stream, tail_offset, tail_size, file_size, "EOCD search")
    candidates: list[tuple[int, tuple[int, ...]]] = []
    cursor = len(tail)
    signature = struct.pack("<I", EOCD_SIGNATURE)
    while True:
        found = tail.rfind(signature, 0, cursor)
        if found < 0:
            break
        cursor = found
        if found + EOCD_BYTES <= len(tail):
            values = EOCD_HEADER.unpack_from(tail, found)
            comment_length = values[-1]
            if found + EOCD_BYTES + comment_length == len(tail):
                candidates.append((tail_offset + found, values))
    if not candidates:
        raise ProfileError("classic ZIP EOCD is missing or truncated")
    if len(candidates) != 1:
        raise ProfileError("ambiguous ZIP EOCD records")
    offset, values = candidates[0]
    (_, disk_number, central_disk, entries_on_disk, entries_total,
     central_size, central_offset, comment_length) = values
    if (entries_on_disk == ZIP64_SENTINEL_16 or entries_total == ZIP64_SENTINEL_16
            or central_size == ZIP64_SENTINEL_32 or central_offset == ZIP64_SENTINEL_32):
        raise ProfileError("ZIP64 EOCD values are unsupported")
    if disk_number != 0 or central_disk != 0 or entries_on_disk != entries_total:
        raise ProfileError("multi-disk ZIP archives are unsupported")
    if offset >= 20:
        locator = _read_at(stream, offset - 20, 4, file_size, "ZIP64 locator probe")
        if struct.unpack("<I", locator)[0] == ZIP64_LOCATOR_SIGNATURE:
            raise ProfileError("ZIP64 locator is unsupported")
    comment = _read_at(stream, offset + EOCD_BYTES, comment_length, file_size, "EOCD comment")
    return offset, {
        "offset": offset,
        "diskNumber": disk_number,
        "centralDirectoryDisk": central_disk,
        "entriesOnDisk": entries_on_disk,
        "entriesTotal": entries_total,
        "centralDirectorySize": central_size,
        "centralDirectoryOffset": central_offset,
        "commentHex": comment.hex(),
    }


def _decode_name(raw: bytes, flags: int) -> tuple[str, str | None]:
    encoding = "utf-8" if flags & (1 << 11) else "cp437"
    try:
        return encoding, raw.decode(encoding, errors="strict")
    except UnicodeDecodeError:
        return encoding, None


def _unix_attributes(creator_system: int, external_attributes: int) -> tuple[int | None, int | None]:
    if creator_system != 3:
        return None, None
    mode = (external_attributes >> 16) & 0xFFFF
    return mode, stat.S_IFMT(mode)


def _local_entry(
    stream: BinaryIO,
    file_size: int,
    central_offset: int,
    central: dict[str, object],
    ordinal: int,
    budget: _Budget,
) -> tuple[dict[str, object], dict[str, object]]:
    local_offset = int(central["localHeaderOffset"])
    if local_offset >= central_offset:
        raise ProfileError(f"local header offset is outside file data (entry {ordinal})")
    fixed = _read_at(stream, local_offset, LOCAL_HEADER.size, central_offset, f"local header {ordinal}")
    values = LOCAL_HEADER.unpack(fixed)
    (signature, version_needed, flags, method, _mod_time, _mod_date,
     crc32, compressed_size, uncompressed_size, name_length, extra_length) = values
    if signature != LOCAL_SIGNATURE:
        raise ProfileError(f"invalid local header signature (entry {ordinal})")
    if compressed_size == ZIP64_SENTINEL_32 or uncompressed_size == ZIP64_SENTINEL_32:
        raise ProfileError(f"ZIP64 local sizes are unsupported (entry {ordinal})")
    name_offset = local_offset + LOCAL_HEADER.size
    raw_name = _read_at(stream, name_offset, name_length, central_offset, f"local name {ordinal}")
    extra_offset = name_offset + name_length
    raw_extra = _read_at(stream, extra_offset, extra_length, central_offset, f"local extra {ordinal}")
    budget.add_metadata(name_length + extra_length)
    extra_fields, extra_tail = _parse_extra(raw_extra, budget, f"local entry {ordinal}")
    data_offset = extra_offset + extra_length
    central_compressed_size = int(central["compressedSize"])
    if data_offset > central_offset or central_compressed_size > central_offset - data_offset:
        raise ProfileError(f"truncated ZIP entry data (entry {ordinal})")
    data_end = data_offset + central_compressed_size
    prefix_length = min(DATA_PREFIX_BYTES, file_size - data_end)
    budget.add_metadata(prefix_length)
    after_data = _read_at(stream, data_end, prefix_length, file_size, f"post-data prefix {ordinal}")
    local = {
        "headerOffset": local_offset,
        "versionNeeded": version_needed,
        "flags": flags,
        "compressionMethod": method,
        "crc32": crc32,
        "compressedSize": compressed_size,
        "uncompressedSize": uncompressed_size,
        "nameHex": raw_name.hex(),
        "extraHex": raw_extra.hex(),
        "extraFields": extra_fields,
        "extraTailHex": extra_tail,
    }
    data = {
        "offset": data_offset,
        "endOffsetFromCentralSize": data_end,
        "alignmentRemainders": {
            "4": data_offset % 4,
            "4096": data_offset % 4096,
            "16384": data_offset % 16384,
        },
        "afterDataPrefixHex": after_data.hex(),
    }
    differences = [
        label for label, field in DIFFERENCE_FIELDS
        if central[field] != local[field]
    ]
    return local, data | {"differences": differences}


def _read_profile(stream: BinaryIO, file_size: int) -> dict[str, object]:
    budget = _Budget()
    eocd_offset, eocd = _find_eocd(stream, file_size)
    budget.add_metadata(len(str(eocd["commentHex"])) // 2)
    entry_count = int(eocd["entriesTotal"])
    if entry_count > MAX_ENTRIES:
        raise ProfileError("ZIP entry count exceeds the 8192-entry profile limit")
    central_offset = int(eocd["centralDirectoryOffset"])
    central_size = int(eocd["centralDirectorySize"])
    if central_offset > eocd_offset or central_size > eocd_offset - central_offset:
        raise ProfileError("central directory extends past the EOCD")
    central_end = central_offset + central_size
    entries: list[dict[str, object]] = []
    cursor = central_offset
    for ordinal in range(entry_count):
        fixed = _read_at(stream, cursor, CENTRAL_HEADER.size, central_end, f"central header {ordinal}")
        values = CENTRAL_HEADER.unpack(fixed)
        (signature, version_made_by, version_needed, flags, method, _mod_time,
         _mod_date, crc32, compressed_size, uncompressed_size, name_length,
         extra_length, comment_length, disk_start, internal_attributes,
         external_attributes, local_offset) = values
        if signature != CENTRAL_SIGNATURE:
            raise ProfileError(f"invalid central directory signature (entry {ordinal})")
        if (compressed_size == ZIP64_SENTINEL_32 or uncompressed_size == ZIP64_SENTINEL_32
                or local_offset == ZIP64_SENTINEL_32 or disk_start == ZIP64_SENTINEL_16):
            raise ProfileError(f"ZIP64 central values are unsupported (entry {ordinal})")
        if disk_start != 0:
            raise ProfileError("multi-disk ZIP entries are unsupported")
        variable_size = name_length + extra_length + comment_length
        variable_offset = cursor + CENTRAL_HEADER.size
        raw_variable = _read_at(stream, variable_offset, variable_size, central_end,
                                f"central variable fields {ordinal}")
        raw_name = raw_variable[:name_length]
        extra_start = name_length
        raw_extra = raw_variable[extra_start:extra_start + extra_length]
        raw_comment = raw_variable[extra_start + extra_length:]
        budget.add_metadata(variable_size)
        extra_fields, extra_tail = _parse_extra(raw_extra, budget, f"central entry {ordinal}")
        name_encoding, decoded_name = _decode_name(raw_name, flags)
        creator_system = (version_made_by >> 8) & 0xFF
        creator_version = version_made_by & 0xFF
        unix_mode, unix_type_bits = _unix_attributes(creator_system, external_attributes)
        central: dict[str, object] = {
            "headerOffset": cursor,
            "localHeaderOffset": local_offset,
            "versionMadeBy": version_made_by,
            "creatorSystem": creator_system,
            "creatorVersion": creator_version,
            "versionNeeded": version_needed,
            "flags": flags,
            "compressionMethod": method,
            "crc32": crc32,
            "compressedSize": compressed_size,
            "uncompressedSize": uncompressed_size,
            "diskStart": disk_start,
            "internalAttributes": internal_attributes,
            "externalAttributes": external_attributes,
            "unixMode": unix_mode,
            "unixTypeBits": unix_type_bits,
            "dosDirectoryBit": bool(external_attributes & 0x10),
            "nameHex": raw_name.hex(),
            "nameEncoding": name_encoding,
            "decodedName": decoded_name,
            "extraHex": raw_extra.hex(),
            "extraFields": extra_fields,
            "extraTailHex": extra_tail,
            "commentHex": raw_comment.hex(),
        }
        local, data = _local_entry(
            stream, file_size, central_offset, central, ordinal, budget,
        )
        differences = data.pop("differences")
        entries.append({
            "ordinal": ordinal,
            "central": central,
            "local": local,
            "data": data,
            "differences": differences,
        })
        cursor = variable_offset + variable_size
    if cursor != central_end:
        raise ProfileError("central directory size does not match its declared entries")
    if budget.metadata_bytes > MAX_METADATA_BYTES:
        raise ProfileError("ZIP metadata exceeds the 4 MiB profile limit")
    return {
        "format": FORMAT,
        "diagnosticOnly": True,
        "releaseEligible": False,
        "scope": "ZIP metadata observations only; no payload inventory, signature classification or policy acceptance",
        "limits": {
            "apkBytes": MAX_APK_BYTES,
            "entries": MAX_ENTRIES,
            "metadataBytes": MAX_METADATA_BYTES,
            "extraFieldRecords": MAX_EXTRA_FIELDS,
            "reportBytes": MAX_REPORT_BYTES,
        },
        "eocd": eocd,
        "centralDirectory": {
            "offset": central_offset,
            "size": central_size,
            "endOffset": central_end,
            "entryCount": entry_count,
            "gapBeforeEocd": eocd_offset - central_end,
        },
        "entries": entries,
    }


def _serialized_report_size(report: dict[str, object]) -> int:
    try:
        encoded = json.dumps(
            report, ensure_ascii=False, separators=(",", ":"), allow_nan=False,
        ).encode("utf-8", errors="strict")
    except (TypeError, ValueError, UnicodeError) as error:
        raise ProfileError("ZIP profile cannot be serialized as UTF-8 JSON") from error
    size = len(encoded) + 1  # CLI newline is included in the report limit.
    if size > MAX_REPORT_BYTES:
        raise ProfileError("ZIP profile exceeds the 16 MiB report limit")
    return size


def profile_apk(apk: Path) -> dict[str, object]:
    """Return bounded raw ZIP metadata observations without extracting payloads."""
    path = Path(apk)
    try:
        path_info = path.lstat()
        if stat.S_ISLNK(path_info.st_mode) or not stat.S_ISREG(path_info.st_mode):
            raise ProfileError("APK path must name a regular non-symlink file")
        flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
        descriptor = os.open(path, flags)
        with os.fdopen(descriptor, "rb") as stream:
            before_info = os.fstat(stream.fileno())
            if not stat.S_ISREG(before_info.st_mode):
                raise ProfileError("APK descriptor is not a regular file")
            if before_info.st_size > MAX_APK_BYTES:
                raise ProfileError("APK exceeds the 512 MiB profile limit")
            if _identity(before_info) != _identity(path_info):
                raise ProfileError("APK path changed while opening")
            size_before, sha_before = _hash_stream(stream, before_info.st_size)
            profile = _read_profile(stream, size_before)
            size_after, sha_after = _hash_stream(stream, size_before)
            after_info = os.fstat(stream.fileno())
            final_path_info = path.lstat()
            if (size_before != size_after or sha_before != sha_after
                    or _identity(before_info) != _identity(after_info)
                    or _identity(before_info) != _identity(final_path_info)
                    or before_info.st_mtime_ns != after_info.st_mtime_ns
                    or before_info.st_ctime_ns != after_info.st_ctime_ns):
                raise ProfileError("APK changed while collecting ZIP metadata")
            profile["apk"] = {
                "sizeBefore": size_before,
                "sizeAfter": size_after,
                "sha256Before": sha_before,
                "sha256After": sha_after,
                "stable": True,
            }
            _serialized_report_size(profile)
            return profile
    except ProfileError:
        raise
    except (OSError, OverflowError, struct.error) as error:
        raise ProfileError("cannot read a stable APK ZIP profile") from error


def _same_path(left: Path, right: Path) -> bool:
    left_normalized = os.path.normcase(os.path.abspath(os.fspath(left)))
    right_normalized = os.path.normcase(os.path.abspath(os.fspath(right)))
    if left_normalized == right_normalized:
        return True
    try:
        return os.path.samefile(left, right)
    except (FileNotFoundError, NotADirectoryError, OSError):
        return False


def _check_output_path(apk: Path, output: Path) -> None:
    if _same_path(apk, output):
        raise ProfileError("output path aliases the APK")
    if os.path.lexists(output):
        raise ProfileError("output path already exists")
    resolved_apk = apk.resolve(strict=True)
    resolved_output = output.resolve(strict=False)
    if os.path.normcase(os.fspath(resolved_apk)) == os.path.normcase(os.fspath(resolved_output)):
        raise ProfileError("resolved output path aliases the APK")


def _write_new_output(path: Path, data: bytes) -> None:
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0)
    descriptor = -1
    created_identity: tuple[int, int] | None = None
    try:
        descriptor = os.open(path, flags, 0o600)
        created_identity = _identity(os.fstat(descriptor))
        view = memoryview(data)
        while view:
            written = os.write(descriptor, view)
            if written <= 0:
                raise OSError("short write while creating ZIP profile")
            view = view[written:]
        os.close(descriptor)
        descriptor = -1
    except OSError:
        if descriptor >= 0:
            try:
                os.close(descriptor)
            except OSError:
                pass
        if created_identity is not None:
            try:
                current = path.lstat()
                if _identity(current) == created_identity and stat.S_ISREG(current.st_mode):
                    path.unlink()
            except OSError:
                pass
        raise


def _compact_error(error: object) -> str:
    text = " ".join(str(error).split())
    return text[:512] if text else "ZIP profile failed"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apk", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        _check_output_path(args.apk, args.output)
        profile = profile_apk(args.apk)
        encoded = json.dumps(
            profile, ensure_ascii=False, separators=(",", ":"), allow_nan=False,
        ).encode("utf-8", errors="strict") + b"\n"
        if len(encoded) > MAX_REPORT_BYTES:
            raise ProfileError("ZIP profile exceeds the 16 MiB report limit")
        _check_output_path(args.apk, args.output)
        _write_new_output(args.output, encoded)
    except (ProfileError, OSError) as error:
        print(f"apk ZIP profile failed: {_compact_error(error)}", file=sys.stderr)
        return 1
    apk_record = profile["apk"]
    print(
        "APK ZIP profile: "
        f"entries={len(profile['entries'])} size={apk_record['sizeAfter']} "
        f"sha256={apk_record['sha256After']} diagnostic-only"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
