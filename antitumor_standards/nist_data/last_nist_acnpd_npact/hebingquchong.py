#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#合并npact和acnpd的匹配结果，去重后输出

from matchms.importing import load_from_mgf

# ======================
# 输入文件
# ======================

pos_files = [
    "/data2/jiangsiyu/project/antitumor_standards/nist_data/nist_pmhub_acnpd/P_acnpd_nist_pmhub.mgf",
    "/data2/jiangsiyu/project/antitumor_standards/nist_data/nist_pmhub_npact/P_npact_nist_pmhub.mgf"
]

neg_files = [
    "/data2/jiangsiyu/project/antitumor_standards/nist_data/nist_pmhub_acnpd/N_acnpd_nist_pmhub.mgf",
    "/data2/jiangsiyu/project/antitumor_standards/nist_data/nist_pmhub_npact/N_npact_nist_pmhub.mgf"
]

# ======================
# 输出文件
# ======================

pos_output = "/data2/jiangsiyu/project/antitumor_standards/nist_data/nist_acnpd_npact/P_antitumor_nist.mgf"
neg_output = "/data2/jiangsiyu/project/antitumor_standards/nist_data/nist_acnpd_npact/N_antitumor_nist.mgf"


# ======================
# 写 mgf 函数
# ======================

def write_mgf(spectra, outfile):

    with open(outfile, "w") as f:

        for spec in spectra:

            f.write("BEGIN IONS\n")

            for k, v in spec.metadata.items():
                f.write(f"{k.upper()}={v}\n")

            mz = spec.peaks.mz
            intensity = spec.peaks.intensities

            for m, i in zip(mz, intensity):
                f.write(f"{m} {i}\n")

            f.write("END IONS\n\n")


# ======================
# 合并并去重函数
# ======================

def merge_and_dedup(files):

    spectra_all = []

    for file in files:

        print("读取:", file)

        spectra = list(load_from_mgf(file))

        print("谱图数量:", len(spectra))

        spectra_all.extend(spectra)

    print("合并后总谱图:", len(spectra_all))


    # ======================
    # 去重
    # ======================

    unique = {}
    
    for spec in spectra_all:

        inchikey = spec.get("inchikey")

        if inchikey is None:
            continue

        key14 = inchikey[:14]

        if key14 not in unique:
            unique[key14] = spec


    dedup_spectra = list(unique.values())

    print("去重后谱图:", len(dedup_spectra))

    return dedup_spectra


# ======================
# 处理正离子
# ======================

print("\n===== 处理正离子 =====")

pos_spectra = merge_and_dedup(pos_files)

write_mgf(pos_spectra, pos_output)

print("正离子输出:", pos_output)


# ======================
# 处理负离子
# ======================

print("\n===== 处理负离子 =====")

neg_spectra = merge_and_dedup(neg_files)

write_mgf(neg_spectra, neg_output)

print("负离子输出:", neg_output)


print("\n全部完成")