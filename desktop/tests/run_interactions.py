#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Drive LVGL through the desktop app, including restart with the same data."""
import os
from pathlib import Path
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor

SIM = Path(__file__).resolve().parents[1] / 'build/wadamesh-meshtastic-sim'


def run(folder, name, commands):
    folder.mkdir(exist_ok=True)
    script = folder / (name + '.wada')
    script.write_text('wait 3600\n' + commands.strip() + '\nquit\n')
    result = subprocess.run([SIM, '--size', '320x240', '--headless', '--script', script, '--shots', folder],
                            env=dict(os.environ, WADA_NET='0', WADA_DATA_DIR=str(folder / 'data')),
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=90, text=True)
    if result.returncode:
        raise RuntimeError(f'{name} failed\n{result.stdout}')
    print(f'{name} passed', flush=True)


def settings(folder):
    run(folder, 'edit', """
click-text "Settings"
wait 400
click-text "Profile"
wait 400
set-text "Short name (4 bytes)" " "
click-text "Apply names"
wait 350
expect-state "owner_writes" "0"
set-text "Long name (24 bytes)" "Test Radio"
set-text "Short name (4 bytes)" "TST"
click-text "Apply names"
wait 1400
expect-state "owner_writes" "1"
expect-text "Names confirmed by radio"
key esc
wait 600
click-text "LoRa"
wait 450
set-text "Hop limit" "9"
click-text "Apply LoRa settings"
wait 400
expect-state "lora_writes" "0"
choose "Region" "EU_868"
set-text "Hop limit" "5"
click-text "Apply LoRa settings"
wait 1400
expect-state "lora_writes" "1"
expect-text "LoRa settings confirmed by radio"
""")
    run(folder, 'restart', """
expect-state "owner.long_name" "Test Radio"
expect-state "owner.short_name" "TST"
expect-state "lora.region_name" "EU_868"
expect-state "lora.hop_limit" "5"
click-text "Settings"
wait 400
click-text "LoRa"
wait 400
expect-value "Region" "EU_868"
expect-value "Hop limit" "5"
key esc
wait 600
click-text "Profile"
wait 400
expect-value "Long name (24 bytes)" "Test Radio"
expect-value "Short name (4 bytes)" "TST"
scenario queue-reject-next
set-text "Long name (24 bytes)" "Rejected"
click-text "Apply names"
wait 1400
expect-state "rejections" "1"
expect-state "owner.long_name" "Test Radio"
expect-text "Names not confirmed. Reopen Profile to check."
""")


def channel(folder):
    run(folder, 'channel', """
click-text "Chats"
wait 500
tap 105 64
wait 700
type hello #mesh
key enter
wait 900
expect-state "last.text" "hello #mesh"
expect-state "last.text_to" "4294967295"
expect-state "last.text_channel" "0"
expect-state "relay_confirmations" "1"
expect-state "recipient_confirmations" "0"
expect-text "\uf00c Delivered to mesh"
expect-text "Simulation echo: received locally. No radio transmission."
""")


def secondary(folder):
    run(folder, 'secondary', """
click-text "Chats"
wait 500
tap 105 104
wait 700
scenario nak-no-channel-next
type secondary
key enter
wait 900
expect-state "last.text" "secondary"
expect-state "last.text_channel" "1"
expect-state "rejections" "1"
expect-state "relay_confirmations" "0"
expect-text "\uf00d Channel/key mismatch"
""")


def keyless(folder):
    run(folder, 'keyless', """
click-text "Nodes"
wait 500
tap 100 129
wait 500
expect-text "Sim Keyless"
expect-text "Node details"
expect-no-text "Message"
click-text "Node details"
wait 600
expect-no-text "Read remote LoRa settings"
expect-state "text_sends" "0"
""")


def direct(folder):
    run(folder, 'direct', """
click-text "Nodes"
wait 500
tap 100 68
wait 500
click-text "Message"
wait 900
scenario late-ack-next
type testDM
key enter
wait 800
expect-state "last.text" "testDM"
expect-state "last.text_to" "3546021890"
expect-state "relay_confirmations" "1"
expect-state "recipient_confirmations" "0"
expect-text "\uf00d Relayed, not confirmed by recipient"
scenario deliver-late-ack
wait 900
expect-state "recipient_confirmations" "1"
expect-text "\uf00c\uf00c Delivered to recipient"
expect-text "Simulation echo: received locally. No radio transmission."
""")


def hashtag(folder):
    run(folder, 'hashtag', """
click-text "Nodes"
wait 500
tap 100 68
wait 500
click-text "Message"
wait 900
type #LongFast
key enter
wait 900
expect-state "last.text_to" "3546021890"
tap 266 77
wait 800
type fromLink
key enter
wait 900
expect-state "last.text" "fromLink"
expect-state "last.text_to" "4294967295"
expect-state "last.text_channel" "0"
expect-state "channel_writes" "0"
""")


def typing(folder):
    run(folder, 'typing', """
click-text "Settings"
wait 400
click-text "Profile"
wait 400
tap 175 121
wait 350
type 42
wait 350
tap 145 227
wait 1400
expect-state "owner.long_name" "Desktop Sim42"
expect-text "Names confirmed by radio"
""")


def managed(folder):
    run(folder, 'managed', """
scenario managed
wait 500
click-text "Settings"
wait 400
click-text "Profile"
wait 400
expect-no-text "Apply names"
expect-state "managed" "true"
key esc
wait 600
click-text "LoRa"
wait 400
expect-no-text "Apply LoRa settings"
expect-state "admin_requests" "0"
""")


def admin(folder):
    run(folder, 'admin', """
click-text "Nodes"
wait 500
tap 100 68
wait 500
click-text "Node details"
wait 600
click-text "Read remote LoRa settings"
wait 900
expect-state "remote_reads" "1"
expect-text "Remote LoRa request failed: Not authorized"
scenario allow-remote-read
click-text "Read remote LoRa settings"
wait 900
expect-text "!d35c0002: US / LONG_FAST, hops 6"
expect-state "lora.hop_limit" "3"
expect-state "lora_writes" "0"
""")


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(max_workers=4) as pool:
        tests = (settings, channel, direct, admin, typing, managed, hashtag, secondary, keyless)
        results = [pool.submit(test, Path(tmp) / test.__name__) for test in tests]
        for result in results:
            result.result()
