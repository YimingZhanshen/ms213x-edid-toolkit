# MS213xS firmware / EDID layout notes

These notes describe the layout observed in a 98,356-byte (`0x18034`) MS213xS
firmware image. Other OEM images may differ; verify size, offsets, and
checksums before editing anything.

## 1. Firmware image

| Offset | Size | Meaning |
|---|---:|---|
| `0x0000` | 2 | Magic `3C C3` |
| `0x0002` | `0x2E` | Firmware header |
| `0x0030` | `0x18000` | Code / data |
| `0x18030` | 2 | Header checksum, big-endian |
| `0x18032` | 2 | Code checksum, big-endian |

The observed checksum rules are:

```text
header_ck = (sum(fw[0x02:0x30]) - sum(fw[0x0C:0x10])) & 0xFFFF
code_ck   = sum(fw[0x30:0x18030]) & 0xFFFF
```

The stored values are big-endian at `0x18030` and `0x18032`. Editing EDID
bytes changes the code checksum, so it must be recalculated after the EDID
checksum is fixed. The header checksum usually does not change for an EDID-only
edit, but verify it rather than assuming.

## 2. Embedded EDID

In the tested image the EDID starts at `0x307` and is 256 bytes:

```text
0x307 .. 0x386    base block (128 bytes)
0x387 .. 0x406    CTA-861 extension (128 bytes)
```

The base block’s byte `126` (`0x7E`) is the extension count. In this layout it
is `1`, so there is exactly one CTA block and no DisplayID extension.

### Base block fields

| Offset in base | Size | Meaning |
|---|---:|---|
| `0x00` | 8 | Fixed header `00 FF FF FF FF FF FF 00` |
| `0x08` | 2 | Manufacturer ID (big-endian, 3×5-bit letters) |
| `0x0A` | 2 | Product code, little-endian |
| `0x0C` | 4 | Numeric serial, little-endian |
| `0x10` | 1 | Week of manufacture |
| `0x11` | 1 | Year minus 1990 |
| `0x12` | 2 | EDID version/revision |
| `0x14` | 5 | Video input / feature support |
| `0x19` | 10 | Chromaticity coordinates |
| `0x23` | 3 | Established timings |
| `0x26` | 16 | Standard timings (8 × 2 bytes) |
| `0x36` | 72 | Four 18-byte descriptor slots |
| `0x7E` | 1 | Extension count |
| `0x7F` | 1 | Checksum |

The four descriptor slots start at base offsets `0x36`, `0x48`, `0x5A`, and
`0x6C` (54, 72, 90, 108). Each is 18 bytes:

- A detailed timing descriptor (DTD) normally starts with a non-zero pixel
  clock in bytes 0–1.
- A display descriptor starts with `00 00 00` and has a tag at byte 3:
  - `0xFC` — monitor name
  - `0xFD` — range limits
  - `0xFE` — ASCII string
  - `0xFF` — serial number
- A descriptor’s 13-byte payload begins at byte 5.

If all four slots are occupied by two DTDs, a range descriptor, and a name
descriptor, there is **no free slot** for a `0xFF` serial descriptor. Removing
a real DTD or range descriptor to make room is not zero-loss.

### DTD physical size

In an 18-byte DTD, physical size is encoded in bytes 12–14, not in the timing
bytes 0–11 or 15–17:

```text
h_size_mm = d[12] | ((d[14] & 0xF0) << 4)
v_size_mm = d[13] | ((d[14] & 0x0F) << 8)
```

Changing physical size alone should not change the timing; do not accidentally
alter horizontal/vertical active or blanking fields.

## 3. CTA-861 extension

| Offset in CTA | Meaning |
|---|---|
| `0x00` | Extension tag `0x02` |
| `0x01` | Revision, commonly `0x03` |
| `0x02` | DTD offset in this block |
| `0x03` | Flags |
| `0x04 .. dtd_offset-1` | Data blocks |
| `dtd_offset ..` | DTDs, 18 bytes each, terminated by zero padding |
| `0x7F` | Checksum |

The DTD offset is a **byte offset** (for example `0x2D` = 45), not a packed
nibble. A parser that treats it as a nibble will report false DTD positions.

A CTA data block starts with one byte: tag in the top 3 bits, payload length in
the low 5 bits. The next `length` bytes are the payload. A Video Data Block’s
payload is a list of VIC codes; VIC numbering is not the same as a resolution
label, so map VICs carefully.

## 4. EDID checksums

Both the base block and the CTA extension end with a one-byte checksum such
that the whole 128-byte block sums to zero modulo 256:

```text
checksum = (0x100 - (sum(block[:127]) & 0xFF)) & 0xFF
```

After editing any EDID byte, recompute the affected block’s checksum. Then
recompute the firmware code checksum at `0x18032`. Do not “fix” a bad checksum
silently; an invalid EDID checksum is a symptom that the edit or offset is
wrong.

## 5. 256-byte ceiling

A 256-byte EDID is base + one extension. It cannot simultaneously hold:

- two extensions (for example CTA + DisplayID),
- a full EDID 1.4 descriptor set with a serial string, and
- a larger DTD/mode set,

if the original base descriptors already fill all four slots. This is a
structural limit, not a checksum problem. Adding a mode or serial descriptor
usually means removing something else, and may advertise capabilities the
capture path cannot deliver.

Keep the official timing/CTA descriptors if the goal is to preserve device
functionality. Verify every change with `ms213x_edid_diff.py
--require-edid-only` before writing anything.
