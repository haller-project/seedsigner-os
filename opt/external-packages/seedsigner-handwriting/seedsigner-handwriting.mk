################################################################################
#
# seedsigner-handwriting
#
################################################################################

# Built from the app checkout (build.sh clones it into rootfs-overlay/opt before
# running make). The toolchain wrapper adds the CPU flags of the board
# (pi0: -mcpu=arm1176jzf-s -mfpu=vfp -mfloat-abi=hard); the other flags are those
# of the app's Makefile.
SEEDSIGNER_HANDWRITING_VERSION = local
SEEDSIGNER_HANDWRITING_SITE = $(BR2_EXTERNAL_RPI_SEEDSIGNER_PATH)/../rootfs-overlay/opt/src/seedsigner/helpers/handwriting/native
SEEDSIGNER_HANDWRITING_SITE_METHOD = local
SEEDSIGNER_HANDWRITING_LICENSE = MIT

define SEEDSIGNER_HANDWRITING_BUILD_CMDS
	$(TARGET_MAKE_ENV) $(MAKE) -C $(@D) CC="$(TARGET_CC)" clean libhandwriting.so
endef

define SEEDSIGNER_HANDWRITING_INSTALL_TARGET_CMDS
	$(INSTALL) -D -m 0755 $(@D)/libhandwriting.so \
		$(TARGET_DIR)/opt/src/seedsigner/helpers/handwriting/native/libhandwriting.so
endef

$(eval $(generic-package))
