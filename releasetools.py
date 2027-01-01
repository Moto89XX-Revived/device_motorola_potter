#
# Copyright (C) 2026 The LineageOS Project
#
# SPDX-License-Identifier: Apache-2.0
#

METADATA_DEVICE = "/dev/block/bootdevice/by-name/carrier"

def FullOTA_InstallEnd(info):
  OTA_InstallEnd(info)

def IncrementalOTA_InstallEnd(info):
  OTA_InstallEnd(info)

def OTA_InstallEnd(info):
  info.script.Print("Checking the metadata partition...")
  info.script.AppendExtra(
      'is_mounted("/metadata") || '
      'ifelse(mount("ext4", "EMMC", "{0}", "/metadata"), '
      'unmount("/metadata"), '
      'format("ext4", "EMMC", "{0}", "0", "/metadata") || '
      'ui_print("Failed to format the metadata partition"));'.format(METADATA_DEVICE))
