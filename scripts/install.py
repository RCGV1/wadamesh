#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Choose a WadaMesh board, build from this checkout and optionally flash over USB."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
NATIVE = {
    "Meshtastic / LilyGo T-Deck / Plus (Plus unverified)": "t-deck",
    "Meshtastic / LilyGo T-LoRa Pager (experimental)": "pager",
    "Meshtastic / ThinkNode M9 (development)": "m9",
    "Meshtastic / Heltec V4 + TFT (development)": "heltec-v4",
    "Meshtastic / Heltec V4-R8 + Expansion Kit V2 (development)": "heltec-r8",
    "Meshtastic / RAK WisMesh Tap V2 16 MB (development)": "rak-tap-v2",
}
STORE = "MeshCore / Tanmatsu (launcher app store)"
S3 = {
    "LilyGo T-Deck / Plus": "LilyGo_TDeck",
    "LilyGo T-Deck Pro PCB V1.0 (experimental)": "LilyGo_TDeck_Pro_v1_0",
    "LilyGo T-Deck Pro PCB V1.1 (experimental)": "LilyGo_TDeck_Pro_v1_1",
    "LilyGo T-Deck Max (experimental)": "LilyGo_TDeck_Max",
    "LilyGo T-LoRa Pager LR1121": "tlora_pager_lr1121",
    "LilyGo T-LoRa Pager SX1262": "tlora_pager_sx1262",
    "Heltec V4 + TFT": "heltec_v4_tft",
    "Heltec V4-R8 + Expansion Kit V2": "heltec_v4_r8_tft",
    "Elecrow ThinkNode M9": "ThinkNode_M9",
    "Elecrow CrowPanel Advance 3.5 + SX1262": "crowpanel_35",
    "Elecrow CrowPanel Advance 5.0 V1.1+ + SX1262": "crowpanel_50",
    "RAK WisMesh Tap V2": "rak_tap_v2",
    "Attaky Mesh Series": "attaky_mesh_series",
    "Seeed SenseCAP Indicator D1L (experimental)": "sensecap_indicator",
    "Seeed Wio Tracker L2 (development)": "wio_tracker_l2",
}
PIO = {"MeshCore / " + name: prefix + "_companion_radio" +
       ("_usb_tcp" if prefix.startswith("heltec_") else "") + "_touch"
       for name, prefix in S3.items()}
P4 = {}
for panel in ("AMOLED", "TFT-LCD"):
    for radio in ("SX1262", "LR2021"):
        for legacy in (False, True):
            backend = "legacy ESP-AT" if legacy else "hosted"
            P4[f"MeshCore / LilyGo T-Display P4 {panel} + {radio} ({backend})"] = (
                "tdisplay_p4", {"WADA_P4_LCD": "1" if panel == "TFT-LCD" else "",
                                "WADA_P4_LR2021": "1" if radio == "LR2021" else "",
                                "WADA_P4_LEGACY_AT": "1" if legacy else ""})
for rev in ("1.0", "1.1", "1.2"):
    P4[f"MeshCore / CrowPanel Advanced 10.1 V{rev} + SX1262 (experimental)"] = (
        "crowpanel_p4_101", {"WADA_CP_REV": rev})
BOARDS = [*NATIVE, *PIO, *P4, STORE]


def menu(items, prompt):
    for i, item in enumerate(items, 1):
        print(f"{i:2}. {item}")
    while True:
        choice = input(prompt).strip()
        if not choice:
            raise SystemExit("Cancelled.")
        if choice.isdecimal() and 1 <= int(choice) <= len(items):
            return items[int(choice) - 1]
        print("Enter a listed number or press Return to cancel.")


def run(*args, env=None):
    subprocess.run(args, cwd=ROOT, env=env, check=True)


def platformio():
    python = ROOT / ".installer/meshtastic/penv/bin/python"
    if not python.exists():
        run(sys.executable, "-m", "venv", python.parent.parent)
    if subprocess.run([python, "-c", "import platformio, sys; "
                       "sys.exit(platformio.__version__ != '6.2.0')"],
                      stderr=subprocess.DEVNULL).returncode:
        run(python, "-m", "pip", "install", "platformio==6.2.0")
    return python


