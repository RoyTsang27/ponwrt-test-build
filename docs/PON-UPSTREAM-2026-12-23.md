# PON integration review, 23 December 2026

This update carries forward the [security audit](PON-SECURITY-AUDIT.md).
The [source pins](../package/pon/upstream.json) identify the last reviewed
commit of each repository. The built-in copies include local changes.
The original standalone security patches still target the original audit bases.

## Optical drivers

[15 commits from e5194d2 through bea1486](https://github.com/pbs05/openwrt-pon-drivers/compare/e5194d2dfd169eef8f4a944fdc3f929e0287b680...bea1486fc63c4ad4c381fb179848b64b1a64e04b)

| Commit | Review and disposition |
| --- | --- |
| 383e43f | Stop TX queues during deferred probe without taking the global transmit lock. |
| 2f24839 | Merge of #9. Reviewed with 383e43f. |
| 33e02a3 | Poll EN7572 readiness and support firmware reload. Serialize polling with gate changes and omit periodic register dumps. |
| a24ef29 | Recover a stalled EPON transmitter in stages. Keep the cooldown and discard pending work on registration. Omit the writable debugfs recovery commands. |
| 6e3a978 | Merge of #11. Reviewed with the two preceding driver changes. |
| 2789b97 | Fold release bumps into the final package revisions. |
| e81133b | Prepare an unprepared optical frontend again on EAGAIN before arming TX. |
| 0d4fca1 | Run the production recovery worker and negative controls with stubbed hardware in CI. |
| 801c16b | Merge of #12. Reviewed with the retry and test changes. |
| 47ad313 | Keep read-only recovery counters and concise event reporting. |
| 4c1aa29 | Enable stock bandwidth map filters for AN7583 XG-PON and report check status. |
| 977981a | Rate-limit RX MBI overrun recovery. The threshold defaults to zero, leaving it disabled. |
| 30b300f | Handle XGS-PON burst profiles, broadcast IDs and ranging. Include the host tests. |
| 88ae06e | Allow AN7583 paged optics. Check both header and payload CRCs with the format-specific seed for BDBOB and APONCAL. |
| bea1486 | Acknowledge ranging and default allocation ID updates. |

## Userspace

[8 commits from cce9d75 through c5c145a](https://github.com/pbs05/openwrt-pon-userspace/compare/cce9d756742487b378749c606b30e13ee9b0f093...c5c145a5dd551d78ae6384627b3257d3809ffdff)

| Commit | Review and disposition |
| --- | --- |
| 10f4a9e | Report the eight-byte CTC ONU serial in leaf 0x0001. |
| 3c85919 | Merge of #13. Reviewed with the serial change. |
| a903fcc | Read the active serial from the parent interface. Validate all 16 hexadecimal digits before decoding. |
| b2ca335 | Track VLAN rules by object with a 32-object limit and allow in-place replacement at capacity. |
| 0d79bbd | Display optical readings on the LuCI overview using the existing read ACL. Hide unavailable and unsuccessful results. |
| 7f1783f | Add ANI-G and operator-specific managed entities while keeping entity limits, table budgets and atomic updates. |
| 080cd9a | Retain the ASCII guard for hex decoding. Defer the identity and authentication overrides, forced service readiness and success responses for unsupported operations. |
| c5c145a | Add the optional ALCL HGU port layout. Keep the existing layout by default. |

## Build coverage

The [FiberHome image fix](https://github.com/pbs05/ponwrt/commit/c2dec6dfb81255ba739eec13f186573318316fb8)
is in the main tree, separate from the 23 package commits. Expand both FIT
recipes after assigning each board's device tree. CI adds HG5382A to the
AN7581 tcboot build and HG5380A and HG5580A to the AN7583 Nokia UBI build.
Check the installed modules and required firmware inside the actual images,
and verify each sysupgrade signature. The CI overlays leave standalone device
profiles unchanged.

On x86-64 GNU/Linux hosts targeting AArch64 musl, the two PON Rust packages
use the checksum-pinned Rust 1.96.0 release components in a private staging
directory. This avoids the unavailable rust-dev CI archive required by the
feed's source bootstrap. Keep the pinned feed's cross compiler settings,
Cargo lockfiles and frozen vendor builds. Other hosts retain the feed toolchain.

Host tests and image checks cannot confirm optical registration, cold-start
recovery or real flash upgrades. Those require the corresponding hardware.
