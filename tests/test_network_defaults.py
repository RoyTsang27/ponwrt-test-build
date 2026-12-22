"""Run network startup logic against temporary files, never the host network."""
from pathlib import Path
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
INIT = ROOT / 'target/linux/airoha/base-files/etc/init.d'
BASE = ROOT / 'package/base-files/files'
DNSMASQ = ROOT / 'package/network/services/dnsmasq/files/dnsmasq.init'


class NetworkDefaults(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def shell(self, script):
        return subprocess.check_output(['sh', '-c', script], text=True, cwd=self.root)

    def test_socket_buffers_and_invalid_memory(self):
        script = (INIT / 'ponwrt-net-tune').read_text().replace('/proc/meminfo', 'meminfo')
        script += '\nsysctl() { printf "%s\\n" "$@"; }\nstart\n'
        for mem, tier in (('357999', 1), ('358400', 2), ('786431', 2), ('786432', 4),
                          ('bad', 0), ('', 0), ('0', 0)):
            with self.subTest(mem=mem):
                (self.root / 'meminfo').write_text(f'MemTotal: {mem} kB\n')
                output = self.shell(script).splitlines()
                if not tier:
                    self.assertEqual(output, [])
                    continue
                tcp = min(tier * 4194304, 12582912)
                self.assertIn(f'net.core.netdev_max_backlog={tier * 2048}', output)
                self.assertIn(f'net.core.rmem_max={tier * 1048576}', output)
                self.assertIn(f'net.ipv4.tcp_rmem=4096 131072 {tcp}', output)
                self.assertIn(f'net.ipv4.tcp_wmem=4096 16384 {tcp}', output)

    def test_irq_banks_and_existing_policy(self):
        script = (INIT / 'airoha-irq-affinity').read_text()
        script = script.replace('/sys/devices/system/cpu/cpu1/online', 'online')
        script = script.replace('/proc/', './') + '\nstart\n'
        masks = []
        for i in range(8):
            irq = self.root / 'irq' / str(40 + i)
            irq.mkdir(parents=True)
            (irq / 'effective_affinity_list').write_text('0\n')
            masks.append(irq / 'smp_affinity_list')
            masks[-1].write_text('original\n')
        rows = [f'{40+i}: 0 0 GICv3 0 Level airoha_eth.{i}\n' for i in range(8)]
        (self.root / 'interrupts').write_text(''.join(rows[:4]))
        (self.root / 'online').write_text('1\n')
        self.shell(script)
        (self.root / 'interrupts').write_text(''.join(rows) + '88: 0 0 unrelated\n')
        (self.root / 'online').write_text('0\n')
        self.shell(script)
        (self.root / 'online').write_text('1\n')
        last = self.root / 'irq/47/effective_affinity_list'
        last.write_text('1\n')
        self.shell(script)
        self.assertEqual([m.read_text() for m in masks], ['original\n'] * 8)
        last.write_text('0\n')
        self.shell(script)
        self.assertEqual([m.read_text() for m in masks], ['0\n'] * 4 + ['1\n'] * 4)

    def test_resolver_fallback_only_for_last_local_instance(self):
        source = DNSMASQ.read_text()
        functions = source[source.index('dnsmasq_localuse()'):source.index('nftables_clear()')]
        script = functions + '''
RESOLVCONF=./resolv.conf
BASEDHCPSTAMPFILE=./stamps
instance=main
config_get() { export "$1=${4}"; }
config_get_bool() { config_get "$@"; }
config_foreach() { "$1" main; "$1" other; }
service_running() { [ "$1" = "$other" ]; }
dnsmasq_resolvconf_link() { echo linked; }
'''
        resolver = self.root / 'resolv.conf'
        resolver.write_text('nameserver 127.0.0.1\n')
        self.assertEqual(self.shell(script + 'other=other; dnsmasq_stop main'), '')
        self.assertFalse(resolver.is_symlink())
        self.assertEqual(self.shell(script + 'other=; dnsmasq_stop main'), 'linked\n')
        self.assertEqual(resolver.readlink(), Path('resolv.conf.auto'))

    def test_bridge_migration_preserves_existing_vlan(self):
        source = (BASE / 'etc/uci-defaults/11_network-migrate-bridges').read_text()
        script = source[source.index('migrate_bridge()'):source.index('config_load network')]
        script += '''
config_get() {
    case "$3" in
        type) type=bridge ;;
        ifname) ifname= ;;
        device) device=br-lan.2 ;;
    esac
}
uci() { echo "$*"; }
migrate_bridge wan
'''
        self.assertEqual(self.shell(script), '-q delete network.wan.type\n')
