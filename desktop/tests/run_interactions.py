#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Drive LVGL through the desktop app, including restart with the same data."""
import os
from pathlib import Path
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor

SIM = Path(__file__).resolve().parents[1] / 'build/wadamesh-meshtastic-sim'


def run(folder, name, commands, **environment):
    folder.mkdir(exist_ok=True)
    script = folder / (name + '.wada')
    script.write_text('wait 3600\n' + commands.strip() + '\nquit\n')
    result = subprocess.run([SIM, '--size', '320x240', '--headless', '--script', script, '--shots', folder],
                            env=dict(os.environ, WADA_NET='0', WADA_DATA_DIR=str(folder / 'data'), **environment),
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=90, text=True)
    if result.returncode:
        raise RuntimeError(f'{name} failed\n{result.stdout}')
    print(f'{name} passed', flush=True)


def first_boot(folder):
    run(folder, 'first-boot', """
expect-text "MESHTASTIC LORA"
choose "Region" "US"
click-text "Apply LoRa settings"
wait 1400
expect-state "lora.region_name" "US"
expect-text "LoRa settings confirmed by radio"
""", WADA_SIM_UNSET_REGION='1')


def delayed_settings(folder):
    run(folder, 'delayed-settings', """
scenario slow-reboot
wait 400
click-text "Settings"
wait 400
click-text "Profile"
wait 400
expect-text "Waiting for radio settings"
scenario resume-sync
wait 500
set-text "Long name (24 bytes)" "After sync"
scenario reject-local-write
click-text "Apply names"
wait 750
expect-state "owner_writes" "0"
expect-text "Names rejected: Not authorized"
click-text "Apply names"
wait 1400
expect-state "owner.long_name" "After sync"
expect-text "Names confirmed by radio"
key esc
wait 600
scenario slow-reboot
wait 400
click-text "LoRa"
wait 450
expect-text "Waiting for radio settings"
scenario resume-sync
wait 500
set-text "Hop limit" "5"
scenario reject-local-write
click-text "Apply LoRa settings"
wait 750
expect-state "lora_writes" "0"
expect-text "LoRa rejected: Not authorized"
click-text "Apply LoRa settings"
wait 1400
expect-state "lora.hop_limit" "5"
expect-text "LoRa settings confirmed by radio"
""")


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
expect-text "Names rejected: Radio queue rejected the request"
scenario ack-only-local-admin
click-text "Apply names"
wait 1400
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


def remote_edit(folder, title, edits, checks, scenario='allow-remote-edit', before_save='', slot=None):
    select = '' if slot is None else f'choose "Remote channel slot" "{slot}"'
    run(folder, folder.name, f"""
scenario {scenario}
click-text "Nodes"
wait 500
tap 100 68
wait 500
click-text "Node details"
wait 600
{select}
click-text "Edit remote {title}"
wait 900
{edits}
{before_save}
click-text "Apply remote changes"
wait 500
expect-state "remote_writes" "0"
click-text "Update node"
wait 1200
{checks}
expect-state "owner.long_name" "Desktop Sim"
expect-state "lora.hop_limit" "3"
expect-state "owner_writes" "0"
expect-state "lora_writes" "0"
""")


def remote_channel(folder):
    remote_edit(folder, 'channel', """
expect-value "Remote channel name" "Sim private"
expect-value "Replacement channel key" ""
set-text "Remote channel name" "Hill"
set-text "Remote position precision" "12"
toggle "Remote mute" "on"
""", """
expect-text "!d35c0002: Remote settings confirmed"
expect-state "remote.channels.1.name" "Hill"
expect-state "remote.channels.1.key_length" "32"
expect-state "remote.channels.1.precision" "12"
expect-state "remote.channels.1.muted" "true"
expect-state "channel_writes" "0"
""", slot=1)


def remote_new_channel(folder):
    remote_edit(folder, 'channel', """
toggle "Secondary enabled" "on"
set-text "Remote channel name" "Crew"
set-text "Replacement channel key" "1234567890abcdef1234567890abcdef"
""", """
expect-text "!d35c0002: Remote settings confirmed"
expect-state "remote.channels.7.name" "Crew"
expect-state "remote.channels.7.role" "2"
expect-state "remote.channels.7.key_length" "16"
expect-state "channel_writes" "0"
""", slot=7)


