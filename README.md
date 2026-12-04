# MS213x EDID Toolkit

Read-only EDID inspection and offline firmware checksum/diff tooling for MacroSilicon/Ultrasemi **MS213x** USB HDMI capture devices.

> This repository contains **no firmware dumps, no ready-made identity images, no device serials, and no flashing binary**. Bring your own firmware backup.

## What this is

A small, dependency-free Python toolkit for studying the 256-byte EDID block embedded in an MS213xS firmware image (the tested image is 98,356 bytes, `0x18034`; EDID at `0x307`):

- `tools/ms213x_edid_scan.py` — read-only scan of firmware checksums, EDID base/CTA blocks, descriptors, DTDs, name/range/serial tags, and identity patterns.
- `tools/ms213x_edid_diff.py` — read-only comparison of an original image and a candidate image; verifies image/EDID checksums and reports changed regions. `--require-edid-only` rejects changes outside the EDID block (plus the firmware code-checksum bytes).
- `docs/edid-layout.md` — the offsets, checksum formulas, 256-byte constraints, and common parsing traps.
- `docs/edid-extraction.md` — how to read an EDID from a Windows or Linux host, validate it, and record only the fields needed for an identity decision.
- `docs/image-build.md` — the full selective-edit method: which fields to copy, which to keep, checksum order, and offline verification.
- `docs/case-study.md` — a sanitized 256 B vs 384 B case study with the actual field policy and pitfalls, but no serial or raw dump.
- `docs/workflow.md` — a safe backup → scan → offline diff → flash → independent readback workflow, plus recovery notes.

The tools never open a USB device. Flashing is deliberately out of scope. The
docs describe the full extraction/build workflow, but raw target EDID and vendor
firmware are not redistributed.

## Quick start

Python 3.9+; no third-party packages.

```bash
python tools/ms213x_edid_scan.py path/to/firmware.bin

python tools/ms213x_edid_diff.py path/to/original.bin path/to/candidate.bin --require-edid-only
```

`ms213x_edid_diff.py` returns non-zero when the image/EDID checksums are invalid, the firmware magic is wrong, or (with `--require-edid-only`) bytes outside the EDID block changed.

## Scope and safety

- Intended for **your own hardware**, lab work, repair, and interoperability research.
- **Back up the original firmware first** and keep a second copy offline. A flash write is not a normal file edit.
- Disconnect the HDMI source while flashing; power-cycle the USB device before the post-flash readback.
- Do not trust a flasher's exit code alone. Check the text log **and** perform an independent full readback; compare the full SHA-256 and EDID checksums.
- Do not use a “skip verify” option. If erase/verify fails, stop and recover from the original backup.
- This project does **not** provide or endorse HDCP/DRM/anti-cheat/proctoring evasion, device hiding, or bypassing security controls.
- Firmware dumps may be vendor property. Do not upload them, device serials, or machine-specific logs to issues or pull requests.

## Tested hardware

- UGREEN 95348 (MS213xS-family USB HDMI capture device), USB ID `2b89:5348`, firmware image `0x18034` bytes, EDID at `0x307`.
- Other OEM devices using the same MS213xS image layout may work, but verify the size, magic, offsets, and checksums before using anything here.

This is an independent project; it is not affiliated with UGREEN, MacroSilicon/Ultrasemi, VESA, or the upstream flasher author.

## Case study

The sanitized case study documents the actual 256-byte capture EDID vs
384-byte target EDID problem: identity/name replacement, the four occupied
descriptor slots, the missing `0xFF` serial slot, the official `256×160` mode,
the range/CTA conflict, and the 40-byte diff. It contains **no serial value, no
raw EDID, and no firmware**.

See [docs/case-study.md](docs/case-study.md), and the method in
[docs/edid-extraction.md](docs/edid-extraction.md) and
[docs/image-build.md](docs/image-build.md).

## Known limits

A 256-byte EDID is **base block (128 B) + one CTA extension (128 B)**. If the base block already uses all four 18-byte descriptor slots (two DTDs, range, name), there is no free slot for a `0xFF` serial descriptor or a second extension. EDID 1.4 with two extensions, DisplayID, 4K DTDs, or 10-bit color cannot be added “for free” to that layout.

“Zero-loss” means preserving the official timings/descriptors. Changing an identity field can require cascading checksum updates; adding modes may advertise capabilities the capture path does not actually support. Do not assume a larger monitor's EDID can be copied byte-for-byte into a smaller firmware slot.

## Repository layout

```text
.
├── README.md
├── LICENSE
├── SECURITY.md
├── THIRD_PARTY_NOTICES.md
├── .gitignore
├── docs/
│   ├── case-study.md
│   ├── edid-extraction.md
│   ├── edid-layout.md
│   ├── image-build.md
│   └── workflow.md
└── tools/
    ├── ms213x_edid_scan.py
    └── ms213x_edid_diff.py
```

## Acknowledgements

- **[ms213x_flash](https://github.com/steve-m/ms213x_flash)** by Steve Markgraf (MIT) — reference for the MS213x HID/flash protocol, firmware-image layout, and checksum behavior. No upstream source or binary is bundled here.
- **[libusb](https://github.com/libusb/libusb)** and **[hidapi](https://github.com/libusb/hidapi)** — upstream dependencies of the flasher; not bundled in this repository.
- **VESA EDID** — the base/CTA block structure and descriptor layouts follow the published EDID specification; no VESA code is included.

See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for the upstream MIT notice.

## License

Original code and documentation in this repository are released under the MIT License; see [LICENSE](LICENSE). Third-party names, protocols, and code remain subject to their own licenses. All trademarks are the property of their owners.
