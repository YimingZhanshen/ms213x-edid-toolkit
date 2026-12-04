# Safe workflow

This project does not flash devices. The workflow below assumes you use a
separate, trusted flasher for your own hardware. A write can brick a device;
treat the original backup as the primary artifact.

## 1. Read-only backup

1. Disconnect the HDMI source.
2. Read the current firmware to a new file; never overwrite the only copy.
3. Read a second time to a different file and compare hashes.
4. Keep the original backup offline, not only in the working directory.
5. Scan it:

```bash
python tools/ms213x_edid_scan.py original.bin
```

Record the full SHA-256, image size, magic, header/code checksum values, EDID
checksums, and the EDID identity/descriptor map.

## 2. Build and inspect a candidate offline

Make a candidate image in a separate file. Then:

```bash
python tools/ms213x_edid_diff.py original.bin candidate.bin --require-edid-only
```

The strict mode should report that changes are confined to the EDID block plus
the firmware code-checksum bytes. Investigate every unexpected range before
continuing. Check:

- firmware size and magic unchanged;
- header/code checksums recalculated and stored correctly;
- EDID base and CTA checksums both zero;
- descriptor slots still parse as expected;
- DTD timing bytes unchanged if the goal is zero-loss;
- the official standard timings/modes are still present;
- no USB VID/PID/string or other code region changed.

Do not rely on “it looks right” from a visual hex dump. Use the checksums and a
second implementation/readback.

## 3. Optional flashing (outside this repo)

Use only a flasher you trust, with a verified candidate and a verified original
backup. Typical precautions:

- disconnect HDMI while writing;
- keep the original backup available;
- do not use a skip-verification flag;
- watch the text log for erase/write/verify failures;
- treat a non-zero exit code as inconclusive, not automatically a failure or
  success;
- after the write, power-cycle the USB device and perform an independent full
  readback;
- compare the full image SHA-256, not only the displayed “Done”/“Success”
  message.

## 4. Post-flash checks

- Full readback must equal the candidate image byte-for-byte.
- EDID base/CTA checksums must be valid.
- Reconnect the HDMI source and verify the expected display identity and mode
  list.
- On Windows, check both the monitor entry and the HDMI audio endpoint name if
  the source caches display names; an old endpoint may persist until a source
  reboot.
- Keep the pre-flash readback, write log, post-flash readback, and post-power-
  cycle readback as evidence.

## 5. Recovery

If the device no longer opens normally:

1. Try ROM/recovery mode; for the tested family the ROM ID is `345f:0001`.
2. Use the upstream flasher’s supported ROM entry to write the original backup.
3. Verify the text log and perform an independent readback.
4. Do not repeatedly erase/write, and do not attempt unverified hardware
   recovery procedures. If no documented recovery path exists, stop and seek
   vendor support.

The upstream project is a good place to check current device-table support and
recovery behavior: <https://github.com/steve-m/ms213x_flash>.

## 6. Do not commit

Never commit firmware images, readbacks, full EDID dumps containing serials,
machine names, local paths, or logs with device identifiers. The repository’s
`.gitignore` blocks common dump/log/binary extensions, but it is not a
substitute for reviewing `git status` before every commit.
