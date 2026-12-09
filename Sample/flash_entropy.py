#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sys
import numpy as np

# =====================================================
# 使用本地 MSEntropy 源码
# =====================================================

MSE_PATH = "/data2/jiangsiyu/MSEntropy"

if MSE_PATH not in sys.path:
    sys.path.insert(0, MSE_PATH)

# =====================================================
# import
# =====================================================

import ms_entropy

from matchms.importing import load_from_mgf

from ms_entropy.entropy_search.flash_entropy_search import (
    FlashEntropySearch
)

# =====================================================
# 查看实际加载路径
# =====================================================

print(ms_entropy.__file__)
print(ms_entropy.__version__)

# =====================================================
# 输入文件
# =====================================================

mgf1 = "/data2/jiangsiyu/ATNP_Database/web/utils/text_result/specA.mgf"
mgf2 = "/data2/jiangsiyu/ATNP_Database/web/utils/text_result/specB.mgf"

# =====================================================
# 参数
# =====================================================

MS1_TOL = 0.01
MS2_TOL = 0.02

# =====================================================
# 读取 MGF
# =====================================================

spec1 = list(load_from_mgf(mgf1))[0]
spec2 = list(load_from_mgf(mgf2))[0]

# =====================================================
# 打印 metadata
# =====================================================

print("\n")
print("=" * 60)
print("SPEC1 METADATA")
print("=" * 60)
print(spec1.metadata)

print("\n")
print("=" * 60)
print("SPEC2 METADATA")
print("=" * 60)
print(spec2.metadata)

# =====================================================
# 提取 precursor mz
# 兼容:
# - precursor_mz
# - pepmass
# - (mz, intensity)
# =====================================================

def get_precursor_mz(spec):

    # 优先读取 precursor_mz
    precursor = spec.get("precursor_mz")

    if precursor is not None:
        return float(precursor)

    # fallback -> pepmass
    pepmass = spec.get("pepmass")

    if pepmass is not None:

        # pepmass 可能是:
        # (mz, intensity)

        if isinstance(pepmass, (tuple, list)):
            return float(pepmass[0])

        return float(pepmass)

    # 查看是否有其它字段
    print("\nAvailable metadata keys:")
    print(spec.metadata.keys())

    raise ValueError("No precursor m/z found")

# =====================================================
# 获取 precursor mz
# =====================================================

precursor1 = get_precursor_mz(spec1)
precursor2 = get_precursor_mz(spec2)

print("\n")
print("=" * 60)
print("Precursor Information")
print("=" * 60)
print("Query precursor_mz  :", precursor1)
print("Library precursor_mz:", precursor2)

# =====================================================
# 提取 peaks
# FlashEntropySearch 要求:
# ndarray([[mz, intensity], ...], dtype=float32)
# =====================================================

peaks1 = np.array(
    list(zip(
        spec1.peaks.mz,
        spec1.peaks.intensities
    )),
    dtype=np.float32
)

peaks2 = np.array(
    list(zip(
        spec2.peaks.mz,
        spec2.peaks.intensities
    )),
    dtype=np.float32
)

print("\n")
print("=" * 60)
print("Peak Information")
print("=" * 60)
print("spec1 peak number:", len(peaks1))
print("spec2 peak number:", len(peaks2))

# =====================================================
# 构建库谱
# =====================================================

library_spectra = [
    {
        "id": "spec2",
        "name": "spec2",
        "precursor_mz": precursor2,
        "peaks": peaks2
    }
]

# =====================================================
# 创建 searcher
# =====================================================

searcher = FlashEntropySearch(
    max_ms2_tolerance_in_da=MS2_TOL
)

# =====================================================
# 建立索引
# =====================================================

print("\n")
print("=" * 60)
print("Building Index")
print("=" * 60)

searcher.build_index(library_spectra)

print("Index build finished")

# =====================================================
# identity search
# =====================================================

print("\n")
print("=" * 60)
print("Running Identity Search")
print("=" * 60)

result = searcher.search(
    precursor_mz=precursor1,
    peaks=peaks1,
    ms1_tolerance_in_da=MS1_TOL,
    ms2_tolerance_in_da=MS2_TOL,
    method="identity",
    target="cpu"
)

# =====================================================
# 输出结果
# =====================================================

print("\n")
print("=" * 60)
print("Identity Search Result")
print("=" * 60)

identity_array = result.get("identity_search")

if identity_array is None:
    print("No identity_search result")
    sys.exit()

top_matches = searcher.get_topn_matches(
    identity_array,
    topn=10,
    min_similarity=0.0
)

if len(top_matches) == 0:
    print("No matched spectra")
    sys.exit()

for i, item in enumerate(top_matches, start=1):

    score = item.get("entropy_similarity", 0.0)

    print(f"Rank {i}")
    print(f"ID    : {item.get('id')}")
    print(f"Name  : {item.get('name')}")
    print(f"Score : {score:.6f}")
    print("-" * 60)