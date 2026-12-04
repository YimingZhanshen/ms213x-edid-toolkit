# Sanitized case study: 256-byte capture EDID vs 384-byte monitor

This is a redacted reconstruction of the project’s hardware study. It contains
no raw firmware, no monitor EDID binary, no serial value, and no machine-specific
logs. It is a case study, not a universal recipe.

## Devices

| Role | Device | EDID/firmware |
|---|---|---|
| Capture | UGREEN 95348, MS213xS-family USB HDMI capture | 98,356-byte firmware; EDID at `0x307`; 256 B |
| Target | 27G7S-PRO (HEC/HEC1143) | 384 B; EDID 1.4; two extensions |
| Result | same capture device | 256 B; EDID 1.3; one CTA extension |

The target’s serial descriptor value is deliberately omitted. The goal of the
public write-up is the method, not a device fingerprint.

## Before / target / result

| Item | Official capture | Target monitor | Final candidate |
|---|---|---|---|
| Manufacturer/product | UGR / `0x5348` | HEC / `0x1143` | HEC / `0x1143` |
| Name | `UGREEN-95348` | `27G7S-PRO` | `27G7S-PRO` |
| EDID size/version/extensions | 256 B / 1.3 / 1 CTA | 384 B / 1.4 / 2 | 256 B / 1.3 / 1 CTA |
| Base DTDs | 1080p60, 720p144 | includes 4K-class timings | official DTDs unchanged |
| Standard timings | includes 256×160 | different | official timings kept |
| Range | 24–80 Hz / 30–100 kHz / 300 MHz | 48–180 Hz / 30–255 kHz / 1600 MHz | 24–144 Hz / 30–240 kHz / 300 MHz |
| Feature byte | `0x02` | DPMS monitor | `0x3B` |
| Physical size | 708×398 and 597×336 mm | 597×336 mm | all DTDs 597×336 mm |
| Color/10-bit | official chromaticity | wide gamut / 10-bit | official; no 10-bit |
| Serial | numeric only, no `0xFF` descriptor | `0xFF` serial exists (value omitted) | no `0xFF` slot |
| CTA | 3× 1440p DTDs + 4K VICs | target CTA/DisplayID | official CTA unchanged |

The final image changed **40 bytes**: identity/name/feature/physical-size/range
and checksum bytes. The independent diff check reported no changes outside the
EDID block except the firmware code-checksum bytes.

## Why the target was not copied wholesale

- The target is 384 B with two extensions; the capture firmware has a 256-byte
  base + CTA slot.
- The official base block already uses all four descriptor slots: two DTDs,
  range, and name. There is no slot for a `0xFF` serial descriptor.
- The target’s EDID 1.4/2-extension/4K/10-bit data cannot be added without
  removing official descriptors or advertising capabilities the capture path
  may not support.
- The target’s range would conflict with retained lower-refresh CTA modes; the
  candidate uses a conservative range instead.
- The official `256×160` standard timing is a real mode listed by Windows, so
  it was kept. A “cleaner” image that removes it is not zero-loss.

## Source-side result

The HDMI source reported the expected manufacturer/product/name, a 27-inch
physical size, DPMS Active-Off, and the capture device’s official timing modes.
It did not report the target’s 4K/10-bit capabilities.

A deep checker can still distinguish this from the real monitor by:

- absent `0xFF` serial vs target serial;
- EDID 1.3/one CTA vs 1.4/two extensions;
- different color gamut/10-bit support;
- different range and mode list;
- no 4K DTD.

A checker that only reads manufacturer/product/name/hardware ID sees the target
identity. That is the intentional scope of this case.

## Pitfalls this case hit

1. **Replacing a real DTD for a serial descriptor is not zero-loss.** An early
   variant replaced the 720p144 DTD with a `0xFF` serial; it was not used.
2. **Removing 256×160 loses a real Windows mode.** A monitor-style variant
   removed it; the source baseline showed it was actually listed, so the final
   image kept it.
3. **Source-side EDID parsers can be wrong.** The report misread established
   timings/range/CTA offsets and produced a 261-byte paste with extra zeros;
   the raw 256-byte checksummed image was authoritative.
4. **The tool’s exit code is not success criteria.** The write returned a
   non-zero code while the text log and independent readbacks showed success.
5. **Audio endpoint names can be cached.** The source may keep an old HDMI
   audio endpoint name until it is rebooted; check the active endpoint and stale
   entries separately from the EDID.
6. **CTA byte 2 is a byte offset.** Treating it as a nibble creates false DTD
   positions.
7. **Physical size is not timing.** DTD bytes 12–14 carry size; keep bytes 0–11
   and 15–17 unchanged when only changing size.
8. **Code checksum covers EDID.** Recompute the firmware code checksum after
   fixing the base/CTA checksums.

## What is not in the repository

No original firmware, target EDID binary, readback, serial, source-machine
report, or flashing binary is included. To reproduce the method, use your own
capture firmware backup and your own target monitor EDID, then follow
[edid-extraction.md](edid-extraction.md), [image-build.md](image-build.md), and
[workflow.md](workflow.md).
