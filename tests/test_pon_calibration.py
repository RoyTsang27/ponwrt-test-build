"""Feed synthetic factory cells to the production paged BOSA calibration reader."""
import errno
import os
from pathlib import Path
import re
import struct
import subprocess
import tempfile
import unittest
import zlib

SRC = Path(__file__).resolve().parents[1] / 'package/pon/drivers/airoha-pon-frontends/src'
STUBS = r'''
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

typedef uint8_t u8;
typedef uint32_t u32;
struct device { int dummy; };
struct i2c_client { struct device dev; };
struct nvmem_cell { int dummy; };
struct airoha_paged_bosa {
    struct i2c_client *client;
    u32 calibration_id;
    size_t calibration_length;
    u8 *calibration;
};
static struct nvmem_cell test_cell;
static u8 input[4096];
#define devm_nvmem_cell_get(dev, name) ((void)(dev), &test_cell)
#define nvmem_cell_read(c, size) ((void)(c), *(size) = fread(input, 1, sizeof(input), stdin), input)
#define IS_ERR(ptr) ((ptr) == NULL)
#define PTR_ERR(ptr) (-EIO)
#define devm_kmemdup(dev, data, size, flags) (data)
#define kfree(data) ((void)(data))
#define bosa_chip_by_id(id) ((id) == AIROHA_BOSA_CAL_GN28L95 || (id) == AIROHA_BOSA_CAL_UX3363)
static u32 get_unaligned_le16(const u8 *p) { return p[0] | p[1] << 8; }
static u32 get_unaligned_le32(const u8 *p) {
    return get_unaligned_le16(p) | get_unaligned_le16(p + 2) << 16;
}
static u32 crc32_le(u32 crc, const u8 *p, size_t length) {
    while (length--) {
        crc ^= *p++;
        for (int bit = 0; bit < 8; bit++)
            crc = (crc >> 1) ^ ((crc & 1) ? 0xedb88320u : 0);
    }
    return crc;
}
'''
MAIN = r'''
int main(void) {
    struct i2c_client client = {0};
    struct airoha_paged_bosa bosa = { .client = &client };
    int result = bosa_load_calibration(&bosa);
    if (result && (bosa.calibration || bosa.calibration_length))
        return 1;
    if (!result && (bosa.calibration != input + 128 || bosa.calibration_length != 1920))
        return 2;
    printf("%d %u\n", result, bosa.calibration_id);
    return 0;
}
'''


def factory_cell(chip, native=True, length=0x780, offset=0x80):
    header = bytearray(128)
    payload = bytes(range(128)) * 15
    # zlib complements the initial accumulator before processing input.
    seed = 0xffffffff if native else 0
    payload_crc = zlib.crc32(payload, seed)
    if native:
        header[:14] = b'fiberhomebdbob'
        header[0x30] = chip
        struct.pack_into('<III', header, 0x70, length, payload_crc, offset)
    else:
        struct.pack_into('<8sHHIIII', header, 0, b'APONCAL', 1, offset, chip, 1, length, payload_crc)
    struct.pack_into('<I', header, 0x7c, zlib.crc32(header[:0x7c], seed))
    return header + payload


class CalibrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.binary = Path(tmp.name) / 'reader'
        source = (SRC / 'airoha-paged-bosa-main.c').read_text()
        header = (SRC / 'airoha-paged-bosa.h').read_text()
        constants = re.findall(r'^#define AIROHA_BOSA_CAL_.*', source, re.M)
        ids = re.search(r'enum airoha_bosa_calibration_id \{.*?\};', header, re.S)[0]
        reader = re.search(r'^static int bosa_load_calibration\(.*?^\}', source, re.M | re.S)[0]
        program = '\n'.join([STUBS, *constants, ids, reader, MAIN])
        subprocess.run([os.environ.get('CC', 'cc'), '-std=c11', '-Wall', '-Werror', '-x', 'c',
                        '-', '-o', str(cls.binary)], input=program, text=True, check=True)

    def decode(self, cell):
        output = subprocess.check_output([self.binary], input=cell)
        return tuple(map(int, output.split()))

    def test_native_and_normalized_chip_ids(self):
        for chip, expected in ((0, 1), (0x28, 1), (0x2e, 2)):
            self.assertEqual(self.decode(factory_cell(chip)), (0, expected))
        for chip in (1, 2):
            self.assertEqual(self.decode(factory_cell(chip, False)), (0, chip))

    def test_bad_crcs_unknown_chip_and_invalid_lengths(self):
        for native, chip in ((True, 0x28), (False, 1)):
            cell = factory_cell(chip, native)
            for position in (0x40, 0x7c, 0x80, len(cell) - 1):
                damaged = cell.copy()
                damaged[position] ^= 1
                self.assertEqual(self.decode(damaged)[0], -errno.EBADMSG)
            self.assertEqual(self.decode(factory_cell(0xff, native))[0], -errno.ENODEV)
            self.assertEqual(self.decode(cell[:127])[0], -errno.EINVAL)
            self.assertEqual(self.decode(cell[:-1])[0], -errno.EBADMSG)
            for length, offset in ((0x781, 128), (0x77f, 128), (0x780, 127)):
                bad = factory_cell(chip, native, length, offset)
                self.assertEqual(self.decode(bad)[0], -errno.EBADMSG)


if __name__ == '__main__':
    unittest.main()
