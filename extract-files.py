#!/usr/bin/env -S PYTHONPATH=../../../tools/extract-utils python3
#
# SPDX-FileCopyrightText: 2026 The LineageOS Project
# SPDX-License-Identifier: Apache-2.0
#

from pathlib import Path

from extract_utils.tools import (
    DEFAULT_PATCHELF_VERSION,
    patchelf_version_path_map,
)
from extract_utils.utils import run_cmd

from extract_utils.fixups_lib import (
    lib_fixup_remove,
    lib_fixups,
    lib_fixups_user_type,
)
from extract_utils.fixups_blob import (
    blob_fixup,
    blob_fixups_user_type,
)
from extract_utils.main import (
    ExtractUtils,
    ExtractUtilsModule,
)


potter_lib_fixups: lib_fixups_user_type = {
    **lib_fixups,
    'libgralloc1shim': lib_fixup_remove,
}

PPEISCORE_SYMBOL_RENAMES = (
    ("glGetProgramBinary", "glGetProgramBinaryOES"),
    ("glProgramBinary", "glProgramBinaryOES"),
)


# The legacy blob uses core GL names, while the vendor GLES ABI exports OES
# symbols. Keep this map next to the fixup so extraction stays deterministic.
def rename_ppeiscore_symbols(
    _ctx, _file, file_path, *_args, tmp_dir=None, **_kwargs
):
    if tmp_dir is None:
        raise RuntimeError("ppeiscore symbol fixup requires a temporary directory")

    symbol_map = Path(tmp_dir, "ppeiscore-symbols.map")
    symbol_map.write_text(
        "\n".join(
            f"{old} {new}" for old, new in PPEISCORE_SYMBOL_RENAMES
        )
        + "\n",
        encoding="utf-8",
    )
    run_cmd(
        [
            patchelf_version_path_map[DEFAULT_PATCHELF_VERSION],
            "--rename-dynamic-symbols",
            str(symbol_map),
            file_path,
        ]
    )


namespace_imports = [
    'device/motorola/msm8953-common',
    'device/motorola/potter',
    'vendor/motorola/msm8953-common',
    'hardware/motorola',
    'hardware/qcom-caf/msm8953',
    'vendor/qcom/opensource/commonsys/display',
    'vendor/qcom/opensource/display',
]

blob_fixups: blob_fixups_user_type = {

    'vendor/bin/hw/android.hardware.biometrics.fingerprint@2.1-fpcservice': blob_fixup()
        .binary_regex_replace(b'/firmware/image', b'/vendor/f/image'),

    'vendor/etc/init/android.hardware.biometrics.fingerprint@2.1-service.rc': blob_fixup()
        .regex_replace('group system input 9015', 'group system uhid input 9015'),

    (
        'vendor/bin/hw/android.hardware.biometrics.fingerprint@2.1-fpcservice',
        'vendor/lib/com.fingerprints.extension@1.0_vendor.so',
    ): blob_fixup()
        .replace_needed('libhidlbase.so', 'libhidlbase-v32.so'),

    'vendor/lib/libmmcamera2_sensor_modules.so': blob_fixup()
        .binary_regex_replace(b'/system/etc/camera/', b'/vendor/etc/camera/'),

    'vendor/lib/lib_mottof.so': blob_fixup()
        .remove_needed('libgui.so'),

    'vendor/lib/libgralloc1.so': blob_fixup()
        .replace_needed('libgrallocutils.so', 'libgralloc1shim.so'),

    'vendor/lib/libmot_gpu_mapper.so': blob_fixup()
        .replace_needed('libgui.so', 'libgui_shim_vendor.so')
        .add_needed('libgui_vendor.so')
        .add_needed('libcamera_graphicbuffer_shim.so')
        .binary_regex_replace(b'(_ZNK?7android13)GraphicBuffer', rb'\1SandersBuffer'),

    (
        'vendor/lib/libmmcamera_pdaf.so',
        'vendor/lib/libmmcamera_pdafcamif.so',
        'vendor/lib/libmmcamera_tintless_bg_pca_algo.so',
    ): blob_fixup()
        .add_needed('liblog.so'),

    'vendor/lib/libllvd_smore.so': blob_fixup()
        .add_needed('liblog.so'),

    'vendor/lib/libmmcamera_hdr_gb_lib.so': blob_fixup()
        .add_needed('liblog.so'),

    'vendor/lib/libmmcamera2_stats_modules.so': blob_fixup()
        .replace_needed('libgui.so', 'libgui_shim_vendor.so')
        .remove_needed('libandroid.so')
        .binary_regex_replace(b'\x60\xf9\x5f\x07', b'\x60\xf9\x4f\x07')
        # AF locks the exposure while it is focusing (status 3), then waits for
        # the exposure to settle before it searches, so neither side moves and
        # the rear camera stays dark. Do not request the lock.
        .binary_regex_replace(
            rb'\x03\x28\x6e\x90\x01\xd1\x01\x20\x6d\x90',
            b'\x03\x28\x6e\x90\x01\xd1\x00\x20\x6d\x90',
        ),

    'vendor/lib/libmmcamera_vstab_module.so': blob_fixup()
        .replace_needed('libgui.so', 'libgui_shim_vendor.so')
        .remove_needed('libandroid.so'),

    'vendor/lib/libmmcamera_ppeiscore.so': blob_fixup()
        .replace_needed('libgui.so', 'libgui_shim_vendor.so')
        .remove_needed('libandroid.so')
        .call(rename_ppeiscore_symbols)
        .add_needed('libcamera_graphicbuffer_shim.so')
        .binary_regex_replace(b'(_ZNK?7android13)GraphicBuffer', rb'\1SandersBuffer'),

    (
        'vendor/lib/libSonyDualPDLibrary.so',
        'vendor/lib/libSonyDualPDParam.so',
        'vendor/lib/libchromaflash.so',
        'vendor/lib/libmmcamera_hdr_gb_lib.so',
        'vendor/lib/liboptizoom.so',
        'vendor/lib/libseemore.so',
        'vendor/lib/libtrueportrait.so',
        'vendor/lib/libubifocus.so',
    ): blob_fixup()
        .replace_needed('libstdc++.so', 'libstdc++_vendor.so'),
}

module = ExtractUtilsModule(
    'potter',
    'motorola',
    blob_fixups=blob_fixups,
    lib_fixups=potter_lib_fixups,
    namespace_imports=namespace_imports,
)

if __name__ == '__main__':
    utils = ExtractUtils.device_with_common(
        module, 'msm8953-common', module.vendor
    )
    utils.run()
