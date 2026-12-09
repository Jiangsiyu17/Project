#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from matchms.importing import load_from_mgf
import numpy as np


def get_inchikey(spectrum):
    """获取 InChIKey（取前14位）"""
    inchikey = spectrum.get("inchikey")
    if inchikey:
        return inchikey[:14]
    return None


def spectrum_total_intensity(spectrum):
    """计算谱图总离子强度"""
    if spectrum.peaks is None:
        return 0.0

    intensities = spectrum.peaks.intensities

    if intensities is None or len(intensities) == 0:
        return 0.0

    return float(np.sum(intensities))


def write_mgf(spectra, output_file):
    """手动写出 MGF"""
    with open(output_file, "w", encoding="utf-8") as f:
        for spec in spectra:
            f.write("BEGIN IONS\n")

            metadata = spec.metadata

            for key, value in metadata.items():
                if value is None:
                    continue

                key_upper = key.upper()

                if key.lower() == "pepmass":
                    if isinstance(value, (list, tuple)):
                        vals = [str(v) for v in value if v is not None]
                        if not vals:
                            continue
                        value = " ".join(vals)
                    else:
                        value = str(value)

                else:
                    if isinstance(value, (list, tuple)):
                        vals = [str(v) for v in value if v is not None]
                        if not vals:
                            continue
                        value = " ".join(vals)
                    else:
                        value = str(value)

                f.write(f"{key_upper}={value}\n")

            mz = spec.peaks.mz
            intensities = spec.peaks.intensities

            for m, inten in zip(mz, intensities):
                f.write(f"{m} {inten}\n")

            f.write("END IONS\n\n")


def deduplicate_mgf(input_mgf, output_mgf):

    best_spectra = {}
    total_count = 0
    skipped_no_inchikey = 0

    for spec in load_from_mgf(input_mgf):
        total_count += 1

        inchikey = get_inchikey(spec)

        if inchikey is None:
            skipped_no_inchikey += 1
            continue

        intensity = spectrum_total_intensity(spec)

        if inchikey not in best_spectra:
            best_spectra[inchikey] = spec
        else:
            old_intensity = spectrum_total_intensity(best_spectra[inchikey])

            if intensity > old_intensity:
                best_spectra[inchikey] = spec

    result = list(best_spectra.values())

    print(f"\n输入文件: {input_mgf}")
    print(f"读取谱图数量: {total_count}")
    print(f"缺少 InChIKey 跳过: {skipped_no_inchikey}")
    print(f"去重后谱图数量: {len(result)}")

    write_mgf(result, output_mgf)

    print(f"输出文件: {output_mgf}")


if __name__ == "__main__":

    mgf1 = "/data2/jiangsiyu/project/antitumor_standards/MoNA/MoNA_pumhub/MoNA_negative_filtered.mgf"
    mgf2 = "/data2/jiangsiyu/project/antitumor_standards/MoNA/MoNA_pumhub/MoNA_positive_filtered.mgf"

    deduplicate_mgf(
        mgf1,
        "/data2/jiangsiyu/project/antitumor_standards/MoNA/MoNA_pumhub/MoNA_negative_deduplicated.mgf"
    )

    deduplicate_mgf(
        mgf2,
        "/data2/jiangsiyu/project/antitumor_standards/MoNA/MoNA_pumhub/MoNA_positive_deduplicated.mgf"
    )