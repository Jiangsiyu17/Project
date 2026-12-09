#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import csv
from matchms.importing import load_from_mgf


# ==========================
# 输入文件
# ==========================

csv_file = "/data2/jiangsiyu/project/antitumor_standards/nist_data/nist_pumhub/metabolite.csv"

mgf_file1 = "/data2/jiangsiyu/project/antitumor_standards/MoNA/MoNA-export-LC-MS_Spectra_negative.mgf"
mgf_file2 = "/data2/jiangsiyu/project/antitumor_standards/MoNA/MoNA-export-LC-MS_Spectra_positive.mgf"

out_mgf1 = "/data2/jiangsiyu/project/antitumor_standards/MoNA/MoNA_pumhub/MoNA_negative_filtered.mgf"
out_mgf2 = "/data2/jiangsiyu/project/antitumor_standards/MoNA/MoNA_pumhub/MoNA_positive_filtered.mgf"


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

print("CSV中唯一 InChIKey（前14位）数量:", len(inchikey_set))


# ==========================
# 手动写出 MGF
# ==========================

def write_mgf(spectra, output_file):
    with open(output_file, "w", encoding="utf-8") as f:
        for spec in spectra:
            f.write("BEGIN IONS\n")

            metadata = spec.metadata

            for key, value in metadata.items():
                if value is None:
                    continue

                key_upper = key.upper()

                # 专门处理 PEPMASS
                if key_lower := key.lower() == "pepmass":
                    if isinstance(value, (list, tuple)):
                        vals = [str(v) for v in value if v is not None]
                        if len(vals) == 0:
                            continue
                        value = " ".join(vals)
                    else:
                        value = str(value)

                else:
                    if isinstance(value, (list, tuple)):
                        value = " ".join(str(v) for v in value if v is not None)

                f.write(f"{key_upper}={value}\n")

            mz = spec.peaks.mz
            intensities = spec.peaks.intensities

            for m, inten in zip(mz, intensities):
                f.write(f"{m} {inten}\n")

            f.write("END IONS\n\n")


# ==========================
# 过滤 MGF
# ==========================

def filter_mgf(input_mgf, output_mgf):

    spectra = list(load_from_mgf(input_mgf))
    keep_spectra = []

    for spec in spectra:
        inchikey = spec.get("inchikey")

        if inchikey and inchikey[:14] in inchikey_set:
            keep_spectra.append(spec)

    print(f"{input_mgf}")
    print("总谱图数:", len(spectra))
    print("匹配保留:", len(keep_spectra))

    if keep_spectra:
        write_mgf(keep_spectra, output_mgf)
        print("输出:", output_mgf)
    else:
        print("没有匹配谱图，不写出文件。")

    print()


# ==========================
# 运行
# ==========================

filter_mgf(mgf_file1, out_mgf1)
filter_mgf(mgf_file2, out_mgf2)