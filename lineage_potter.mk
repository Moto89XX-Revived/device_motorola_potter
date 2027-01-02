$(call inherit-product, $(SRC_TARGET_DIR)/product/core_64_bit_only.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/go_defaults.mk)
$(call inherit-product, vendor/lineage/config/common_full_go_phone.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/full_base_telephony.mk)

# Device
$(call inherit-product, $(LOCAL_PATH)/device.mk)

WITH_ADB_INSECURE := true

PRODUCT_BRAND := motorola
PRODUCT_DEVICE := potter
PRODUCT_MANUFACTURER := motorola
PRODUCT_MODEL := Moto G (5) Plus
PRODUCT_NAME := lineage_potter

PRODUCT_BUILD_PROP_OVERRIDES += \
    BuildFingerprint="motorola/potter/potter:8.1.0/OPSS28.85-17-4/28698:user/release-keys" \
    BuildDesc="potter-user 8.1.0 OPSS28.85-17-4 28698 release-keys" \
    DeviceName=potter

