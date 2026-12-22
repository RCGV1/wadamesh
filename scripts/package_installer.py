#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Package native builds for offline firmware selection on macOS and Linux."""
from zipfile import ZipFile, ZIP_DEFLATED

from install import NATIVE, ROOT, verified_image

GUIDE = """WadaMesh for Meshtastic — experimental builds for 16 MB ESP32-S3 radios

Extract the entire folder first. Install Python 3.10+ with venv and pip.
On macOS open install.command. On Linux run bash install.command.
The first use needs internet to install esptool. No firmware compilation is needed.

Check the exact board, display and radio before selecting. Back up your settings,
identity and messages. The flash layout changes when switching firmware.
Connect one radio with a USB data cable, close serial monitors, select its port
and type FLASH to confirm. Press Return to cancel. These builds need physical
testing. A successful build does not verify boot, input or radio operation.

Only install archives from trusted sources. See README.md for board limitations.
"""


def package():
    destination = ROOT / "out/WadaMesh-Meshtastic.zip"
    destination.parent.mkdir(exist_ok=True)
    temp = destination.with_suffix(".tmp")
    prefix = "WadaMesh-Meshtastic/"
    with ZipFile(temp, "w", compression=ZIP_DEFLATED) as archive:
        archive.writestr(prefix + "PREBUILT.txt", GUIDE)
        for name in ("install.command", "scripts/install.py", "README.md", "DEVICES.md",
                     "LICENSE", "NOTICE", "assets/meshtastic-m9-contacts.png",
                     "assets/meshtastic-pager-lora.png", "assets/wadamesh-readme-light.svg",
                     "assets/wadamesh-readme-dark.svg"):
            archive.write(ROOT / name, prefix + name)
        for board in NATIVE:
            image, data = verified_image(board)
            archive.writestr(prefix + image.relative_to(ROOT).as_posix(), data)
            record = image.parent / "build-info.json"
            archive.write(record, prefix + record.relative_to(ROOT).as_posix())
    temp.replace(destination)
    print(destination)


if __name__ == "__main__":
    package()
