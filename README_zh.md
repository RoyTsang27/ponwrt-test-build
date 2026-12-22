# PonWrt

[English](README.md) | 简体中文

PonWrt 基于 [ImmortalWrt](https://github.com/immortalwrt/immortalwrt)，增加了对 Airoha AN7581 和 AN7583 PON 设备的支持。

## ⚠️ 免责声明

PonWrt 是一个用于研究和开发的开源光猫固件项目。

刷写固件或修改 PON 相关配置存在风险，可能导致设备无法启动、配置或设备数据丢失、PON 无法注册等问题。操作前请务必备份原厂固件及设备相关数据。

使用者应自行确保相关操作符合当地法律法规及运营商相关规定。请勿将本项目用于未经授权的网络接入、冒用或复制他人设备身份，或干扰运营商网络正常运行。

因刷写、配置或使用本项目产生的设备故障、网络服务异常及其他后果，由使用者自行承担。

## 支持设备

| SoC | 设备 | Profile | 原厂校准/身份数据分区 |
| --- | --- | --- | --- |
| AN7581 | FiberHome AN4475-G2 | `fiberhome_an4475-g2` | `factory`（2 MiB AN4-2MiB） |
| AN7581 | FiberHome HG5382A | `fiberhome_hg5382a` | `factory` |
| AN7581 | FiberHome HG5385F CT | `fiberhome_hg5385f-ct` | `factory` |
| AN7581 | FiberHome HG5585F CT | `fiberhome_hg5585f-ct` | `factory` |
| AN7581 | FiberHome HG5585F CU | `fiberhome_hg5585f-cu` | `factory` |
| AN7581 | Gemtek XG2010G | `gemtek_xg2010g` | `dsd` |
| AN7581 | Nokia XG-040G-MD tcboot | `nokia_xg-040g-md-tcboot` | `bosa`、`ri`（UBI 卷） |
| AN7581 | Nokia XG-040G-MD UBI | `nokia_xg-040g-md-ubi` | `bosa`、`ri` |
| AN7581 | Nokia XG-040G-TF UBI | `nokia_xg-040g-tf-ubi` | `bosa`、`ri` |
| AN7581 | Nokia XG-140G-TF tcboot | `nokia_xg-140g-tf-tcboot` | `bosa`、`ri`（UBI 卷） |
| AN7581 | UnionMan UNG00A | `unionman_ung00a` | `reservearea` |
| AN7581 | ZNXT ZN504XG-D | `znxt_zn504xg-d` | `reservearea` |
| AN7581 | ZNXT ZN515XG-D | `znxt_zn515xg-d` | `reservearea` |
| AN7583 | FiberHome HG5380A UBI | `fiberhome_hg5380a-ubi` | `bosacal`、`identity` |
| AN7583 | FiberHome HG5580A UBI | `fiberhome_hg5580a-ubi` | `bosacal`、`identity` |
| AN7583 | Nokia XG-040G-MF | `nokia_xg-040g-mf`、`nokia_xg-040g-mf-ubi` | `bosa`、`ri` |
| ZX279133 | Skyworth SK-D840N | `skyworth_sk-d840n` | Native241 `parameter tags` 分区 |

## 编译

```sh
#  安装编译所需的工具链和库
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


#  拉取源码
git clone https://github.com/pbs05/ponwrt.git
cd ponwrt

#  更新并安装 feeds（软件包源）
./scripts/feeds update -a
./scripts/feeds install -a

#  选择配置 以目标7581为例
cp configs/an7581.config .config
#  若目标是 AN7583，改用下面这行：
cp configs/an7583.config .config


#  开始编译
# -j$(nproc) 表示用所有 CPU 核心并行编译，加快速度
make defconfig
make -j$(nproc)
```

固件位于 `bin/targets/airoha/an7581/` 或 `bin/targets/airoha/an7583/`。

本地编译 LLVM 时，通过 [LLVM 的 Ninja 作业池](https://llvm.org/docs/CMake.html#frequently-used-llvm-related-variables)
将 Clang 编译并发限制为两个任务，独立于固件的 `make -j` 设置。内存较少的
主机在配置新的 LLVM 构建时，可以在 make 命令行指定
`LLVM_BPF_COMPILE_JOBS=1`。此设置只限制并发，每个编译进程仍需要足够的内存。

如果 `tools/llvm-bpf` 出现 `Killed signal terminated program cc1plus`，
通常是主机或容器触及内存限制，请通过主机的内核/OOM 日志确认。
可以降低并发继续编译，保留已完成的目标文件：

```sh
make tools/llvm-bpf/compile -j1 V=s
make -j2 V=s
```

此类失败无需执行 `make clean`。如果单个编译进程仍无法运行，需要增加内存、
在允许时增加 swap，或提高容器的内存限制。

签名发布与内核更新检查请参阅 [SECURITY.md](SECURITY.md)。
发布流程固定 feeds 的提交版本，开发构建的 feeds 继续跟随上游。

## 刷入

**全新安装或恢复出厂设置后，Wi-Fi 默认关闭。** 请使用网线连接设备，在 LuCI 的“网络 → 无线”中设置加密方式和密码，再启用所需的无线电。保留配置升级时，已有的无线设置不变。新识别的无线电默认关闭。

已安装 Nokia tcboot U-Boot 的设备请参阅 [tcboot 编译与镜像指南](docs/XG-040G-MD-TCBOOT.md)。

使用 [AN758x-Stock2UBI](https://github.com/pbs05/an758x-stock2ubi) 备份原厂闪存并安装 UBI 布局。启动镜像和 Web 恢复界面由 [AN758x U-Boot](https://github.com/pbs05/uboot-an758x) 提供。

刷入 PonWrt 后，通过 U-Boot Web 或 LuCI 的“网络 → PON → 配置 → PON board data”恢复原厂校准和身份数据。烽火 `factory` 需要先使用 [FiberHome Factory](https://github.com/pbs05/fiberhome-factory) 转换；转换后的烽火数据、`reservearea` 和 `dsd` 写入 PonWrt 的 `factory` 卷；Nokia 的 `bosa` 和 `ri` 写入同名卷。
