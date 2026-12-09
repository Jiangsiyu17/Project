#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import pandas as pd
from pathlib import Path

# =========================================================
# 输入文件
# =========================================================

excel_file = "/data2/jiangsiyu/project/antitumor_standards/ALL_standard_clean/抗肿瘤天然产物筛选结果.xlsx"

mgf_files = [
    "/data2/jiangsiyu/project/antitumor_standards/ALL_standard_clean/N_noisy_clean_deduplicated.mgf",
    "/data2/jiangsiyu/project/antitumor_standards/ALL_standard_clean/P_noisy_clean_deduplicated.mgf"
]

# =========================================================
# 读取 Excel 中 Product Name
# =========================================================

df = pd.read_excel(excel_file)

product_names = set(
    df["Product Name"]
    .dropna()
    .astype(str)
    .str.strip()
    .str.lower()
)

print(f"Excel 中疑似非天然产物数量: {len(product_names)}")

# =========================================================
# 处理单个 MGF
# =========================================================

def filter_mgf(mgf_file):

    with open(mgf_file, "r", encoding="utf-8", errors="ignore") as f:
        lines = f.readlines()

    filtered_blocks = []

    current_block = []
    inside_block = False

    total_spectra = 0
    removed_spectra = 0

    for line in lines:

        line_strip = line.strip()

        # 开始谱图
        if line_strip == "BEGIN IONS":
            inside_block = True
            current_block = [line]
            continue

        # 谱图内部
        if inside_block:
            current_block.append(line)

            # 结束谱图
            if line_strip == "END IONS":

                total_spectra += 1

                compound_name = None

                # 提取 COMPOUND_NAME
                for block_line in current_block:
                    if block_line.startswith("COMPOUND_NAME="):
                        compound_name = (
                            block_line
                            .split("=", 1)[1]
                            .strip()
                            .lower()
                        )
                        break

                # 判断是否需要删除
                if compound_name in product_names:
                    removed_spectra += 1
                else:
                    filtered_blocks.extend(current_block)

                inside_block = False
                current_block = []

            continue

        # 非谱图部分保留
        filtered_blocks.append(line)

    # =====================================================
    # 输出新文件
    # =====================================================

    output_file = (
        Path(mgf_file).stem +
        "_filtered.mgf"
    )

    with open(output_file, "w", encoding="utf-8") as f:
        f.writelines(filtered_blocks)

    # =====================================================
    # 统计
    # =====================================================

    kept_spectra = total_spectra - removed_spectra

    print("\n====================================")
    print(f"文件: {mgf_file}")
    print(f"总谱图数: {total_spectra}")
    print(f"删除谱图数: {removed_spectra}")
    print(f"保留谱图数: {kept_spectra}")
    print(f"输出文件: {output_file}")

    return removed_spectra


# =========================================================
# 主程序
# =========================================================

total_removed = 0

for mgf in mgf_files:
    total_removed += filter_mgf(mgf)

print("\n====================================")
print(f"总共删除谱图数: {total_removed}")