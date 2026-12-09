#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import numpy as np

from ms_entropy import (
    clean_spectrum,
    calculate_entropy_similarity,
    FlashEntropySearch
)

from ms_entropy.file_io.mgf_file import read_one_spectrum

import ms_entropy

print(ms_entropy.__file__)
print(ms_entropy.__version__)

# =====================================================
# 输入文件
# =====================================================

mgf1 = "/data2/jiangsiyu/ATNP_Database/web/utils/text_result/specA.mgf"
mgf2 = "/data2/jiangsiyu/ATNP_Database/web/utils/text_result/specB.mgf"

# =====================================================
# 读取 MGF（官方方式）
# =====================================================

spec1 = list(read_one_spectrum(mgf1))[0]
spec2 = list(read_one_spectrum(mgf2))[0]

# =====================================================
# precursor mz
# =====================================================

def get_precursor_mz(spec):

    if "precursor_mz" in spec and spec["precursor_mz"] is not None:
        mz = spec["precursor_mz"]

        if isinstance(mz, (list, tuple)):
            return float(mz[0])

        return float(mz)

    if "pepmass" in spec and spec["pepmass"] is not None:
        mz = spec["pepmass"]

        if isinstance(mz, (list, tuple)):
            return float(mz[0])

        return float(mz)

    raise ValueError("Cannot find precursor m/z")

precursor_mz1 = get_precursor_mz(spec1)
precursor_mz2 = get_precursor_mz(spec2)

print("=" * 60)
print("Precursor")
print("=" * 60)

print("Spec1 precursor_mz:", precursor_mz1)
print("Spec2 precursor_mz:", precursor_mz2)

# =====================================================
# peaks
# =====================================================

peaks1 = np.asarray(spec1["peaks"], dtype=np.float32)
peaks2 = np.asarray(spec2["peaks"], dtype=np.float32)

print("\nOriginal peaks count")
print("spec1:", len(peaks1))
print("spec2:", len(peaks2))

# =====================================================
# clean spectrum
# =====================================================

peaks1_clean = clean_spectrum(
    peaks1,
    min_ms2_difference_in_da=0.02,
    noise_threshold=0.01,
    max_peak_num=100
)

peaks2_clean = clean_spectrum(
    peaks2,
    min_ms2_difference_in_da=0.02,
    noise_threshold=0.01,
    max_peak_num=100
)

print("\nClean peaks count")
print("spec1:", len(peaks1_clean))
print("spec2:", len(peaks2_clean))

print("\nclean1")
print(peaks1_clean)

print("\nclean2")
print(peaks2_clean)

# =====================================================
# 普通 entropy similarity
# =====================================================

score = calculate_entropy_similarity(
    peaks1_clean,
    peaks2_clean,
    ms2_tolerance_in_da=0.02,
    clean_spectra=False
)

# =====================================================
# FlashEntropySearch
# =====================================================

print("\n" + "=" * 60)
print("Build FlashEntropySearch Library")
print("=" * 60)

library_spectra = [
    {
        "id": "spec1",
        "precursor_mz": precursor_mz1,
        "peaks": peaks1_clean
    }
]

flash_search = FlashEntropySearch(
    max_ms2_tolerance_in_da=0.02
)

flash_search.build_index(
    library_spectra
)

# =====================================================
# Flash Identity Search
# =====================================================

print("\n" + "=" * 60)
print("Flash Identity Search")
print("=" * 60)

flash_result = flash_search.identity_search(
    precursor_mz=precursor_mz2,
    peaks=peaks2_clean,
    ms1_tolerance_in_da=0.01,
    ms2_tolerance_in_da=0.02
)

print("Raw flash result:")
print(flash_result)

flash_score = float(flash_result[0])

# =====================================================
# 输出结果
# =====================================================

print("\n" + "=" * 60)
print("Final Result")
print("=" * 60)

print(f"MGF1: {mgf1}")
print(f"MGF2: {mgf2}")

print("\nNormal entropy similarity")
print(f"Entropy similarity = {score:.6f}")

print("\nFlash entropy similarity")
print(f"Flash similarity   = {flash_score:.6f}")