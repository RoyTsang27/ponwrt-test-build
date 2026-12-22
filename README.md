# PonWrt

English | [简体中文](README_zh.md)

PonWrt is based on [ImmortalWrt](https://github.com/immortalwrt/immortalwrt) and adds support for Airoha AN7581 and AN7583 PON devices.

## ⚠️ Disclaimer

PonWrt is an open-source firmware project intended for research and development.

Flashing firmware or modifying PON-related settings involves risks and may result in boot failure, loss of configuration or device-specific data, or failure to register with the PON network. Please back up the original firmware and device data before making any changes.

Users are responsible for ensuring that their use complies with applicable laws, regulations, and network operator requirements. Do not use this project for unauthorized network access, impersonating or cloning another device's identity, or interfering with operator networks.

The authors and contributors are not responsible for device damage, network service disruption, or other consequences resulting from flashing, configuring, or using this project.

## Supported devices

| SoC | Device | Profile | Stock calibration / identity data |
| --- | --- | --- | --- |
| AN7581 | FiberHome AN4475-G2 | `fiberhome_an4475-g2` | `factory` (2 MiB AN4-2MiB) |
| AN7581 | FiberHome HG5382A | `fiberhome_hg5382a` | `factory` |
| AN7581 | FiberHome HG5385F CT | `fiberhome_hg5385f-ct` | `factory` |
| AN7581 | FiberHome HG5585F CT | `fiberhome_hg5585f-ct` | `factory` |
| AN7581 | FiberHome HG5585F CU | `fiberhome_hg5585f-cu` | `factory` |
| AN7581 | Gemtek XG2010G | `gemtek_xg2010g` | `dsd` |
| AN7581 | Nokia XG-040G-MD tcboot | `nokia_xg-040g-md-tcboot` | `bosa`, `ri` (UBI volumes) |
| AN7581 | Nokia XG-040G-MD UBI | `nokia_xg-040g-md-ubi` | `bosa`, `ri` |
| AN7581 | Nokia XG-040G-TF UBI | `nokia_xg-040g-tf-ubi` | `bosa`, `ri` |
| AN7581 | Nokia XG-140G-TF tcboot | `nokia_xg-140g-tf-tcboot` | `bosa`, `ri` (UBI volumes) |
| AN7581 | UnionMan UNG00A | `unionman_ung00a` | `reservearea` |
| AN7581 | ZNXT ZN504XG-D | `znxt_zn504xg-d` | `reservearea` |
| AN7581 | ZNXT ZN515XG-D | `znxt_zn515xg-d` | `reservearea` |
| AN7581 | H3C HM2004-DU | `h3c_hm2004-du` | `factory` |
| AN7583 | FiberHome HG5380A UBI | `fiberhome_hg5380a-ubi` | `bosacal`, `identity` |
| AN7583 | FiberHome HG5580A UBI | `fiberhome_hg5580a-ubi` | `bosacal`, `identity` |
| AN7583 | Nokia XG-040G-MF | `nokia_xg-040g-mf`, `nokia_xg-040g-mf-ubi` | `bosa`, `ri` |
| ZX279133 | Skyworth SK-D840N | `skyworth_sk-d840n` | Native241 `parameter tags` partition |

## Build

```sh
#  Install the required toolchain and libraries for building
sudo apt update -y
sudo apt full-upgrade -y
sudo apt install -y ack antlr3 asciidoc autoconf automake autopoint binutils bison build-essential \
  bzip2 ccache clang cmake cpio curl device-tree-compiler ecj fastjar flex gawk gettext gcc-multilib \
  g++-multilib git gnutls-dev gperf haveged help2man intltool lib32gcc-s1 libc6-dev-i386 libelf-dev \
  libglib2.0-dev libgmp3-dev libltdl-dev libmpc-dev libmpfr-dev libncurses-dev libpython3-dev \
  libreadline-dev libssl-dev libtool libyaml-dev libz-dev lld llvm lrzsz mkisofs msmtp nano \
  ninja-build p7zip p7zip-full patch pkgconf python3 python3-pip python3-ply python3-docutils \
  python3-pyelftools qemu-utils re2c rsync scons squashfs-tools subversion swig texinfo uglifyjs \
  upx-ucl unzip vim wget xmlto xxd zlib1g-dev zstd



#  Clone the source code
git clone https://github.com/pbs05/ponwrt.git
cd ponwrt


#  Update and install feeds (package sources)
./scripts/feeds update -a
./scripts/feeds install -a


#  Select a configuration, using 7581 as an example
cp configs/an7581.config .config
#  If the target is AN7583, use the following line instead:
cp configs/an7583.config .config



#  Start building
# -j$(nproc) means compiling in parallel with all CPU cores to speed things up
make defconfig
make -j$(nproc)
```

Images are written to `bin/targets/airoha/an7581/` or `bin/targets/airoha/an7583/`.

For the ZTE-based Skyworth, follow the [SK-D840N build and image guide](docs/SK-D840N.md).

When building LLVM locally, Clang compilation is limited to two concurrent jobs
using [LLVM's Ninja job pool](https://llvm.org/docs/CMake.html#frequently-used-llvm-related-variables),
independently of the firmware's `make -j` setting. Set
`LLVM_BPF_COMPILE_JOBS=1` on the make command line when configuring a new LLVM
build on a host with less memory. This limits concurrency; sufficient RAM for
each compiler process is still required.

If `tools/llvm-bpf` fails with `Killed signal terminated program cc1plus`, a host
or container memory limit is a likely cause. Confirm with the host's kernel/OOM
logs. Resume with fewer jobs, keeping completed objects:

```sh
make tools/llvm-bpf/compile -j1 V=s
make -j2 V=s
```

There is no need to run `make clean` for this failure. More RAM, swap (where
permitted), or a higher container memory limit may be necessary if one compiler
process still cannot fit.

If GLib fails with `Run-time dependency libffi found: NO` followed by
`Subproject exists but has no meson.build file`, see the
[target libffi staging diagnosis and rebuild steps](docs/GLIB2-BUILD.md).

For signed releases and kernel update checks, see [SECURITY.md](SECURITY.md).
Release workflows use pinned feeds; development feeds continue to follow upstream.

## Install

**Wi-Fi starts off on a fresh install or factory reset.** Connect by Ethernet,
open **Network → Wireless** in LuCI, set encryption and a password, then enable
the desired radios. Upgrades that keep settings preserve existing radio
choices. Newly detected radios also start disabled.

For an existing Nokia tcboot U-Boot installation, use the [tcboot build and image guide](docs/XG-040G-MD-TCBOOT.md).

Use [AN758x-Stock2UBI](https://github.com/pbs05/an758x-stock2ubi) to back up the stock flash and install the UBI layout. Boot images and Web recovery are provided by [AN758x U-Boot](https://github.com/pbs05/uboot-an758x).

After installing PonWrt, restore the stock calibration and identity data through U-Boot Web or **Network → PON → Configuration → PON board data** in LuCI. Convert FiberHome `factory` backups with [FiberHome Factory](https://github.com/pbs05/fiberhome-factory) first. Restore converted FiberHome data, `reservearea`, or `dsd` backups to the PonWrt `factory` volume. Nokia `bosa` and `ri` backups use volumes with the same names.

The PON driver and userspace repositories are maintained as built-in, default
packages for AN7581 and AN7583. See [PON integration](package/pon/README.md) and
[the PON security audit](docs/PON-SECURITY-AUDIT.md) for provenance and fixes.

The supplied configurations install the required optical frontend modules
directly: EN7572 for Nokia/ZNXT/Unionman/H3C/Gemtek PON boards, and paged-BOSA
for FiberHome boards. The [PON frontend check](docs/PON-FRONTENDS.md) lists the
audited profiles, build checks, and the missing-status diagnosis.

Linux 6.18.60 is documented in
[the kernel update](docs/KERNEL-6.18.60.md),
and [the upstream integration audit](docs/UPSTREAM-AUDIT-2026-11-03.md).
