#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from matchms.importing import load_from_mgf
from matchms.exporting import save_as_mgf
import numpy as np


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
    return np.sum(spectrum.peaks.intensities)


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

    save_as_mgf(result, output_mgf)

    print(f"输出文件: {output_mgf}")


if __name__ == "__main__":

    mgf1 = "/data2/jiangsiyu/project/antitumor_standards/nist_data/nist_pumhub/nist_negative_filtered.mgf"
    mgf2 = "/data2/jiangsiyu/project/antitumor_standards/nist_data/nist_pumhub/nist_positive_filtered.mgf"

    deduplicate_mgf(mgf1, "/data2/jiangsiyu/project/antitumor_standards/nist_data/nist_pumhub/nist_negative_deduplicated.mgf")
    deduplicate_mgf(mgf2, "/data2/jiangsiyu/project/antitumor_standards/nist_data/nist_pumhub/nist_positive_deduplicated.mgf")