def confirm(board, python):
    ports = subprocess.check_output([
        python, "-c", "from serial.tools.list_ports import comports; "
        "print(''.join(f'{p.device}  {p.description}\\n' for p in comports() "
        "if p.vid is not None))"], text=True).strip().splitlines()
    if not ports:
        raise SystemExit("No USB serial port found. Check the data cable, driver and boot mode.")
    port = menu(ports, "USB port number (Return cancels): ").split()[0]
    print(f"Replace firmware on {port} with {board}? Settings and messages may be lost.")
    if input("Type FLASH to continue: ").strip() != "FLASH":
        raise SystemExit("Cancelled. No upload requested.")
    return port


def verified_image(board):
    """Check the selected factory image and its application before USB access."""
    key = NATIVE[board]
    folder = ROOT / "out/meshtastic" / key
    image = folder / f"firmware-wadamesh-{key}.factory.bin"
    record = json.loads((folder / "build-info.json").read_text())
    data = image.read_bytes()
    if not isinstance(record, dict) or not isinstance(record.get("artifacts"), dict):
        raise RuntimeError("Invalid build record. Rebuild before flashing.")
    source = record.get("factory_source", "")
    environment = "t-deck-tft" if key == "t-deck" else "wada-" + key
    digest = hashlib.sha256(data).hexdigest()
    if (record.get("board") != key or not isinstance(source, str)
            or not source.startswith(f"firmware-{environment}-") or not source.endswith(".factory.bin")
            or record["artifacts"].get(source) != digest
            or record["artifacts"].get(source.replace(".factory.bin", ".bin")) != hashlib.sha256(data[0x10000:]).hexdigest()
            or len(data) < 0x10010 or data[0] != 0xe9 or data[0x10000] != 0xe9):
        raise RuntimeError("Factory image and board record do not match. Rebuild before flashing.")
    return image, data


def flash_built(board):
    image, data = verified_image(board)
    print(f"Using {image}\nSHA-256 {hashlib.sha256(data).hexdigest()}")
    python = ROOT / ".installer/meshtastic/penv/bin/python"
    if not python.exists() or subprocess.run([python, "-c", "import esptool, serial"],
                                             stderr=subprocess.DEVNULL).returncode:
        python = ROOT / ".installer/flasher/bin/python"
        if not python.exists():
            run(sys.executable, "-m", "venv", python.parent.parent)
        run(python, "-m", "pip", "install", "esptool==5.4.0")
    port = confirm(board, python)
    # A concurrent rebuild cannot change the bytes after confirmation.
    with tempfile.TemporaryDirectory() as tmp:
        snapshot = Path(tmp) / image.name
        snapshot.write_bytes(data)
        run(python, "-m", "esptool", "--chip", "esp32s3", "--port", port,
            "write-flash", "0x0", snapshot)


def install(board, build_only):
    if board == STORE:
        print("Open the Tanmatsu launcher app store and install WadaMesh. "
              "For custom builds see TANMATSU_SIDELOAD.md. Never flash the launcher.")
        return
    python = platformio()
    pio = [python, "-m", "platformio"]
    if board in NATIVE:
        # pioarduino launches a second build with <core_dir>/penv/bin/pio.
        os.environ["PLATFORMIO_CORE_DIR"] = str(ROOT / ".installer/meshtastic")
        import meshtastic
        with meshtastic.locked():
            meshtastic.prepare()
            options = argparse.Namespace(pio_python=python, jobs=4, board=NATIVE[board])
            meshtastic.native_build(options)
            if not build_only:
                meshtastic.native_upload(options, confirm(board, python))
    else:
        # MeshCore uses the older Arduino 2.x platform. Keep its package
        # manager away from Meshtastic's hybrid Arduino/ESP-IDF toolchain.
        os.environ["PLATFORMIO_CORE_DIR"] = str(ROOT / ".installer/meshcore")
        install_meshcore(board, build_only, python, pio)


