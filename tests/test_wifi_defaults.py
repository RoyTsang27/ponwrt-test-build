"""Check the batch emitted by wifi config before netifd starts."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'package/network/config/wifi-scripts/files/lib/wifi/mac80211.uc'


class WifiDefaults(unittest.TestCase):
    def test_device_is_disabled_before_commit(self):
        template = SCRIPT.read_text()
        self.assertIn("set ${s}.disabled='1'", template)
        self.assertNotIn(".disabled='0'", template)
        self.assertLess(template.index('if (radio_exists('), template.index('set ${s}=wifi-device'))
        self.assertLess(template.index("set ${s}.disabled='1'"), template.index('commit wireless'))

    @unittest.skipUnless(shutil.which('ucode'), 'requires the ucode interpreter')
    def test_first_boot_and_redetection(self):
        # Exercise the installed generator with simulated UCI, sysfs and board data.
        with tempfile.TemporaryDirectory() as tmp:
            lib = Path(tmp)
            (lib / 'wifi').mkdir()
            (lib / 'wifi/utils.uc').write_text('export function board_wlan() { return global.board; }')
            (lib / 'fs.uc').write_text('export function readfile(path) { return "02:00:00:00:00:01"; }')
            (lib / 'uci.uc').write_text('export function cursor() { return { get_all: () => global.saved }; }')

            def detect(board, saved):
                return subprocess.check_output([
                    'ucode', '-L', str(lib / '*.uc'), '-D', json.dumps(dict(board=board, saved=saved)),
                    str(SCRIPT),
                ], text=True)

            bands = {name: {'he': True, 'max_width': 80} for name in ('2G', '5G', '6G')}
            radios = [{'index': i, 'bands': {name: band}}
                      for i, (name, band) in enumerate(bands.items())]
            board = {'phy0': {'path': 'pci/wifi', 'info': {'bands': bands, 'radios': radios}},
                     'defaults': {'country': 'US', 'ssids': {'all': {'ssid': 'Example'}}}}
            batch = detect(board, {})
            self.assertEqual(batch.count('commit wireless'), 1)
            saved = {}
            for i in range(3):
                self.assertIn(f"set wireless.radio{i}.disabled='1'", batch)
                self.assertIn(f"set wireless.default_radio{i}.ssid='Example'", batch)
                saved[f'radio{i}'] = {'.type': 'wifi-device', 'path': 'pci/wifi',
                                      'radio': str(i), 'disabled': '0'}
            self.assertEqual(detect(board, saved), '')
            self.assertEqual(detect({}, {}), '')

            # A radio loaded later must stay off without changing the existing radios.
            board['phy1'] = {'path': 'pci/second', 'info': {'bands': {'2G': bands['2G']}}}
            late = detect(board, saved)
            self.assertEqual(late.count('=wifi-device'), 1)
            self.assertIn("set wireless.radio3.disabled='1'", late)
            self.assertNotIn('wireless.radio0.', late)

            # An administrator may have renamed a device but kept its interface.
            standalone = detect({'phy1': board['phy1']}, {'default_radio0': {'.type': 'wifi-iface'}})
            self.assertNotIn('wireless.default_radio0', standalone)
            self.assertIn("set wireless.radio1.disabled='1'", standalone)
            self.assertIn("set wireless.default_radio1.encryption='none'", standalone)
