#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 采用 clean 公式去除整体标品

import numpy as np
from pathlib import Path
from matchms.importing import load_from_mgf


# ========= 修改成你的文件 =========
input_files = [
    "/data2/jiangsiyu/project/antitumor_standards/ALL_standard_clean/N.mgf",
    "/data2/jiangsiyu/project/antitumor_standards/ALL_standard_clean/P.mgf",
]
# =================================


def calc_spectral_entropy(spectrum):
    """
    计算 spectral entropy 和 normalized entropy
    """
    if spectrum.peaks is None:
        return None, None

    intensities = np.asarray(spectrum.peaks.intensities, dtype=float)
    intensities = intensities[intensities > 0]

    if len(intensities) == 0:
        return None, None

    probs = intensities / np.sum(intensities)

    spectral_entropy = -np.sum(probs * np.log(probs))

    if len(probs) == 1:
        normalized_entropy = 0.0
    else:
        normalized_entropy = spectral_entropy / np.log(len(probs))

    return float(spectral_entropy), float(normalized_entropy)


def is_clean_spectrum(spectrum):
    """
    noisy:
        normalized entropy >= 0.8
        and spectral entropy >= 3.0

    clean:
        不满足 noisy 条件
    """
    spectral_entropy, normalized_entropy = calc_spectral_entropy(spectrum)

    if spectral_entropy is None:
        return False

    noisy = (
        normalized_entropy >= 0.8
        and spectral_entropy >= 3.0
    )

    return not noisy


def write_spectrum(handle, spectrum):
    """
    单条谱图写入 MGF
    """
    if spectrum.peaks is None:
        return

    mz = spectrum.peaks.mz
    intensities = spectrum.peaks.intensities

    if len(mz) == 0:
        return

    handle.write("BEGIN IONS\n")

    metadata = spectrum.metadata.copy()

    for key, value in metadata.items():
        if value is None:
            continue

        if isinstance(value, (list, tuple)):
            value = ",".join(map(str, value))

        handle.write(f"{key.upper()}={value}\n")

    for m, inten in zip(mz, intensities):
        handle.write(f"{float(m):.6f} {float(inten):.6f}\n")

    handle.write("END IONS\n\n")


def process_mgf(input_path):
    spectra = list(load_from_mgf(input_path))

    total = len(spectra)
    removed = 0
    kept = 0

    output_path = str(Path(input_path).with_suffix("")) + "_noisy_clean.mgf"

    with open(output_path, "w", encoding="utf-8") as f:
        for spec in spectra:
            if is_clean_spectrum(spec):
                write_spectrum(f, spec)
                kept += 1
            else:
                removed += 1

    print(f"\n文件: {input_path}")
    print(f"总谱图数: {total}")
    print(f"保留(clean): {kept}")
    print(f"去除(noisy): {removed}")
    print(f"输出文件: {output_path}")


if __name__ == "__main__":
    for f in input_files:
        process_mgf(f)