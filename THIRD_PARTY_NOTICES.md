# Third-party notices

This repository is an independent toolkit. It does not bundle upstream
binaries or firmware images. The following projects informed or support the
work:

## ms213x_flash

- Project: `ms213x_flash` — MS213x USB 3 HDMI capture stick flasher
- Author: Steve Markgraf
- Source: https://github.com/steve-m/ms213x_flash
- License: MIT
- Use here: reference for the MS213x HID/flash protocol, firmware-image
  layout, and checksum behavior. No upstream source or binary is included.

The upstream MIT notice is reproduced below:

```text
MIT License

Copyright (C) 2026 Steve Markgraf

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## libusb and hidapi

The upstream flasher uses libusb and hidapi for USB/HID access. They are not
bundled or required by the Python tools in this repository.

- libusb: https://github.com/libusb/libusb
- hidapi: https://github.com/libusb/hidapi

Refer to those projects for their current license terms and notices.

## VESA EDID

The EDID base block, CTA extension, descriptor, and display-timing layouts
follow the published VESA EDID specification. No VESA code is included.
VESA and EDID are trademarks or registered trademarks of their respective
owners.