def install_meshcore(board, build_only, python, pio):
    if board in PIO:
        cmd = [*pio, "run", "-e", PIO[board]]
        run(*cmd)
        if not build_only:
            run(*cmd, "-t", "upload", "--upload-port", confirm(board, python))
    else:
        project, selectors = P4[board]
        env = os.environ.copy()
        for key in ("WADA_P4_LCD", "WADA_P4_LR2021", "WADA_P4_LEGACY_AT", "WADA_CP_REV",
                    "IDF_PATH", "IDF_TOOLS_PATH", "IDF_PYTHON_ENV_PATH"):
            env.pop(key, None)
        env.update({k: v for k, v in selectors.items() if v})
        env["WADA_INSTALLER"] = "1"
        if not (ROOT / "tanmatsu/esp-idf/export.sh").exists():
            run("make", "-C", "tanmatsu", "sdk", env=env)
        run(*pio, "pkg", "install", "-e", PIO["MeshCore / LilyGo T-Deck / Plus"])
        run("tanmatsu/fetch-deps.sh")
        run("tdisplay_p4/fetch-deps.sh")
        wrapper = project + "/build.sh"
        run(wrapper, "reconfigure", "build", env=env)
        if not build_only:
            run(wrapper, "-p", confirm(board, python), "flash", env=env)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--simulate", action="store_true", help="choose an offline UI simulator profile")
    mode.add_argument("--flash-built", action="store_true", help="use an exported native image without compiling")
    mode.add_argument("--build-only", action="store_true", help="skip USB discovery and upload")
    parser.add_argument("--list", action="store_true", help="show supported targets and exit")
    parser.add_argument("--meshtastic", choices=NATIVE.values(),
                        help="select a native Meshtastic board without the device menu")
    args = parser.parse_args()
    portable = (ROOT / "PREBUILT.txt").is_file()
    if portable:
        if args.build_only or args.simulate:
            parser.error("Building and simulation require the source checkout.")
        args.flash_built = True
    choices = BOARDS
    if args.flash_built:
        choices = [name for name, key in NATIVE.items()
                   if (ROOT / "out/meshtastic" / key / "build-info.json").is_file()]
        if not choices:
            raise SystemExit("No saved native images found. Build or extract an installer first.")
    if args.list:
        print(*choices, sep="\n")
        return
    if args.simulate:
        from sim_profiles import SIZES
        if args.meshtastic:
            key = args.meshtastic
        else:
            profiles = {f"{key}  {size}" + (" (layout only)" if key not in NATIVE.values() else ""): key
                        for key, size in SIZES.items()}
            key = profiles[menu(list(profiles), "Simulator number (Return cancels): ")]
        run(sys.executable, "scripts/meshtastic.py", "sim", "--board", key)
        return
    print("Check the PCB revision, display and radio before selecting.")
    if args.meshtastic:
        board = next(name for name, key in NATIVE.items() if key == args.meshtastic)
    else:
        board = menu(choices, "Device number (Return cancels): ")
    if board != STORE:
        if sys.version_info < (3, 10) or sys.platform not in ("darwin", "linux"):
            raise SystemExit("Use Python 3.10+ on macOS or Linux.")
        if args.flash_built:
            return flash_built(board)
        if board in NATIVE and not args.build_only and not args.meshtastic:
            folder = ROOT / "out/meshtastic" / NATIVE[board]
            if (folder / "build-info.json").is_file() and (folder / f"firmware-wadamesh-{NATIVE[board]}.factory.bin").is_file():
                saved = "Install saved image (may predate local changes)"
                choice = menu([saved, "Rebuild from source and install"], "Install choice (Return cancels): ")
                if choice == saved:
                    return flash_built(board)
        print(f"Building {board}. First use downloads tools and libraries "
              "(several GB for P4).", flush=True)
    install(board, args.build_only)


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        sys.exit("Cancelled.")
    except (OSError, subprocess.CalledProcessError, RuntimeError, ValueError) as error:
        sys.exit(f"Installation stopped: {error}")
