#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Exercise the native settings UI at the logical sizes used by WadaMesh boards."""
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import sys

ROOT = Path(__file__).resolve().parents[2]
SIM = ROOT / "desktop/build/wadamesh-meshtastic-sim"
sys.path.insert(0, str(ROOT / 'scripts'))
from sim_profiles import SIZES

# Pager uses its own simulator with a fixed landscape panel.
LAYOUTS = {}
for board, size in SIZES.items():
    if board != 'pager':
        LAYOUTS.setdefault(tuple(map(int, size.split('x'))), []).append(board)


def main():
    for (width, height), boards in LAYOUTS.items():
        size = f"{width}x{height}"
        print(f"Testing {size} — {boards}", flush=True)
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            script = folder / "layout.wada"
            script.write_text('wait 3600\nexpect-state "node_count" "4"\n'
                              'click-text "Settings"\nwait 400\nclick-text "LoRa"\n'
                              'wait 400\nexpect-value "Region" "US"\nshot region\nquit\n')
            subprocess.run([SIM, "--size", size, "--headless", "--script", script, "--shots", folder],
                           env=dict(os.environ, WADA_NET="0", WADA_DATA_DIR=str(folder / "data")),
                           check=True, timeout=45)
            actual = struct.unpack(">II", (folder / "region.png").read_bytes()[16:24])
            if actual != (width, height):
                raise RuntimeError(f"{size} rendered at {actual}")


if __name__ == "__main__":
    main()
