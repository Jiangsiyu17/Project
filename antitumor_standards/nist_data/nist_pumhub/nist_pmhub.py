#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import csv
from matchms.importing import load_from_mgf
from matchms.exporting import save_as_mgf


# ==========================
# 输入文件
# ==========================

csv_file = "/data2/jiangsiyu/project/antitumor_standards/nist_data/nist_pumhub/metabolite.csv"

mgf_file1 = "/data2/jiangsiyu/project/antitumor_standards/nist_data/references_spectrums_negative.mgf"
mgf_file2 = "/data2/jiangsiyu/project/antitumor_standards/nist_data/references_spectrums_positive.mgf"

out_mgf1 = "/data2/jiangsiyu/project/antitumor_standards/nist_data/nist_pumhub/nist_negative_filtered.mgf"
out_mgf2 = "/data2/jiangsiyu/project/antitumor_standards/nist_data/nist_pumhub/nist_positive_filtered.mgf"


# ==========================
# 读取 CSV 第三列 InChIKey
# ==========================

inchikey_set = set()

with open(csv_file, "r", encoding="utf-8") as f:
    reader = csv.reader(f)

    for row in reader:
        if len(row) < 3:
            continue

        key = row[2].strip()

        if key:
            inchikey_set.add(key[:14])


print("CSV中唯一InChIKey(前14位)数量:", len(inchikey_set))


# ==========================
# 过滤 MGF 函数
# ==========================

def filter_mgf(input_mgf, output_mgf):

    spectra = list(load_from_mgf(input_mgf))
    keep_spectra = []

    for spec in spectra:

        inchikey = spec.get("inchikey")

        if inchikey:
            if inchikey[:14] in inchikey_set:
                keep_spectra.append(spec)

    save_as_mgf(keep_spectra, output_mgf)

    print(f"{input_mgf}")
    print("总谱图数:", len(spectra))
    print("匹配保留:", len(keep_spectra))
    print("输出:", output_mgf)
    print()


# ==========================
# 运行
# ==========================

filter_mgf(mgf_file1, out_mgf1)
filter_mgf(mgf_file2, out_mgf2)