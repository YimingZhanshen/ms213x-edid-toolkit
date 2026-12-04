# Security policy

This repository contains **read-only Python tooling and documentation**. It
does not include a flasher, firmware images, device dumps, serial numbers, or
machine-specific logs.

## Do not post sensitive device data

Please do not attach firmware dumps, full EDID dumps containing serials, USB
device paths, machine names, or local log files to public issues or pull
requests. A minimal, redacted reproduction is enough for a tooling bug.

## Hardware write risk

Flashing firmware is outside this project's scope. A failed write can leave a
device in ROM/recovery mode or unusable. Back up the original image, verify the
candidate offline, use independent readback, and keep an offline copy of the
backup. The authors provide no warranty for hardware writes.

## Reporting a vulnerability

If you find a security issue in these scripts, use GitHub's private
vulnerability reporting for this repository instead of opening a public issue
with sensitive details.