def remote_keys(folder):
    remote_edit(folder, 'admin keys', f"""
expect-value "Admin public key 1" "{'10' * 32}"
set-text "Admin public key 3" "{'34' * 32}"
""", """
expect-text "!d35c0002: Remote settings confirmed"
expect-state "remote.admin_count" "3"
expect-state "security_writes" "0"
""")


def remote_revoke(folder):
    remote_edit(folder, 'admin keys', 'set-text "Admin public key 2" ""', """
expect-text "!d35c0002: Remote settings confirmed"
expect-state "remote.admin_count" "1"
""")


def remote_lockout(folder):
    remote_edit(folder, 'admin keys', 'set-text "Admin public key 1" ""', """
expect-text "Use distinct 32-byte public keys and keep your own key"
expect-state "remote.admin_count" "2"
expect-state "remote_writes" "0"
""")


def remote_invalid_key(folder):
    remote_edit(folder, 'channel', 'set-text "Replacement channel key" "1234"', """
expect-text "Enter a 16 or 32 byte key in hex or Base64"
expect-state "remote.channels.0.key_length" "1"
expect-state "remote_writes" "0"
""", slot=0)


def remote_duplicate_admin(folder):
    remote_edit(folder, 'admin keys', f'set-text "Admin public key 2" "{ "10" * 32 }"', """
expect-text "Use distinct 32-byte public keys and keep your own key"
expect-state "remote.admin_count" "2"
expect-state "remote_writes" "0"
""")


def remote_key_mismatch(folder):
    remote_edit(folder, 'admin keys', 'set-text "Admin public key 2" ""', """
expect-text "!d35c0002: Remote values differ. Read again."
expect-state "remote.admin_count" "2"
expect-state "remote_writes" "0"
""", before_save='scenario ignore-remote-write')


def remote_names(folder):
    remote_edit(folder, 'names', """
expect-value "Remote long name (24 bytes)" "Sim Alice"
set-text "Remote long name (24 bytes)" "Hill Radio"
set-text "Remote short name (4 bytes)" "HILL"
""", """
expect-text "!d35c0002: Remote settings confirmed"
expect-state "remote_reads" "2"
expect-state "remote_writes" "1"
expect-state "remote.long_name" "Hill Radio"
expect-state "remote.short_name" "HILL"
""")


def remote_lora(folder):
    remote_edit(folder, 'LoRa', """
expect-value "Remote hop limit" "6"
set-text "Remote hop limit" "4"
set-text "Remote TX power (dBm)" "12"
set-text "Remote frequency slot" "2"
choose "Remote region" "EU_868"
choose "Remote preset" "Medium Fast"
""", """
expect-text "!d35c0002: Remote settings confirmed"
expect-state "remote_reads" "2"
expect-state "remote_writes" "1"
expect-state "remote.hop_limit" "4"
expect-state "remote.tx_power" "12"
expect-state "remote.slot" "2"
expect-state "remote.region" "EU_868"
expect-state "remote.preset" "MEDIUM_FAST"
""")


def remote_denied(folder):
    remote_edit(folder, 'LoRa', 'set-text "Remote hop limit" "1"', """
expect-text "!d35c0002: Not authorized"
expect-state "remote.hop_limit" "6"
expect-state "remote_writes" "0"
""", scenario='allow-remote-read')


def remote_unapplied(folder):
    remote_edit(folder, 'LoRa', 'set-text "Remote hop limit" "1"', """
expect-text "!d35c0002: Remote values differ. Read again."
expect-state "remote.hop_limit" "6"
expect-state "remote_reads" "2"
expect-state "remote_writes" "0"
""", before_save='scenario ignore-remote-write')


def remote_expired(folder):
    remote_edit(folder, 'names', 'set-text "Remote long name (24 bytes)" "Expired"', """
expect-text "!d35c0002: Admin session expired"
expect-state "remote.long_name" "Sim Alice"
expect-state "remote_writes" "0"
""", before_save='scenario expire-remote-edit')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(max_workers=4) as pool:
        tests = (first_boot, delayed_settings, settings, channel, direct, admin, typing, managed, hashtag, secondary, keyless,
                 remote_names, remote_lora, remote_denied, remote_expired, remote_unapplied,
                 remote_channel, remote_new_channel, remote_keys, remote_revoke, remote_lockout,
                 remote_invalid_key, remote_duplicate_admin, remote_key_mismatch)
        results = [pool.submit(test, Path(tmp) / test.__name__) for test in tests]
        for result in results:
            result.result()
