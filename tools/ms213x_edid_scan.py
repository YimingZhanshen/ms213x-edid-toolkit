#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Read-only firmware/EDID scanner for MS213xS capture images."""

from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

EDID_HEADER = bytes.fromhex("00ffffffffffff00")
DESCRIPTOR_TAGS = {
    0xFC: "name",
    0xFD: "range",
    0xFE: "ascii",
    0xFF: "serial",
}


def u16be(data: bytes) -> int:
    return (data[0] << 8) | data[1]


def u16le(data: bytes) -> int:
    return data[0] | (data[1] << 8)


def manufacturer(data: bytes) -> str:
    value = u16be(data)
    return "".join(chr(((value >> shift) & 0x1F) + 64) for shift in (10, 5, 0))


def checksum_ok(block: bytes) -> bool:
    return len(block) == 128 and (sum(block) & 0xFF) == 0


def header_checksum(fw: bytes) -> int:
    return (sum(fw[0x02:0x30]) - sum(fw[0x0C:0x10])) & 0xFFFF


def code_checksum(fw: bytes, trailer: int) -> int:
    return sum(fw[0x30:trailer]) & 0xFFFF


def dtd_size(d: bytes) -> tuple[int, int]:
    return d[12] | ((d[14] & 0xF0) << 4), d[13] | ((d[14] & 0x0F) << 8)


def print_dtd(label: str, d: bytes) -> None:
    pixel_clock_khz = u16le(d[0:2]) * 10
    hactive = d[2] | ((d[4] & 0xF0) << 4)
    hblank = d[3] | ((d[4] & 0x0F) << 8)
    vactive = d[5] | ((d[7] & 0xF0) << 4)
    vblank = d[6] | ((d[7] & 0x0F) << 8)
    hsize, vsize = dtd_size(d)
    print(
        f"  {label}: {pixel_clock_khz / 1000:.3f} MHz, "
        f"{hactive}x{vactive} active, {hactive + hblank}x{vactive + vblank} total, "
        f"physical {hsize}x{vsize} mm"
    )


def print_descriptor(index: int, d: bytes) -> None:
    if d[0] or d[1]:
        print_dtd(f"descriptor {index} (DTD)", d)
        return

    tag = d[3]
    payload = d[5:18].split(b"\n", 1)[0].decode("ascii", "replace")
    if tag == 0xFD:
        min_v, max_v, min_h, max_h, max_clock = d[5], d[6], d[7], d[8], d[9]
        print(
            f"  descriptor {index}: range "
            f"{min_v}-{max_v} Hz, {min_h}-{max_h} kHz, max clock {max_clock * 10} MHz"
        )
    else:
        name = DESCRIPTOR_TAGS.get(tag, f"tag {tag:02x}")
        print(f"  descriptor {index}: {name} {payload!r}")


def scan(fw: bytes, edid_offset: int, trailer: int) -> int:
    print(f"file length: {len(fw)} bytes")
    print(f"sha256: {hashlib.sha256(fw).hexdigest()}")

    if len(fw) < edid_offset + 256:
        print("error: image is shorter than the EDID block", file=sys.stderr)
        return 1

    if len(fw) >= trailer + 4:
        print(f"magic: {fw[:2].hex()}")
        print(
            "header checksum: "
            f"stored={u16be(fw[trailer:trailer + 2]):04X} "
            f"calculated={header_checksum(fw):04X}"
        )
        print(
            "code checksum: "
            f"stored={u16be(fw[trailer + 2:trailer + 4]):04X} "
            f"calculated={code_checksum(fw, trailer):04X}"
        )
    else:
        print("warning: image does not contain the expected trailer/checksums")

    print("identity patterns:")
    for label, pattern in (
        ("EDID header", EDID_HEADER),
        ("name descriptor", bytes.fromhex("000000fc00")),
        ("range descriptor", bytes.fromhex("000000fd00")),
        ("serial descriptor", bytes.fromhex("000000ff00")),
        ("ASCII descriptor", bytes.fromhex("000000fe00")),
    ):
        hits = [
            f"0x{i:x}"
            for i in range(len(fw) - len(pattern) + 1)
            if fw[i:i + len(pattern)] == pattern
        ]
        print(f"  {label}: {', '.join(hits) if hits else 'none'}")

    edid = fw[edid_offset:edid_offset + 256]
    base = edid[:128]
    cta = edid[128:256]

    print(f"EDID @ 0x{edid_offset:x}: base checksum {'OK' if checksum_ok(base) else 'INVALID'}")
    print(f"EDID CTA checksum: {'OK' if checksum_ok(cta) else 'INVALID'}")
    print(f"  manufacturer: {manufacturer(base[8:10])}")
    print(f"  product: 0x{u16le(base[10:12]):04X}")
    print(f"  numeric serial: {int.from_bytes(base[12:16], 'little')}")
    print(f"  manufacture: week {base[16]}, year {1990 + base[17]}")
    print(f"  EDID version: {base[18]}.{base[19]}")
    print(f"  feature byte: 0x{base[24]:02X}")
    print(f"  extension count: {base[126]}")
    print(f"  standard timings: {base[38:54].hex()}")

    print("base descriptors:")
    for index in range(4):
        start = 54 + 18 * index
        print_descriptor(index, base[start:start + 18])

    print(f"CTA header: {cta[:4].hex()}")
    dtd_offset = cta[2]
    print(f"  DTD offset: {dtd_offset} (0x{dtd_offset:02x})")
    if not 4 <= dtd_offset <= 127:
        print("  warning: CTA DTD offset is outside the expected range")
    else:
        pos = 4
        while pos < dtd_offset:
            tag = cta[pos] >> 5
            length = cta[pos] & 0x1F
            end = pos + 1 + length
            if end > dtd_offset:
                print("  warning: CTA data block overruns DTD offset")
                break
            print(f"  data block @{pos}: tag={tag} length={length} payload={cta[pos + 1:end].hex()}")
            pos = end

        pos = dtd_offset
        index = 0
        while pos + 18 <= 127 and (cta[pos] or cta[pos + 1]):
            print_dtd(f"CTA DTD {index}", cta[pos:pos + 18])
            pos += 18
            index += 1

    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("firmware", type=Path, help="MS213xS firmware image to scan")
    parser.add_argument("--edid-offset", type=lambda value: int(value, 0), default=0x307)
    parser.add_argument("--trailer", type=lambda value: int(value, 0), default=0x18030)
    args = parser.parse_args()

    try:
        fw = args.firmware.read_bytes()
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    return scan(fw, args.edid_offset, args.trailer)


if __name__ == "__main__":
    raise SystemExit(main())
