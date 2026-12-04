# Building a 256-byte identity image

> This is an offline method, not a ready-made image. No firmware or monitor EDID
> is included in this repository. Work only on your own hardware and keep the
> original firmware backup offline.

The case study used a 98,356-byte (`0x18034`) MS213xS image with the EDID at
`0x307`, 256 bytes (base + one CTA). The target monitor was 384 bytes with two
extensions. The image is **not** a copy of the target EDID; it is a selective
edit of the capture device’s official EDID.

## 1. Start from the verified original

Name the original backup and candidate separately. Never overwrite the only
backup. Record the original SHA-256 and scan it:

```bash
python tools/ms213x_edid_scan.py original.bin
```

The candidate must keep:

- firmware size and magic `3C C3`;
- header bytes `0x00–0x2F`, except an intentional header edit if you know why;
- all code outside the EDID block;
- USB VID/PID/strings if the goal is capture-side identity only;
- the official DTD timing bytes and CTA data blocks when the goal is zero-loss.

## 2. Decide field policy

A useful policy is: **copy identity, not capability**.

| Field | Case-study choice | Reason |
|---|---|---|
| Manufacturer / product / week-year | copy target base `8..17` | this is the visible identity |
| Numeric serial | copy target `12..15` if desired | it is only 32-bit; it is not a `0xFF` string |
| Monitor name descriptor | copy target 13-byte name payload | source tools display this name |
| Feature/DPMS byte | explicit value, e.g. `0x3B` | makes DPMS/sRGB bits normal; verify target semantics |
| Physical size in DTDs | optional, consistent target size | bytes 12–14; do not change timing bytes |
| Range descriptor | optional, conservative | do not copy a range that conflicts with retained 30 Hz CTA modes |
| Standard timings | keep official | the official `256×160` is a real Windows-listed mode |
| Base DTDs | keep official | preserves 1080p60/720p144 etc. |
| CTA data/DTDs | keep official | preserves 1440p/4K VIC/audio structure |
| Chromaticity / EDID version | keep official in the zero-loss case | changing them changes color/version semantics |
| `0xFF` serial descriptor | not added | all four base descriptor slots are occupied |
| EDID 1.4 / second extension / DisplayID | not added | no room in 256 bytes |

If the target has a serial descriptor, its value is not automatically copied.
A `0xFC` name descriptor can be copied into the existing name slot; a `0xFF`
serial needs its own 18-byte descriptor slot, which the tested layout does not
have. Do not silently replace a real DTD or range descriptor to make room.

## 3. Edit the base block

Use an 18-byte descriptor helper rather than assuming a fixed name offset:

```python
def find_desc(base, tag):
    for i in range(4):
        d = base[54 + 18 * i:54 + 18 * i + 18]
        if d[0] == 0 and d[1] == 0 and d[2] == 0 and d[3] == tag:
            return i, d
    raise ValueError(f"descriptor {tag:#x} not found")


base = bytearray(fw[0x307:0x387])
target_base = bytearray(target_edid[:128])

# Identity: manufacturer, product, numeric serial, week/year.
base[8:18] = target_base[8:18]

# Monitor name: copy the 13-byte payload, preserving newline/padding.
_, target_name = find_desc(target_base, 0xFC)
_, name = find_desc(base, 0xFC)
name[5:18] = target_name[5:18]
base[108:126] = name  # only if the name descriptor is the fourth slot

# Optional metadata. Only do this after checking the target semantics.
base[24] = 0x3B  # DPMS/RGB/sRGB in the tested case

# Optional physical size: DTD bytes 12..14, not timing bytes.
dtd0 = bytearray(base[54:72])
dtd0[12:15] = bytes.fromhex("555021")  # 597 x 336 mm in the case study
base[54:72] = dtd0
```

The fixed `base[108:126]` assignment above is valid only when the name
descriptor is slot 4. In another layout, write the descriptor back at its
actual slot: `base[54 + 18 * index:54 + 18 * index + 18] = name`.

Do not edit DTD bytes 0–11 or 15–17 when only changing physical size. For a
CTA DTD, use the CTA block’s DTD offset rather than assuming 45.

## 4. Recompute checksums in the right order

1. Recompute the base block checksum.
2. Recompute the CTA checksum if CTA bytes changed.
3. Put the blocks back into the firmware image.
4. Recompute the firmware code checksum over `0x30..0x1802F`.
5. Verify the stored header checksum still matches.

```python
base[127] = (0x100 - (sum(base[:127]) & 0xFF)) & 0xFF
cta[127] = (0x100 - (sum(cta[:127]) & 0xFF)) & 0xFF

fw[0x307:0x387] = base
fw[0x387:0x407] = cta

code_ck = sum(fw[0x30:0x18030]) & 0xFFFF
fw[0x18032:0x18034] = code_ck.to_bytes(2, "big")
```

The observed firmware header formula is:

```text
header_ck = (sum(fw[0x02:0x30]) - sum(fw[0x0C:0x10])) & 0xFFFF
```

Do not assume an EDID edit keeps the header checksum unchanged: verify it.
If the base block or CTA is invalid, stop; do not “fix” the checksum to hide a
wrong offset.

## 5. Verify before writing

```bash
python tools/ms213x_edid_diff.py original.bin candidate.bin --require-edid-only
```

The strict check should show only EDID bytes and the code-checksum bytes.
Inspect the changed ranges and confirm:

- identity/name fields changed as intended;
- DTD timing bytes are unchanged if zero-loss;
- standard timings and official modes remain;
- CTA data blocks and DTD count are unchanged;
- no USB strings/VID/PID or other code changed;
- both EDID checksums and both firmware checksums are valid.

The case-study image changed 40 bytes, all in the intended EDID/metadata scope
(plus the code checksum); the exact number is not a universal target.

## 6. Flash and readback

Flashing is outside this repository. Use a trusted flasher, disconnect HDMI,
do not use a skip-verify option, and after writing:

1. read back the full image and compare its SHA-256 to the candidate;
2. power-cycle USB and read back again;
3. compare again;
4. reconnect the source and inspect the monitor identity and mode list.

A flasher’s success text and exit code are not enough. Keep the original
backup, pre-flash readback, write log, post-flash readback, and post-power-cycle
readback. See [workflow.md](workflow.md).

## 7. Case-study notes

The sanitized case study is in [case-study.md](case-study.md). It covers the
actual 256-byte vs 384-byte constraints, why the official `256×160` timing was
kept, why no `0xFF` serial was added, and why the target’s 4K/10-bit/range
values were not copied.

## 8. Common mistakes

- Copying the whole 384-byte target EDID into a 256-byte slot.
- Replacing a real DTD with a serial descriptor.
- Changing range limits to values that contradict retained CTA modes.
- Editing physical-size bytes but accidentally changing timing bytes.
- Treating CTA byte 2 as a nibble instead of a DTD byte offset.
- Forgetting that the firmware code checksum covers the EDID bytes.
- Trusting a visual hex diff or a flasher exit code.
- Publishing the target’s raw EDID or serial as a “sample”.
