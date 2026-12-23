import importlib.util
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('pon_profiles', ROOT / 'scripts/check-pon-profiles.py')
profiles = importlib.util.module_from_spec(spec)
spec.loader.exec_module(profiles)


class PonProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.boards = profiles.profiles()

    def test_inherited_defaults_match_all_board_device_trees(self):
        self.assertEqual(self.boards['nokia_xg-040g-mf-ubi'][1], 'kmod-airoha-en7572')
        self.assertEqual(self.boards['nokia_xg-040g-md-tcboot'][1], 'kmod-airoha-en7572')
        self.assertEqual(self.boards['fiberhome_hg5585f-cu-usb-sfp'][1], 'kmod-airoha-paged-bosa')
        self.assertIsNone(self.boards['nokia_valyrian'][1])

    def test_missing_inherited_frontend_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            image = root / 'target/linux/airoha/image'
            image.mkdir(parents=True)
            (image.parent / 'dts').symlink_to(ROOT / 'target/linux/airoha/dts', target_is_directory=True)
            for soc in ('an7581', 'an7583'):
                source = (ROOT / 'target/linux/airoha/image' / (soc + '.mk')).read_text()
                (image / (soc + '.mk')).write_text(source.replace('kmod-airoha-en7572', ''))
            with self.assertRaisesRegex(ValueError, 'DEVICE_PACKAGES is missing kmod-airoha-en7572'):
                profiles.profiles(root)

    def test_fiberhome_fit_must_expand_after_dts(self):
        with tempfile.TemporaryDirectory() as directory:
            image = Path(directory) / 'target/linux/airoha/image'
            image.mkdir(parents=True)
            tree = ROOT / 'target/linux/airoha'
            (image.parent / 'dts').symlink_to(tree / 'dts', target_is_directory=True)
            (image / 'an7581.mk').symlink_to(tree / 'image/an7581.mk')
            source = (tree / 'image/an7583.mk').read_text()
            dts = '  DEVICE_DTS := an7583-fiberhome-hg5380a-ubi\n'
            fit = '  $(call Device/an7583-ubi-images)\n'
            (image / 'an7583.mk').write_text(source.replace(dts + fit, fit + dts))
            with self.assertRaisesRegex(ValueError, 'fiberhome_hg5380a-ubi: recovery and sysupgrade'):
                profiles.profiles(Path(directory))

    def test_hg5x80a_requires_bosa_and_both_npu_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            modules = root / 'lib/modules/6.18'
            modules.mkdir(parents=True)
            for name in ('airoha-xpon', 'airoha-pon-frontend-core', 'airoha-paged-bosa'):
                (modules / (name + '.ko')).write_bytes(b'module')
            firmware = root / 'lib/firmware/airoha'
            firmware.mkdir(parents=True)
            for part in ('rv32', 'data'):
                filename = f'an7583_npu_{part}_clanker.bin'
                with self.assertRaisesRegex(ValueError, 'missing firmware ' + filename):
                    profiles.check_rootfs(profiles.HG5X80A_PROFILES[0], root, self.boards)
                (firmware / filename).write_bytes(b'firmware')
            for profile in profiles.HG5X80A_PROFILES:
                profiles.check_rootfs(profile, root, self.boards)

    def test_shared_and_per_device_package_selections(self):
        with tempfile.TemporaryDirectory() as directory:
            config = Path(directory) / '.config'
            selected = 'CONFIG_TARGET_airoha_an7583_DEVICE_nokia_xg-040g-mf-ubi=y\n'
            for selection, per_device, valid in (
                    ('y', False, True), ('m', False, False), ('n', False, False),
                    ('m', True, True), ('n', True, False)):
                with self.subTest(selection=selection, per_device=per_device):
                    config.write_text(selected + 'CONFIG_PACKAGE_kmod-airoha-en7572=' + selection + '\n' +
                                      ('CONFIG_TARGET_PER_DEVICE_ROOTFS=y\n' if per_device else ''))
                    if valid:
                        profiles.check_config(config, self.boards)
                    else:
                        with self.assertRaisesRegex(ValueError, 'CONFIG_PACKAGE_kmod-airoha-en7572'):
                            profiles.check_config(config, self.boards)

    def test_per_device_override_cannot_remove_frontend(self):
        with tempfile.TemporaryDirectory() as directory:
            config = Path(directory) / '.config'
            config.write_text('CONFIG_TARGET_DEVICE_airoha_an7583_DEVICE_nokia_xg-040g-mf-ubi=y\n'
                              'CONFIG_PACKAGE_kmod-airoha-en7572=y\n'
                              'CONFIG_TARGET_PER_DEVICE_ROOTFS=y\n'
                              'CONFIG_TARGET_DEVICE_PACKAGES_airoha_an7583_DEVICE_nokia_xg-040g-mf-ubi=' +
                              '"-kmod-airoha-en7572"\n')
            with self.assertRaisesRegex(ValueError, 'override removes required'):
                profiles.check_config(config, self.boards)

    def test_zn515_requires_wifi_packages_in_resolved_config(self):
        with tempfile.TemporaryDirectory() as directory:
            config = Path(directory) / '.config'
            source = (ROOT / 'configs/an7581.config').read_text()
            profile_packages = 'CONFIG_TARGET_DEVICE_PACKAGES_airoha_an7581_DEVICE_znxt_zn515xg-d'
            config.write_text(source)
            profiles.check_config(config, self.boards)
            for package in profiles.ZN515_WIFI_PACKAGES:
                with self.subTest(package=package):
                    config.write_text(source.replace(f'CONFIG_PACKAGE_{package}=m\n', ''))
                    with self.assertRaisesRegex(ValueError, 'select CONFIG_PACKAGE_' + package):
                        profiles.check_config(config, self.boards)
                    config.write_text(source.replace(f'{profile_packages}=""',
                                                     f'{profile_packages}="-{package}"'))
                    with self.assertRaisesRegex(ValueError, 'device override removes required ' + package):
                        profiles.check_config(config, self.boards)

    def test_provider_phandle_not_unrelated_i2c_node_determines_frontend(self):
        source = '''
        xpon_mac: xpon-mac@1 { status = "disabled"; };
        unrelated: optical-front-end@50 { compatible = "airoha,en7572"; };
        bosa: optical-front-end@51 { compatible = "fiberhome,hg5x-bosa", "airoha,paged-bosa"; };
        &xpon_mac { optical-front-end = <&bosa>; status = "okay"; };
        '''
        self.assertEqual(profiles.required_frontend(source), 'kmod-airoha-paged-bosa')
        with self.assertRaisesRegex(ValueError, 'Unknown or ambiguous'):
            profiles.required_frontend(source.replace('airoha,paged-bosa', 'other,frontend'))
        with self.assertRaisesRegex(ValueError, 'disabled frontend'):
            profiles.required_frontend(source + '&bosa { status = "disabled"; };')

    def test_rootfs_requires_module_and_both_firmware_blobs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            modules = root / 'lib/modules/6.18.58'
            modules.mkdir(parents=True)
            for name in ('airoha-xpon', 'airoha-pon-frontend-core', 'airoha-en7572'):
                (modules / (name + '.ko')).write_bytes(b'module fixture')
            firmware = root / 'lib/firmware/airoha/en7572'
            firmware.mkdir(parents=True)
            for name in profiles.FIRMWARE:
                (firmware / name).write_bytes(b'firmware fixture')
            profiles.check_rootfs('nokia_xg-040g-mf-ubi', root, self.boards)
            (modules / 'airoha-en7572.ko').unlink()
            with self.assertRaisesRegex(ValueError, 'missing module airoha-en7572'):
                profiles.check_rootfs('nokia_xg-040g-mf-ubi', root, self.boards)
            (modules / 'airoha-en7572.ko.zst').write_bytes(b'compressed module fixture')
            profiles.check_rootfs('nokia_xg-040g-mf-ubi', root, self.boards)
            for name in profiles.FIRMWARE:
                path = firmware / name
                path.write_bytes(b'')
                with self.assertRaisesRegex(ValueError, 'missing firmware ' + name):
                    profiles.check_rootfs('nokia_xg-040g-mf-ubi', root, self.boards)
                path.write_bytes(b'firmware fixture')

    def test_zn515_rootfs_requires_driver_and_board_template(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            modules = ('airoha-xpon', 'airoha-pon-frontend-core', 'airoha-en7572') + profiles.ZN515_WIFI_MODULES
            files = [f'lib/modules/6.18.65/{name}.ko' for name in modules]
            files += [f'lib/firmware/airoha/en7572/{name}' for name in profiles.FIRMWARE]
            for name in files + list(profiles.ZN515_WIFI_FILES):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b'file fixture')

            eeprom = root / profiles.ZN515_EEPROM
            with self.assertRaisesRegex(ValueError, 'wrong MT7916D EEPROM template'):
                profiles.check_rootfs(profiles.ZN515_PROFILE, root, self.boards)
            source = ROOT / 'package/firmware/znxt-zn515-mt7916-eeprom/files/mt7916_eeprom.bin'
            eeprom.write_bytes(source.read_bytes())
            profiles.check_rootfs(profiles.ZN515_PROFILE, root, self.boards)
            eeprom.unlink()
            with self.assertRaisesRegex(ValueError, 'missing .*znxt-zn515-mt7916-eeprom'):
                profiles.check_rootfs(profiles.ZN515_PROFILE, root, self.boards)
            (root / 'lib/modules/6.18.65/mt7915e.ko').unlink()
            with self.assertRaisesRegex(ValueError, 'missing module mt7915e'):
                profiles.check_rootfs(profiles.ZN515_PROFILE, root, self.boards)


if __name__ == '__main__':
    unittest.main()
