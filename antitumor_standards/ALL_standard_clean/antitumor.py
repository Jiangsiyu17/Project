#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
从两个 MGF 文件中筛选 ANTITUMOR=TRUE 的谱图，
分别输出为新的 MGF 文件。

支持：
ANTITUMOR=TRUE
ANTITUMOR=True
ANTITUMOR=true

自动忽略大小写。
"""

# =========================================================
# 输入文件
# =========================================================
mgf_file1 = "/data2/jiangsiyu/project/antitumor_standards/ALL_standard_clean/4_N_noisy_clean_deduplicated.mgf"
mgf_file2 = "/data2/jiangsiyu/project/antitumor_standards/ALL_standard_clean/4_P_noisy_clean_deduplicated.mgf"

# =========================================================
# 输出文件
# =========================================================
output_file1 = "/data2/jiangsiyu/project/antitumor_standards/ALL_standard_clean/4_N_noisy_clean_deduplicated_antitumor_true.mgf"
output_file2 = "/data2/jiangsiyu/project/antitumor_standards/ALL_standard_clean/4_P_noisy_clean_deduplicated_antitumor_true.mgf"


def filter_antitumor_true(input_file, output_file):
    """
    筛选 ANTITUMOR=TRUE 的谱图
    """

    kept = 0
    total = 0

    with open(input_file, "r", encoding="utf-8", errors="ignore") as f:
        lines = f.readlines()

    spectra = []
    current_block = []
    in_block = False

    # =====================================================
    # 读取谱图块
    # =====================================================
    for line in lines:

        if line.startswith("BEGIN IONS"):
            current_block = [line]
            in_block = True

        elif line.startswith("END IONS"):
            current_block.append(line)
            spectra.append(current_block)
            in_block = False

        elif in_block:
            current_block.append(line)

    # =====================================================
    # 写出 TRUE 谱图
    # =====================================================
    with open(output_file, "w", encoding="utf-8") as out:

        for spec in spectra:

            total += 1

            keep = False

            for line in spec:

                line_clean = line.strip().upper()

                if line_clean == "ANTITUMOR=TRUE":
                    keep = True
                    break

            if keep:
                kept += 1
                out.writelines(spec)

    print(f"\n处理文件: {input_file}")
    print(f"总谱图数: {total}")
    print(f"保留 TRUE 谱图: {kept}")
    print(f"输出文件: {output_file}")


# =========================================================
# 执行
# =========================================================
filter_antitumor_true(mgf_file1, output_file1)
filter_antitumor_true(mgf_file2, output_file2)

print("\n处理完成！")