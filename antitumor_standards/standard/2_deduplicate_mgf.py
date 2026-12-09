#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from matchms.importing import load_from_mgf
import numpy as np
import os


def get_inchikey(spectrum):
    """获取InChIKey（取前14位）"""
    inchikey = spectrum.get("inchikey")
    if inchikey:
        return inchikey[:14]
    return None


def spectrum_total_intensity(spectrum):
    """计算谱图总离子强度"""
    if spectrum.peaks is None:
        return 0
    return float(np.sum(spectrum.peaks.intensities))


def write_mgf(spectra, output_file):
    """手动写 MGF（稳定版）"""

    count = 0

    with open(output_file, "w") as f:
        for spec in spectra:

            if spec.peaks is None:
                continue

            f.write("BEGIN IONS\n")

            # ===== 写 metadata =====
            for k, v in spec.metadata.items():
                if v is None:
                    continue
                f.write(f"{k.upper()}={v}\n")

            # ===== 写 peaks =====
            mzs = spec.peaks.mz
            intensities = spec.peaks.intensities

            for mz, inten in zip(mzs, intensities):
                f.write(f"{mz} {inten}\n")

            f.write("END IONS\n\n")

            count += 1

    print(f"实际写入谱图数量: {count}")


def deduplicate_mgf(input_mgf, output_mgf):

    spectra = list(load_from_mgf(input_mgf))
    print(f"读取谱图数量: {len(spectra)}")

    best_spectra = {}

    for spec in spectra:

        inchikey = get_inchikey(spec)

        if inchikey is None:
            continue

        intensity = spectrum_total_intensity(spec)

        if inchikey not in best_spectra:
            best_spectra[inchikey] = spec
        else:
            old_intensity = spectrum_total_intensity(best_spectra[inchikey])

            if intensity > old_intensity:
                best_spectra[inchikey] = spec

    result = list(best_spectra.values())

    print(f"去重后谱图数量: {len(result)}")

    # ===== 关键修复：确保是 list =====
    result = list(result)

    # ===== 写文件（稳定版）=====
    write_mgf(result, output_mgf)

    # ===== 校验写入 =====
    if os.path.exists(output_mgf):
        size = os.path.getsize(output_mgf)
        print(f"输出文件: {output_mgf}")
        print(f"文件大小: {size} bytes")
    else:
        print("❌ 文件写入失败！")


if __name__ == "__main__":

    mgf1 = "/data2/jiangsiyu/project/antitumor_standards/standard/1_N_with_inchikey_drop_unknown.mgf"
    mgf2 = "/data2/jiangsiyu/project/antitumor_standards/standard/1_P_with_inchikey_drop_unknown.mgf"

    deduplicate_mgf(
        mgf1,
        "/data2/jiangsiyu/project/antitumor_standards/standard/2_N_with_inchikey_drop_unknown_deduplicated.mgf"
    )

    deduplicate_mgf(
        mgf2,
        "/data2/jiangsiyu/project/antitumor_standards/standard/2_P_with_inchikey_drop_unknown_deduplicated.mgf"
    )