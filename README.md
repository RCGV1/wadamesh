<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/wadamesh-readme-dark.svg">
    <img alt="WADAMESH" src="assets/wadamesh-readme-light.svg" width="440">
  </picture>
</p>

<p align="center"><b>A real touchscreen UI for your mesh radio.</b> &middot; open source &middot; GPL-3.0</p>

WADAMESH brings the same LVGL interface to MeshCore and native
[Meshtastic](https://github.com/meshtastic/firmware) radios. Choose the network
first. A MeshCore image cannot join a Meshtastic mesh.

## Install over USB

**[Open the WadaMesh web installer](https://rcgv1.github.io/wadamesh/)** in
desktop Chrome or Edge. No local compiler, Python or terminal is required.
Close serial monitors, use a USB data cable and check your board revision,
display and radio module. The illustrations are for orientation only.

1. Choose **Meshtastic** for the six experimental targets below, or **MeshCore**
   for upstream stable (beta_112) or beta (beta_113) firmware. These networks
   are incompatible. Select the exact card, then **Connect via USB**.
2. The installer checks the ESP chip and flash capacity. Boards with the same
   chip can have different wiring. Only continue if the model and revision match.
3. Choose **Save full backup** before writing. The raw flash file can contain
   private keys, settings and messages. Keep it private. It stays on your
   computer and requires an external flash tool for restoration.
4. Select a mode and confirm the board and data-loss warning. Keep the cable
   connected until verification finishes. Set the correct radio region.

| Mode | When to use it |
|---|---|
| Update app only | Same board and firmware family on a compatible S3 layout. The installer checks the partition table and factory boot slot, then writes the app only. |
| Factory image | Reinstall the bootloader, partition table and firmware. This also overwrites NVS and may reset your identity and settings. |
| Clean install | Switch networks or incompatible layouts. Erases the whole flash, including local messages. |

The browser offers 28 MeshCore variants on the beta channel, including Attaky
v1.9, T-Watch S3 and the legacy ESP-AT T-Display P4 variants. On P4, match
the existing C6 firmware. The installer does not convert the C6. Use the
[Tanmatsu launcher](TANMATSU_SIDELOAD.md) or [Cardputer Zero Linux package](https://github.com/ALLFATHER-BV/wadamesh/blob/main/CARDPUTER_ZERO.md)
for those platforms. **Preview screens** opens a tour of recorded screens. You cannot edit
settings there. The [desktop simulator](#run-the-offline-simulator) runs the UI code.

### Downloadable installer

**Have `WadaMesh-Meshtastic.zip`?** Extract the whole folder. On macOS open
`install.command`. On Linux run `bash install.command`. The bundled installer
shows only saved Meshtastic images. You need Python 3.10+ with venv, pip and
internet on first use for esptool. Read the [device limits](#native-meshtastic-support)
and back up your radio first. Select the board and port, then type `FLASH`.

### Install from source

On macOS or Linux, install Git and Python 3.10+ with venv and pip. Use a USB
data cable and close any serial monitor. Back up the radio before switching
firmware. The two systems use different flash layouts and you can lose settings,
identity and message history.

```sh
git clone --branch meshtastic https://github.com/RCGV1/wadamesh.git
cd wadamesh
python3 scripts/install.py
```

**Already have a factory image and build record?** Use the
[saved-image shortcut](#install-a-previously-built-image) to skip the firmware
toolchain. For a local Pager build, run `./install.command --meshtastic pager --flash-built`.

On macOS you can also double-click `install.command` in the checkout. It finds a
compatible Python or runs Python 3.12 with uv if available. If the selected
native board already has an exported image, the menu offers to install it
or rebuild from source.

1. Choose **Meshtastic** or **MeshCore** and the exact board in the numbered
   list. Check the PCB revision, display and radio module. USB identifies a
   serial adapter and cannot reliably identify those parts.
2. The installer creates a local Python environment, downloads PlatformIO and
   builds from this checkout. Allow 15–30 minutes for a first native build.
   Multiple board builds used about 12 GB of local tools and caches on macOS.
   MeshCore P4 targets also require Make, the ESP-IDF host prerequisites
   and several GB for the SDK.
3. Pick the USB port after the build. Check the summary and type `FLASH`.
   Press Return to cancel. If no port appears, check the cable and put the
   device into its USB bootloader mode before retrying.

Use `python3 scripts/install.py --list` to see the choices or
`python3 scripts/install.py --build-only` to build without opening a port.
**Tanmatsu** uses the app store in its launcher. Never flash standalone firmware
over the launcher. See the [AppFS guide](TANMATSU_SIDELOAD.md).

## Native Meshtastic support

| Device | Build selector | Current scope |
|---|---|---|
| LilyGo T-Deck / Plus | `t-deck` | Shared display, keyboard and radio. Plus is unverified, GPS defaults to absent |
| LilyGo T-LoRa Pager | `pager` | Experimental. 480×222 ST7796, TCA8418 keyboard and wheel. The native radio variant probes the radio module. |
| Elecrow ThinkNode M9 | `m9` | Development. ST7789 and keyboard controllers at 0x6c or 0x6d |
| Heltec V4 + TFT | `heltec-v4` | Development. ST7789 and CHSC6x on dedicated touch I²C |
| Heltec V4-R8 + Expansion Kit V2 | `heltec-r8` | Development. Different display pins and touch on shared I²C |
| RAK WisMesh Tap V2 | `rak-tap-v2` | Development. 16 MB RAK3312 only, ST7789 and FT5x06 touch |

The five new ports have no offline map tile storage in this layout.
The new ports need physical testing. Verify boot, display orientation, input,
power management, storage and radio operation before relying on a device.
Pager motion sensing, audio, charge controls and SD profile migration are outside this port.
The T-Deck Pro and Max, Wio Tracker L2,
Attaky, SenseCAP, CrowPanel, T-Display P4 and Tanmatsu have no dedicated native
WadaMesh target yet. Use the [MeshCore matrix](DEVICES.md) for their existing
install options. The upstream web flasher distributes MeshCore builds.

### Check a Meshtastic installation

If you see **Waiting for radio settings** after startup, leave the page open.
It loads automatically when the radio finishes syncing. After Apply, wait for
confirmation from the radio. A rejection leaves your draft available to edit.

* In **Settings → Profile**, enter both names and tap **Apply names**. The
  limits are 24 UTF-8 bytes for the long name and 4 for the short name.
* In **Settings → LoRa**, select your region and a compatible preset, then
  choose **Apply LoRa settings**. Wait for the radio readback. If the values
  differ, reopen the page to see what the radio accepted. Check again after a
  restart to verify storage. Managed nodes restrict local changes.
* In **Chats**, open a channel to broadcast. **Delivered to mesh** indicates a
  relay heard the message. For a DM, choose **Nodes → contact → Message**.
  **Delivered to recipient** requires a recipient acknowledgment. A hashtag
  such as `#LongFast` opens a matching configured channel when the name is
  unique. It never creates a channel or changes a key.

### Remote administration

The peer must already authorize your radio’s public key as a Meshtastic
administrator. Exchange node info first and check the peer identity. Editing
requires a known peer key and an unmanaged local radio with PKI enabled.

1. Open **Nodes → contact → Node details**. **Read remote LoRa settings**
   shows the current region, preset and hop limit without making changes.
2. Choose **Edit remote names** for long and short names or **Edit remote LoRa**
   for hop limit, TX power, region, frequency slot and modem preset. The form
   loads the peer’s current values. Custom modem parameters are preserved.
3. Select **Apply remote changes**, check the node ID, then **Update node**.
   The app requests the values again before showing **Remote settings confirmed**.
   If an edit expires, reopen the editor to read fresh settings.

**Changing a region, preset or slot can disconnect the peer.** A reboot or
lost connection can also prevent verification. Check the peer’s settings
before retrying an unconfirmed change.

#### Remote channels

In **Node details**, select **Remote channel slot** (0–7), then **Edit remote
channel**. You can rename a channel, enable or disable a secondary, change
position precision (0–32), mute it or set MQTT uplink and downlink. The
primary channel keeps its role. The peer may limit position precision on
public channels.

Leave **Replacement channel key** blank to keep the existing key. The editor
does not display that key. To replace it, enter a 16- or 32-byte key in hex
or padded Base64. An empty secondary slot inherits the primary key if enabled
without a key. Confirm the slot and node ID before applying.

#### Remote admin public keys

Choose **Edit remote admin keys** in **Node details**. Each of the three
slots accepts a 32-byte **public** key in hex or padded Base64. Verify the
key with its owner before granting access. Clear a field to revoke that
administrator or replace the value to change it. The editor rejects duplicate
keys and requires your current public key to remain in the list. It leaves
the peer’s identity keypair and other security settings intact.

Select **Apply remote changes → Update node**. The peer may restart. If
confirmation is missing, wait for it to reconnect and reopen the editor
to check the list before making another change.

### Build without installing

```sh
python3 scripts/install.py --meshtastic pager --build-only
```

Replace `pager` with any selector above. Omit `--build-only` to choose a USB port.
For an existing PlatformIO Core 6.2+ setup, the lower-level command is
`python3 scripts/meshtastic.py build --board pager --pio-python /path/to/python`.
The wrapper prepares the [locked firmware](meshtastic/lock.json) in a detached
worktree. It links the shared UI, native adapter and [additional board
environments](meshtastic/targets.ini) into that worktree. Find the factory image and its build record under
`out/meshtastic/<selector>/`. Use the guided installer if your global PlatformIO
installation is older than 6.2. The hybrid build can invoke that copy even
when you specify a different Python.

### Install a previously built image

For example, after building the Pager once, plug it in and run
`./install.command --meshtastic pager --flash-built`. This skips compilation,
checks the local image against the board and SHA-256 in its build record,
then asks for the USB port and `FLASH`. It uses the saved build even if you have
changed the source since then. Only use files from a trusted source. A checksum
can catch a mix-up or damaged download and does not establish who made the image.

After building all six native targets, `python3 scripts/package_installer.py`
checks every image and creates `out/WadaMesh-Meshtastic.zip` for local use.

### Build downloads on GitHub

Open **Actions → Build WadaMesh for Meshtastic
→ Run workflow**. Each successful firmware job provides a board-specific
factory image and build record. Extract the archive directly into
`out/meshtastic/<selector>/` for `--flash-built`. Pushes to the Meshtastic branch also build and test the browser installer.
See the [installer build guide](installer/README.md).
It does not publish a release or change the upstream flasher.

### Run the offline simulator

| T-LoRa Pager · LoRa settings | ThinkNode M9 · Contacts |
|---|---|
| ![Pager simulator with Region focused](assets/meshtastic-pager-lora.png) | ![M9 simulator showing local fixture contacts](assets/meshtastic-m9-contacts.png) |

Install Clang, CMake 3.20+ and SDL2. The simulator fetches its build dependencies
on first use. No USB device or firmware build is required. Run
`./install.command --simulate` to pick from the 18 profiles, or use a direct
command below.

```sh
python3 scripts/meshtastic.py sim-test --board pager
python3 scripts/meshtastic.py sim --board pager
```

Press **S** for Settings, **Down** twice to turn the wheel, then **Right** to
click it and open LoRa. **Left** or **Esc** holds the wheel for Back.
The Pager test checks this route, the four-node fixture and the 480×222 canvas.

```sh
python3 scripts/meshtastic.py sim-test --board m9
python3 scripts/meshtastic.py sim-test
desktop/build/wadamesh-meshtastic-sim
# After closing the simulator, exercise all eight other viewport sizes
python3 desktop/tests/run_layouts.py
```

Launch `python3 scripts/meshtastic.py sim --board m9` for the M9. Use **F1** for
Message, **F2** for Home, **F3** for Map, **F4** for Control Center and **Esc**
for Back. **F5–F9** send Mentions, Advert, Triangle, held OK and held Advert/GPS. The test presses Message twice to reach Contacts, then returns Home.
The default simulator tests the T-Deck. The layout suite checks the settings
flow at the logical display sizes used by the wider device list. It does not
emulate each board’s peripherals. The local radio fixture exercises the shared
UI and native adapter without real RF, routing or cryptography.

For a specific screen layout run `python3 scripts/meshtastic.py sim --board crowpanel-101`.
Each profile keeps separate local data. The simulator remembers names and LoRa
settings under `.meshtastic/sim-data/<board>/`. The default `sim-test` drives
the UI through edits, a restart, rejected changes, channel messages, DMs,
delayed acknowledgments and simulated remote admin permission checks.
For scripted tests, `scenario allow-remote-edit` enables writes to Sim Alice
only in the offline fixture. The native selectors above work here too.
Additional layout names are `t-deck-plus`, `t-deck-pro`, `t-deck-max`,
`wio-l2`, `attaky`, `crowpanel-35`, `crowpanel-50`, `crowpanel-101`, `sensecap`,
`tanmatsu`, `tdisplay-amoled` and `tdisplay-lcd`. A layout alone cannot be flashed.

## MeshCore builds

The original PlatformIO entrypoints remain available, including:

```sh
pio run -e LilyGo_TDeck_companion_radio_touch
pio run -e heltec_v4_tft_companion_radio_usb_tcp_touch
```

## MeshCore boards

See **[DEVICES.md](DEVICES.md)** for the full support matrix, install paths and
per-board status.

- LilyGo T-Deck / T-Deck Plus: env `LilyGo_TDeck_companion_radio_touch` (stable)
- Heltec V4 + TFT + CHSC6x touch: env `heltec_v4_tft_companion_radio_usb_tcp_touch` (stable)
- Tanmatsu (ESP32-P4): built from `tanmatsu/` (ESP-IDF), ships via the Tanmatsu app store; [sideload guide](TANMATSU_SIDELOAD.md) for running your own build
- Elecrow ThinkNode M9: env `ThinkNode_M9_companion_radio_touch` (beta); [keyboard & d-pad guide](THINKNODE_M9_SHORTCUTS.md)
- RAK WisMesh Tap V2 (RAK3312): env `rak_tap_v2_companion_radio_touch` (beta)
- LilyGo T-Lora Pager: envs `tlora_pager_lr1121_companion_radio_touch` / `tlora_pager_sx1262_companion_radio_touch` (beta); [keyboard shortcuts](TLORA_PAGER_SHORTCUTS.md)
- Heltec V4-R8 + Expansion Kit V2: env `heltec_v4_r8_tft_companion_radio_usb_tcp_touch` (beta)
- LilyGo T-Display P4: built from `tdisplay_p4/` (ESP-IDF); AMOLED + SX1262 by default, with `WADA_P4_LCD=1` for TFT-LCD and `WADA_P4_LR2021=1` for LR2021 (beta)
- Seeed SenseCAP Indicator D1L: env `sensecap_indicator_companion_radio_touch` (experimental, community port, PR #682)
- Elecrow CrowPanel Advanced 10.1 (ESP32-P4): built from `crowpanel_p4_101/` (ESP-IDF), one image per board revision with `WADA_CP_REV=1.0|1.1|1.2` (experimental, not yet tested on hardware; requires an SX1262 in the wireless slot)
- Attaky Mesh Series: env `attaky_mesh_series_companion_radio_touch` (beta)
- Elecrow CrowPanel Advance 3.5: env `crowpanel_35_companion_radio_touch` (beta, hardware validation pending; requires an SX1262 in the expansion slot)
- Elecrow CrowPanel Advance 5.0: env `crowpanel_50_companion_radio_touch` (beta, V1.1+; requires an SX1262 in the wireless slot and the DIP switch set to it)

## Architecture

For MeshCore, this repo holds the **app**: the `companion_radio` glue, the `ui-touch`
LVGL UI, each board's glue/variants, and `platformio.ini`. The **MeshCore
core is not vendored here**: it's pulled as a library via `lib_deps` from the
[`ALLFATHER-BV/meshcomod`](https://github.com/ALLFATHER-BV/meshcomod) monorepo
(the same repo as the non-touch firmware), pinned by a lean source-only `core-*`
git tag. The touch-app files this repo owns (TouchPrefsStore, WifiRuntimeStore,
the transports, …) are dropped from the lib via `-DMC_VENDORED_TOUCH_APP` so they
aren't compiled twice. These dependencies and PlatformIO environments remain the MeshCore build path.

Lua apps use the on-device SDK described in [LUA_APPS.md](LUA_APPS.md). For
WAV/MP3 playback, including a ready-to-sideload transport test app and exact SD
and internal-storage paths, see [AUDIO_PLAYBACK_TESTING.md](AUDIO_PLAYBACK_TESTING.md).
MeshCore region discovery, known-region management, and per-channel flood scopes
are described in [REGIONS.md](REGIONS.md). Meshtastic uses its native LoRa region,
channel configuration and hop limits instead.

## Offline map tiles

Builds with a microSD card expose a **Transfer** app for authenticated browser
uploads over the local Wi-Fi network. WadaMesh accepts unpacked 256x256 PNG XYZ
tiles in a `z/x/y.png` directory tree.

PNG raster tiles can also be packed as PMTiles v3 archives and copied to the
SD card as `maps/<name>/<name>.pmtiles`; the archive basename must match its
directory, e.g. `maps/osm/osm.pmtiles` or `maps/osm-light/osm-light.pmtiles`.
Enable **Tiles from SD card**, then pick the archive under **Map options → Map
file**; the choice is remembered across restarts. Without a saved choice the
`osm` archive is used if present, otherwise the first one found. Archives are
read-only; tiles missing from the selected archive still load from the
`maps/osm/z/x/y.png` or `/tiles/z/x/y.jpg` layouts and the normal Wi-Fi tile
fallback, and **Folder tiles only** turns archives off. JPEG and vector
PMTiles archives are not supported.

Picking an archive moves the zoom into its range if it is outside. With
**Tiles from SD card** on, **Map options → Zoom: map levels only** limits the
zoom slider and +/- buttons to the levels the map actually holds: the selected
archive's zoom range, or with **Folder tiles only** every `z` folder of the
`maps/osm/z/x/y` and `tiles/z/x/y` trees.

To create a compatible pack with [QGIS](https://qgis.org/):

1. Add a map source whose licence and service terms explicitly permit offline
  or bulk use. A self-hosted source is also suitable. Do **not** bulk-download
  from `tile.openstreetmap.org`: the official
  [OSM tile policy](https://operations.osmfoundation.org/policies/tiles/)
  prohibits offline downloads from that community service.
2. Frame only the area needed in the QGIS map canvas. Tile counts quadruple at
  every added zoom level, so a small region and a practical range such as
  zoom 8 through 16 are preferable to exporting an entire country at zoom 19.
3. Open **Processing Toolbox → Raster tools → Generate XYZ tiles (Directory)**.
4. Use the map-canvas extent, choose minimum and maximum zooms within 3–19,
  select **PNG**, set tile width and height to **256**, leave **Use inverted
  tile Y axis (TMS conventions)** disabled, and select an output directory.
5. Confirm the output contains paths such as `12/2048/1362.png`. If obtaining
  an existing pack instead, extract it first and confirm it has the same XYZ
  directory layout and that its provider permits offline use and redistribution.

To upload the pack:

1. Connect the device and the browser to the same Wi-Fi network.
2. Open **Transfer** from the device's app drawer, visit the displayed URL, and
  enter the six-digit session code.
3. Choose **Offline OSM map (/tiles)**, select the generated output folder, and
  start the upload. The browser ignores unrelated files and uploads valid tiles
  sequentially while preserving their coordinates.
4. Existing tiles are skipped by default, allowing an interrupted upload to be
  resumed. Enable **Replace existing map tiles** when intentionally refreshing
  a pack.
5. Close Transfer after completion. In **Map options**, disable **Topographic
  map** and enable **Tiles from SD card**. Disable Wi-Fi to verify that the
  uploaded area renders offline.

Individual PNG tiles must be no larger than 256 KB. Keep the map provider's
required attribution and licence information with any pack you distribute.

## Build

[PlatformIO](https://platformio.org/) pulls the core fork and all libraries
automatically:

```bash
pio run -e heltec_v4_tft_companion_radio_usb_tcp_touch   # Heltec V4 TFT
pio run -e LilyGo_TDeck_companion_radio_touch            # LilyGo T-Deck
pio run -e crowpanel_35_companion_radio_touch             # CrowPanel Advance 3.5
pio run -e crowpanel_50_companion_radio_touch             # CrowPanel Advance 5.0
# or just `pio run` to build the configured default environments
```

Flash with the NVS-preserving 4-component chain (bootloader / partitions /
boot_app0 / firmware at `0x0 / 0x8000 / 0xe000 / 0x10000`) so saved Wi-Fi
credentials survive, not a merged image, which 0xFF-pads and wipes NVS.

## Contributing

Contributions are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md). One topic per
PR; inbound contributions are accepted under the project's GPL-3.0 license.

## License

**GPL-3.0-or-later**: see [LICENSE](LICENSE). wadamesh is copyleft: anyone who
distributes a build or a fork must also make their source available under the GPL.
This keeps the UI open and concentrates community effort instead of fragmenting it
into closed forks.

wadamesh incorporates and depends on
[MeshCore](https://github.com/meshcore-dev/MeshCore) (MIT, © Scott Powell /
rippleradios.com) and other third-party components; see [NOTICE](NOTICE) for the
full list and their licenses. MeshCore-derived files keep their MIT notices; the
combined work is distributed under the GPL (MIT is GPL-compatible). The MeshCore
fork that wadamesh builds against stays **MIT** on purpose, so its Wi-Fi/BLE hooks
remain upstreamable to MeshCore.
