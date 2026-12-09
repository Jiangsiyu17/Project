#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from matchms.importing import load_from_mgf
from matchms.similarity import CosineGreedy
from matchms import Spectrum
from pyteomics import mgf

import numpy as np
import gc

# =========================================================
# 输入文件
# =========================================================
sample_mgf = "/data2/jiangsiyu/project/Sample/all_sample_score_0_1_0.7.mgf"

positive_std_mgf = "/data2/jiangsiyu/project/antitumor_standards/ALL_standard_clean/4_P_noisy_clean_deduplicated_antitumor_true.mgf"

negative_std_mgf = "/data2/jiangsiyu/project/antitumor_standards/ALL_standard_clean/4_N_noisy_clean_deduplicated_antitumor_true.mgf"

output_mgf = "/data2/jiangsiyu/project/Sample/yangqiong/output_filtered.mgf"

# =========================================================
# 参数
# =========================================================
COS_THRESHOLD = 0.5
TOLERANCE = 0.01

# =========================================================
# 读取标品库
# =========================================================
print("读取正离子标品库...")
positive_spectra = list(load_from_mgf(positive_std_mgf))

print("读取负离子标品库...")
negative_spectra = list(load_from_mgf(negative_std_mgf))

# =========================================================
# 建立 standard_id -> spectrum
# =========================================================
positive_dict = {}
negative_dict = {}

for spec in positive_spectra:

    sid = spec.get("standard_id")

    if sid is not None:
        positive_dict[str(sid)] = spec

for spec in negative_spectra:

    sid = spec.get("standard_id")

    if sid is not None:
        negative_dict[str(sid)] = spec

# 释放原始 list
del positive_spectra
del negative_spectra

gc.collect()

print(f"正离子标品数: {len(positive_dict)}")
print(f"负离子标品数: {len(negative_dict)}")

# =========================================================
# Cosine
# =========================================================
similarity = CosineGreedy(tolerance=TOLERANCE)

# =========================================================
# 手动读取 MGF
# =========================================================
def read_mgf_manual(mgf_file):

    spectrum = None
    peaks_mz = []
    peaks_intensity = []

    with open(mgf_file, "r", encoding="utf-8", errors="ignore") as f:

        for line in f:

            line = line.strip()

            if not line:
                continue

            # =================================================
            # BEGIN IONS
            # =================================================
            if line == "BEGIN IONS":

                spectrum = {}

                peaks_mz = []
                peaks_intensity = []

            # =================================================
            # END IONS
            # =================================================
            elif line == "END IONS":

                if spectrum is not None:

                    spectrum["m/z array"] = np.array(
                        peaks_mz,
                        dtype=np.float64
                    )

                    spectrum["intensity array"] = np.array(
                        peaks_intensity,
                        dtype=np.float64
                    )

                    yield spectrum

            # =================================================
            # metadata
            # =================================================
            elif "=" in line:

                key, value = line.split("=", 1)

                spectrum[key.lower()] = value

            # =================================================
            # peaks
            # =================================================
            else:

                parts = line.split()

                if len(parts) == 2:

                    try:

                        mz = float(parts[0])
                        intensity = float(parts[1])

                        peaks_mz.append(mz)
                        peaks_intensity.append(intensity)

                    except:
                        pass

# =========================================================
# 开始处理
# =========================================================
total_count = 0
missing_count = 0
kept_count = 0
failed_count = 0

debug_print_count = 0

print("开始处理样品谱图...")

# =========================================================
# 直接边处理边写
# =========================================================
with open(output_mgf, "w") as out:

    for spectrum in read_mgf_manual(sample_mgf):

        total_count += 1

        # =====================================================
        # matched_spectrum_id
        # =====================================================
        matched_id = spectrum.get("matched_spectrum_id")

        if matched_id is None:

            missing_count += 1
            continue

        # =====================================================
        # ionmode
        # =====================================================
        ionmode = spectrum.get("ionmode", "").lower()

        # =====================================================
        # 根据 ionmode 选择标品库
        # =====================================================
        if ionmode == "positive":

            ref_spec = positive_dict.get(str(matched_id))

        elif ionmode == "negative":

            ref_spec = negative_dict.get(str(matched_id))

        else:

            ref_spec = None

        # =====================================================
        # 找不到对应标品
        # =====================================================
        if ref_spec is None:

            if debug_print_count < 20:

                print(
                    f"未匹配到标品: "
                    f"matched_spectrum_id={matched_id}, "
                    f"IONMODE={ionmode}"
                )

                debug_print_count += 1

            missing_count += 1
            continue

        # =====================================================
        # 获取峰
        # =====================================================
        mz = spectrum["m/z array"]
        intensities = spectrum["intensity array"]

        # =====================================================
        # 空谱图跳过
        # =====================================================
        if len(mz) == 0:

            failed_count += 1
            continue

        # =====================================================
        # 限制峰数量（极大降低内存与计算量）
        # 仅保留最强100个峰
        # =====================================================
        if len(intensities) > 100:

            idx = np.argsort(intensities)[-100:]

            mz = mz[idx]
            intensities = intensities[idx]

        # =====================================================
        # 构建 query spectrum
        # =====================================================
        try:

            query_spec = Spectrum(
                mz=np.asarray(mz, dtype=np.float64),
                intensities=np.asarray(intensities, dtype=np.float64),
                metadata=spectrum
            )

        except Exception as e:

            failed_count += 1

            if failed_count < 20:
                print("构建 Spectrum 失败:")
                print(e)

            continue

        # =====================================================
        # 计算 Cos
        # =====================================================
        try:

            score = similarity.pair(query_spec, ref_spec)

            cos_score = score["score"]

            if cos_score is None:
                cos_score = 0.0

        except:

            cos_score = 0.0

        spectrum["cos_score"] = round(float(cos_score), 6)

        # =====================================================
        # 保留
        # =====================================================
        if cos_score > COS_THRESHOLD:

            params = {}

            for k, v in spectrum.items():

                if k not in ["m/z array", "intensity array"]:

                    params[k] = v

            # =================================================
            # 直接写出，不存入 list
            # =================================================
            mgf.write([{
                "params": params,
                "m/z array": mz,
                "intensity array": intensities
            }], output=out)

            kept_count += 1

        # =====================================================
        # 每1000个释放一次内存
        # =====================================================
        if total_count % 1000 == 0:

            gc.collect()

            print(
                f"已处理: {total_count} | "
                f"保留: {kept_count} | "
                f"未找到标品: {missing_count}"
            )

# =========================================================
# 完成
# =========================================================
print("\n处理完成！")

print(f"总谱图数: {total_count}")
print(f"未找到对应标品: {missing_count}")
print(f"失败谱图: {failed_count}")
print(f"最终保留: {kept_count}")

print("\n输出文件:")
print(output_mgf)