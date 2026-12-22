# SPDX-License-Identifier: GPL-3.0-or-later
import argparse
import contextlib
import io
import hashlib
import json
import tempfile
from pathlib import Path
import re
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import install
import meshtastic


class InstallerTests(unittest.TestCase):
    def test_catalog(self):
        envs = set(re.findall(r'^\[env:([^]]+)\]', (ROOT / 'platformio.ini').read_text(), re.M))
        # The historical Pro alias silently chooses a revision.
        envs.remove('LilyGo_TDeck_Pro_companion_radio_touch')
        self.assertEqual(set(install.PIO.values()), envs)
        self.assertEqual(set(install.NATIVE.values()), set(meshtastic.TARGETS))
        self.assertEqual(len(install.P4), 11)
        self.assertEqual(len(install.BOARDS), len(set(install.BOARDS)))

    def test_native_catalog_matches_overlay(self):
        envs = set(re.findall(r'^\[env:([^]]+)\]', meshtastic.TARGET_CONFIG.read_text(), re.M))
        self.assertEqual(envs | {'t-deck-tft'}, set(meshtastic.TARGETS.values()))
        self.assertTrue(set(meshtastic.TARGETS) <= meshtastic.SIZES.keys())

    def test_simulator_menu_does_not_install_firmware(self):
        with patch.object(sys, 'argv', ['install.py', '--simulate']), \
                patch.object(install, 'menu', side_effect=lambda names, prompt: names[-1]), \
                patch.object(install, 'run') as run, patch.object(install, 'install') as install_board:
            install.main()
            run.assert_called_once_with(sys.executable, 'scripts/meshtastic.py', 'sim', '--board',
                                        list(meshtastic.SIZES)[-1])
            install_board.assert_not_called()

    def test_interactive_installer_can_skip_rebuild(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(install, 'ROOT', Path(tmp)), \
                patch.object(sys, 'argv', ['install.py']), patch('builtins.input', side_effect=['2', '1']), \
                patch.object(install, 'flash_built') as flash, patch.object(install, 'install') as build, \
                contextlib.redirect_stdout(io.StringIO()):
            folder = Path(tmp) / 'out/meshtastic/pager'
            folder.mkdir(parents=True)
            (folder / 'build-info.json').touch()
            (folder / 'firmware-wadamesh-pager.factory.bin').touch()
            install.main()
            flash.assert_called_once_with(list(install.NATIVE)[1])
            build.assert_not_called()

    def test_portable_menu_only_shows_included_images(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(install, 'ROOT', Path(tmp)), \
                patch.object(sys, 'argv', ['install.py']), patch('builtins.input', return_value='1'), \
                patch.object(install, 'flash_built') as flash, patch.object(install, 'install') as build, \
                contextlib.redirect_stdout(io.StringIO()):
            (Path(tmp) / 'PREBUILT.txt').touch()
            folder = Path(tmp) / 'out/meshtastic/m9'
            folder.mkdir(parents=True)
            (folder / 'build-info.json').touch()
            install.main()
            self.assertEqual(install.NATIVE[flash.call_args.args[0]], 'm9')
            build.assert_not_called()

    def test_native_board_ids(self):
        ui = (ROOT / 'src/ui-touch/UITask.cpp').read_text()
        for key in meshtastic.TARGETS.keys() - {'t-deck'}:
            self.assertIn(f'#define WADA_BOARD_ID "meshtastic-{key}"', ui)

    def test_layout_only_board_cannot_build(self):
        with patch.object(sys, 'argv', ['meshtastic.py', 'build', '--board', 'tanmatsu']), \
                patch.object(meshtastic, 'prepare') as prepare, contextlib.redirect_stderr(io.StringIO()), \
                self.assertRaises(SystemExit):
            meshtastic.main()
        prepare.assert_not_called()

    def test_build_only_never_requests_usb(self):
        with patch.dict(install.os.environ), patch.object(install, 'platformio', return_value='python'), \
                patch.object(install, 'confirm') as confirm, patch.object(install, 'run'), \
                patch.object(meshtastic, 'locked', contextlib.nullcontext), \
                patch.object(meshtastic, 'prepare'), patch.object(meshtastic, 'native_build') as build, \
                patch.object(meshtastic, 'native_upload') as upload:
            for board in install.BOARDS:
                install.install(board, True)
            self.assertEqual(build.call_count, len(install.NATIVE))
            confirm.assert_not_called()
            upload.assert_not_called()

    def test_factory_export_rejects_mismatched_and_ambiguous_images(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(meshtastic, 'ROOT', Path(tmp)):
            for filename in ('NOTICE', 'LICENSE'):
                (Path(tmp) / filename).write_text(filename)
            image = Path(tmp) / 'firmware-a.factory.bin'
            image.write_bytes(b'firmware')
            record = {'artifacts': {image.name: 'stale'}}
            with self.assertRaises(RuntimeError):
                meshtastic.export_factory('pager', Path(tmp), record)
            record['artifacts'][image.name] = hashlib.sha256(image.read_bytes()).hexdigest()
            meshtastic.export_factory('pager', Path(tmp), record)
            self.assertEqual((Path(tmp) / 'out/meshtastic/pager/firmware-wadamesh-pager.factory.bin').read_bytes(),
                             image.read_bytes())
            (Path(tmp) / 'firmware-b.factory.bin').touch()
            with self.assertRaises(RuntimeError):
                meshtastic.export_factory('pager', Path(tmp), record)

    def test_flash_built_checks_board_and_bytes_before_usb(self):
        board = next(name for name, key in install.NATIVE.items() if key == 'pager')
        with tempfile.TemporaryDirectory() as tmp, patch.object(install, 'ROOT', Path(tmp)), \
                patch.object(install, 'confirm', return_value='/dev/ttyUSB1') as confirm, \
                patch.object(install, 'run') as run:
            folder = Path(tmp) / 'out/meshtastic/pager'
            folder.mkdir(parents=True)
            data = (b'\xe9' + bytes(65535)) * 2
            image = folder / 'firmware-wadamesh-pager.factory.bin'
            image.write_bytes(data)
            record = dict(board='m9', factory_source='firmware-wada-pager-1.factory.bin',
                          artifacts={'firmware-wada-pager-1.factory.bin': hashlib.sha256(data).hexdigest(),
                                     'firmware-wada-pager-1.bin': hashlib.sha256(data[65536:]).hexdigest()})
            manifest = folder / 'build-info.json'
            manifest.write_text(json.dumps(record))
            with self.assertRaises(RuntimeError):
                install.flash_built(board)
            record['board'] = 'pager'
            manifest.write_text(json.dumps(record))
            image.write_bytes(data[:-1])
            with self.assertRaises(RuntimeError):
                install.flash_built(board)
            confirm.assert_not_called()
            run.assert_not_called()
            image.write_bytes(data)
            install.flash_built(board)
            confirm.assert_called_once()
            self.assertEqual(run.call_args.args[-5:-1], ('--port', '/dev/ttyUSB1', 'write-flash', '0x0'))

    def test_tanmatsu_never_flashes(self):
        with patch.object(install, 'run') as run, patch.object(install, 'platformio') as pio:
            install.install(install.STORE, False)
            run.assert_not_called()
            pio.assert_not_called()

    def test_p4_selection_overrides_shell(self):
        with patch.dict(install.os.environ, WADA_P4_LCD='1', WADA_P4_LR2021='1', WADA_CP_REV='1.0', WADA_P4_LEGACY_AT='1'):
            for board, (project, selectors) in install.P4.items():
                with self.subTest(board=board), patch.object(install, 'run') as run, \
                        patch.object(install, 'confirm', return_value='/dev/ttyUSB2'):
                    install.install_meshcore(board, False, 'python', ['pio'])
                    args, kwargs = run.call_args
                    self.assertEqual(args, (project + '/build.sh', '-p', '/dev/ttyUSB2', 'flash'))
                    flags = {k: v for k, v in kwargs['env'].items() if k in
                             ('WADA_P4_LCD', 'WADA_P4_LR2021', 'WADA_CP_REV', 'WADA_P4_LEGACY_AT')}
                    self.assertEqual(flags, {k: v for k, v in selectors.items() if v})

    def test_native_upload_binds_port_and_target(self):
        for board, env in meshtastic.TARGETS.items():
            options = argparse.Namespace(board=board, jobs=2, pio_python=None)
            with patch.object(meshtastic, 'pio_python', return_value=Path('python')), \
                    patch.object(meshtastic, 'run') as run:
                meshtastic.native_upload(options, '/dev/ttyACM1')
                self.assertEqual(run.call_args.kwargs['env']['PLATFORMIO_UPLOAD_PORT'], '/dev/ttyACM1')
                cmd = run.call_args.args[0]
                self.assertEqual(cmd[cmd.index('-e') + 1], env)
                self.assertEqual(cmd[-4:], ['-t', 'upload', '--upload-port', '/dev/ttyACM1'])

    def test_cancel_stops_upload(self):
        with patch.object(install, 'run') as run, \
                patch.object(install.subprocess, 'check_output', return_value='/dev/ttyACM0  USB\n'), \
                patch('builtins.input', side_effect=['1', 'no']), self.assertRaises(SystemExit):
            install.install_meshcore(next(iter(install.PIO)), False, 'python', ['pio'])
        self.assertEqual(run.call_count, 1)
        self.assertNotIn('upload', run.call_args.args)


if __name__ == '__main__':
    unittest.main()
