# PonWrt feature review, December 22, 2026

The [upstream snapshot](https://github.com/pbs05/ponwrt/tree/22ef18f93797d21144bf9d47aac69e314372ee30)
and [starting branch](https://github.com/RoyTsang27/ponwrt-test-build/tree/f82d6db768afa6f71e1f53c89c1b158cd25c01e4)
were unchanged since the previous import. Every model in the upstream device
table was already present. This pass reviewed outstanding Airoha features
and selected network service changes. It does not certify the full ImmortalWrt
merge or the behavior of individual boards.

## Selected changes

The 17 cherry-picks retain their original commit IDs in the Git messages.
The short IDs below refer to pbs05/ponwrt.

| Source commits | Behavior and integration |
| --- | --- |
| `068f6f3932`, `844a34e63f` | Match AN7583's two CPUs and describe the performance monitor on both SoCs. The monitor requires a build with perf events enabled. |
| `6fb4399f59`, `a16b5d82d7` | Match both I²C buses on each SoC with the Airoha driver data. Keep the optional reset for boards without a reset property and fall back to MT7621 defaults if match data is absent. |
| `71289319f8`, `0b9d395194` | Spread QDMA interrupts before packet steering and size socket buffers before local sysctls. Skip machines with missing bank groups, missing affinity controls, an existing CPU split or invalid memory data as applicable. |
| `dae62bd693`, `1f94fa3b57` | Check ring capacity before editing retryable TX frames. Use the local DMA device selection and PON flags. Defer freeing classifier tables only when existing hardware paths are retained. |
| `16caa1fe55` | Preserve an existing device or VLAN when migrating a legacy bridge with no port list. |
| `d61504b463`, `7e7770d865`, `a6ec9b582d`, `732c54a22f` | Watch the hosts directory, keep file indices unique, publish from hidden temporary files and restore upstream DNS on last-instance shutdown. Keep the branch's existing dnsmasq jail, startup and lease API. |
| `26410f4160`, `20c44f41b2`, `955b582a66`, `b58559f12c` | Update uHTTPd through November 5, expose per-source script request limits and default new EC certificates to P-384. Preserve HTTPS listeners and redirection. |

The only extraction from [the MT7916 offload series](https://github.com/pbs05/ponwrt/commit/181100b18220f01e50eee3b9de1a668db76a4396)
is its read-only NPU status patch. The driver reports `fw_version` from the
probe result and `num_cores` from the array it initializes. These values
do not establish current firmware health.

The local first-boot change disables new mac80211 radios at configuration
generation time, including late arrivals. Saved radios and existing interface
names are preserved. Configure Wi-Fi encryption and a password over Ethernet
before enabling a radio.

## Deferred changes

- MT7916 WED, direct intra-BSS forwarding and the associated per-direction
  QoS changes couple a different mt76 tree with new firmware, DMA pools and
  packet paths. These need hardware testing for isolation and forwarding.
- The AN4475-G2 FSL change releases the existing GPIO reservation without
  a matching FSL driver in the integrated packages. The HG5585F worker
  affinity series also disables user packet steering. Both remain out.
- The Gemtek XR1710G code adds factory volume reconstruction outside the
  listed PON profiles. No new flash writes, partition conversions, clock
  provider replacement or bootloader changes were imported.
- Upstream feed and workflow changes assume a different release layout.
  This branch keeps its pinned feeds, built-in PON packages, signed releases,
  tcboot checks and Linux 6.18.70.

## Verification

- Checked SHA-256 against the packaged Linux, dnsmasq and final uHTTPd
  source pins. Applied 614 kernel patches and ran the prepared kernel
  checks. The new kernel patches and all 32 dnsmasq patches applied with
  zero fuzz.
- Compiled all 30 AN7581/AN7583 device trees and compared warnings to
  the starting branch. No new warnings appeared. Verified the CPU counts,
  PMU and two I²C matches in each output.
- Tested the compiled classifier retention predicate with reordered entries,
  priority changes, missing paths and changed GEM and T-CONT values.
- Ran the Wi-Fi generator with the pinned ucode interpreter and simulated
  board, sysfs and UCI data. Tested fresh setup, saved settings, late
  detection and an existing interface name.
- Checked all 30 profiles and the four saved configurations with
  `configs/release.config` applied. These static checks do not replace
  a full firmware build. Boot, optical registration, Wi-Fi enablement
  and sustained network traffic still need physical testing.
