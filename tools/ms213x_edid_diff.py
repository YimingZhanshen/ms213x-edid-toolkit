#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Read-only checksum and change-scope checker for MS213xS firmware images."""

from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path


def u16be(data: bytes) -> int:
    return (data[0] << 8) | data[1]


def header_checksum(fw: bytes) -> int:
    return (sum(fw[0x02:0x30]) - sum(fw[0x0C:0x10])) & 0xFFFF


def code_checksum(fw: bytes, trailer: int) -> int:
    return sum(fw[0x30:trailer]) & 0xFFFF


def checksum_ok(block: bytes) -> bool:
    return len(block) == 128 and (sum(block) & 0xFF) == 0


def ranges(offsets: list[int]) -> list[tuple[int, int]]:
    if not offsets:
        return []
    result: list[tuple[int, int]] = []
    start = previous = offsets[0]
    for offset in offsets[1:]:
        if offset == previous + 1:
            previous = offset
            continue
        result.append((start, previous))
        start = previous = offset
    result.append((start, previous))
    return result


def describe_edid(label: str, edid: bytes) -> None:
    base = edid[:128]
    serial = int.from_bytes(base[12:16], "little")
    print(
        f"{label}: mfg={base[8:10].hex()} product=0x{base[10] | (base[11] << 8):04X} "
        f"serial={serial} version={base[18]}.{base[19]} ext={base[126]}"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path, help="original firmware image")
    parser.add_argument("candidate", type=Path, help="candidate firmware image")
    parser.add_argument("--edid-offset", type=lambda value: int(value, 0), default=0x307)
    parser.add_argument("--trailer", type=lambda value: int(value, 0), default=0x18030)
    parser.add_argument(
        "--require-edid-only",
        action="store_true",
        help="fail if bytes outside the EDID block (or the code checksum) differ",
    )
    args = parser.parse_args()

    try:
        original = args.original.read_bytes()
        candidate = args.candidate.read_bytes()
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if len(original) != len(candidate):
        print("FAIL: image sizes differ", file=sys.stderr)
        return 1
    if len(original) < args.edid_offset + 256 or len(original) < args.trailer + 4:
        print("FAIL: image is too short for the requested offsets", file=sys.stderr)
        return 1
    if original[:2] != b"\x3c\xc3" or candidate[:2] != b"\x3c\xc3":
        print("FAIL: firmware magic is not 3C C3", file=sys.stderr)
        return 1

    print(f"original size: {len(original)} bytes, sha256: {hashlib.sha256(original).hexdigest()}")
    print(f"candidate size: {len(candidate)} bytes, sha256: {hashlib.sha256(candidate).hexdigest()}")

    for label, fw in (("original", original), ("candidate", candidate)):
        stored_header = u16be(fw[args.trailer:args.trailer + 2])
        stored_code = u16be(fw[args.trailer + 2:args.trailer + 4])
        calc_header = header_checksum(fw)
        calc_code = code_checksum(fw, args.trailer)
        print(
            f"{label} checksums: header {stored_header:04X}/{calc_header:04X} "
            f"code {stored_code:04X}/{calc_code:04X}"
        )
        if stored_header != calc_header or stored_code != calc_code:
            print(f"FAIL: {label} firmware checksum mismatch", file=sys.stderr)
            return 1

    original_edid = original[args.edid_offset:args.edid_offset + 256]
    candidate_edid = candidate[args.edid_offset:args.edid_offset + 256]
    for label, edid in (("original", original_edid), ("candidate", candidate_edid)):
        if not checksum_ok(edid[:128]) or not checksum_ok(edid[128:256]):
            print(f"FAIL: {label} EDID base/CTA checksum invalid", file=sys.stderr)
            return 1
        describe_edid(label, edid)

    changed = [index for index, (left, right) in enumerate(zip(original, candidate)) if left != right]
    print(f"changed bytes: {len(changed)}")
    for start, end in ranges(changed):
        print(f"  0x{start:05x}..0x{end:05x}  ({end - start + 1} byte{'s' if end != start else ''})")

    if args.require_edid_only:
        allowed = set(range(args.edid_offset, args.edid_offset + 256))
        allowed.update((args.trailer + 2, args.trailer + 3))
        outside = [offset for offset in changed if offset not in allowed]
        if outside:
            print("FAIL: changes outside EDID/code-checksum scope:", file=sys.stderr)
            for start, end in ranges(outside):
                print(f"  0x{start:05x}..0x{end:05x}", file=sys.stderr)
            return 1

    print("PASS: checksums valid; change scope accepted")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
