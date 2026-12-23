# SPDX-License-Identifier: GPL-2.0-only
# Isolated Rust host tools for the two AArch64 musl PON packages.
include $(TOPDIR)/rules.mk

PKG_NAME:=pon-rust
PKG_VERSION:=1.96.0
PKG_RELEASE:=1
PKG_LICENSE:=Apache-2.0 OR MIT
PKG_HOST_ONLY:=1

include $(INCLUDE_DIR)/host-build.mk
include $(INCLUDE_DIR)/package.mk

define Package/pon-rust
  SECTION:=lang
  CATEGORY:=Languages
  TITLE:=Rust toolchain for PON userspace
  BUILDONLY:=1
endef

# https://static.rust-lang.org/dist/channel-rust-1.96.0.toml
# The source bootstrap in the pinned feed needs an expired rust-dev CI archive.
PON_RUST_PREFIX:=$(STAGING_DIR_HOSTPKG)/lib/pon-rust
PON_RUST_HOST:=x86_64-unknown-linux-gnu
PON_RUST_TARGET:=aarch64-unknown-linux-musl

define RustComponent
  PON_RUST_COMPONENTS += $(1)-$(PKG_VERSION)-$(2)
  PON_RUST_HASH.$(1)-$(PKG_VERSION)-$(2) := $(3)
  define Download/pon-$(1)-$(2)
    URL:=https://static.rust-lang.org/dist/2026-05-28
    FILE:=$(1)-$(PKG_VERSION)-$(2).tar.xz
    HASH:=$(3)
  endef
  $$(eval $$(call Download,pon-$(1)-$(2)))
endef

$(eval $(call RustComponent,rustc,$(PON_RUST_HOST),7d7fa1d0cfb0fab71a956bb78f41107202c17f30ab56c45288e869a37fd9633d))
$(eval $(call RustComponent,cargo,$(PON_RUST_HOST),dee75c3c8f9f600ad75bc0c93249e767d3047845a4dd668327ce43ab039ba266))
$(eval $(call RustComponent,rust-std,$(PON_RUST_HOST),c09c7c646248f14f473f5f7a029af15ee57c3a9f9bc93dfa72d9621938586b82))
$(eval $(call RustComponent,rust-std,$(PON_RUST_TARGET),e7d89a29abcc2cf2f31cfe3d898c1713fb12f395e788809d3b01b23fdd5813b4))

# Recheck every cached archive before unpacking or running any installer.
define Host/Prepare
	$(foreach c,$(PON_RUST_COMPONENTS),$(MKHASH) sha256 $(DL_DIR)/$(c).tar.xz | grep -Fxq '$(PON_RUST_HASH.$(c))' && ) true
	$(foreach c,$(PON_RUST_COMPONENTS),tar -xJf $(DL_DIR)/$(c).tar.xz -C $(HOST_BUILD_DIR) && ) true
endef

define Host/Configure
endef

define Host/Compile
endef

define Host/Install
	$(foreach c,$(PON_RUST_COMPONENTS),$(HOST_BUILD_DIR)/$(c)/install.sh --prefix=$(PON_RUST_PREFIX) --disable-ldconfig && ) true
	$(PON_RUST_PREFIX)/bin/rustc --version | grep -F 'rustc $(PKG_VERSION) '
	$(PON_RUST_PREFIX)/bin/cargo --version | grep -F 'cargo $(PKG_VERSION) '
	test -d $(PON_RUST_PREFIX)/lib/rustlib/$(PON_RUST_TARGET)/lib
endef

define Host/Clean
	rm -rf $(PON_RUST_PREFIX)
endef

$(eval $(call HostBuild))
$(eval $(call BuildPackage,pon-rust))
