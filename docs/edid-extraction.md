# Extracting a monitor EDID

> Use this only on hardware you own or are authorized to service. An EDID can
> contain a serial number and is a device fingerprint. Do not publish a real
> monitor EDID or its serial in this repository or in a public issue.

This document explains how the target display was identified in the case
study. It is a generic procedure; the repository does **not** include a real
monitor dump.

## 1. List active displays

### Windows (PowerShell)

```powershell
Get-PnpDevice -Class Monitor -PresentOnly |
  Select-Object Status, FriendlyName, InstanceId |
  Format-Table -AutoSize
```

Match the entry to the physical port/monitor you are inspecting. Windows can
retain stale monitor entries; prefer the present/active entry and cross-check
the friendly name and connection.

### Linux

```bash
for f in /sys/class/drm/*/edid; do
  [ -s "$f" ] && echo "$f" && wc -c "$f"
done
```

The file with a non-zero size for the connected connector is usually the
active EDID.

## 2. Read the raw EDID on Windows

The monitor EDID is stored below the device instance’s `Device Parameters`
registry key. Use the `InstanceId` from the previous step:

```powershell
$instance = 'DISPLAY\HEC1143\5&00000000&0&UID0000'
$path = "HKLM:\SYSTEM\CurrentControlSet\Enum\$instance\Device Parameters"
$bytes = (Get-ItemProperty -Path $path -Name EDID).EDID
[IO.File]::WriteAllBytes("$PWD\target-edid.bin", $bytes)
```

Use the actual instance ID from your machine; the value above is only a
placeholder shape. Run PowerShell as the same user that can read the
`HKLM\SYSTEM\CurrentControlSet\Enum` tree. Do not paste a real serial-bearing
dump into a public repository.

Alternative: many tools expose the same data through WMI/CIM, for example:

```powershell
Get-CimInstance -Namespace root\wmi -ClassName WmiMonitorID
```

If a monitor driver or GPU vendor tool also exposes an EDID file, prefer a
dump obtained from the active connector and validate it rather than trusting a
cached copy.

## 3. Read on Linux

```bash
# Example: first connected HDMI connector with a non-empty EDID
for f in /sys/class/drm/card*-HDMI-A-*/edid; do
  if [ -s "$f" ]; then
    cp "$f" target-edid.bin
    break
  fi
done
```

For a desktop Linux system, `edid-decode` is a useful independent parser:

```bash
edid-decode target-edid.bin
```

## 4. Validate before using it

- File size should be 128, 256, 384, or another multiple of 128 bytes.
- The first eight bytes must be `00 FF FF FF FF FF FF 00`.
- Each 128-byte block must sum to zero modulo 256.
- The base block’s extension-count byte must match the number of following
  blocks.
- Decode manufacturer, product, numeric serial, week/year, version, feature,
  descriptors, DTDs, and the CTA/DisplayID payloads.
- Do not assume a larger dump means more usable data; the capture firmware may
  only have room for a 256-byte base + one CTA block.

A quick local parse of the first base + CTA block can be done with the scanner
in this repo:

```bash
python tools/ms213x_edid_scan.py target-edid.bin --edid-offset 0
```

The scanner is firmware-oriented, so in this mode it parses the first 256 bytes
as an EDID and does not decode a second extension. Use `edid-decode` when you
need DisplayID or other extension details.

## 5. What to record

Record the fields that are relevant to the identity decision:

- manufacturer ID and product code;
- numeric serial field and whether a `0xFF` serial descriptor exists;
- manufacture week/year;
- EDID version/revision and extension count;
- monitor-name descriptor;
- base/CTA DTDs and physical size;
- range descriptor;
- standard timings and established timings;
- feature byte (DPMS/color/type);
- CTA Video Data Blocks, vendor blocks, and HDR/color metadata.

Keep the raw dump private. Record only the minimum, redacted fields in a public
write-up.

## 6. Do not copy the whole target block

In the case study the capture firmware had a 256-byte base + one CTA block,
while the target monitor EDID was 384 bytes with two extensions. Copying all
384 bytes into the 256-byte slot would overwrite official descriptors/modes and
produce an invalid or misleading EDID.

The next step is therefore selective: choose identity and compatible metadata,
keep the capture device’s official timing/CTA structure, and verify every
changed byte. See [image-build.md](image-build.md).
