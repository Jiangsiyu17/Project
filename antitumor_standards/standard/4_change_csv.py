# 将所有的标品化合物的mgf文件转为csv文件，是包含抗肿瘤和不抗肿瘤的所有化合物

#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import pandas as pd
from matchms.importing import load_from_mgf


def mgf_to_dataframe(mgf_file):
    """
    将 MGF 转为 DataFrame（不包含 peaks）
    """
    records = []

    for spec in load_from_mgf(mgf_file):
        record = {}

        # 提取所有 metadata（不包括 peaks）
        for key in spec.metadata:
            record[key] = spec.get(key)

        # 处理 InChIKey（取前14位用于去重）
        inchikey = spec.get("inchikey")
        if inchikey:
            record["inchikey14"] = inchikey[:14]
        else:
            record["inchikey14"] = None

        records.append(record)

    df = pd.DataFrame(records)
    return df


def main():
    # ===== 输入文件 =====
    mgf1 = "/data2/jiangsiyu/project/antitumor_standards/standard/5_N_all_antitumor_id.mgf"
    mgf2 = "/data2/jiangsiyu/project/antitumor_standards/standard/5_P_all_antitumor_id.mgf"

    # ===== 输出文件 =====
    csv1 = "/data2/jiangsiyu/project/antitumor_standards/standard/5_N_all_antitumor_id.csv"
    csv2 = "/data2/jiangsiyu/project/antitumor_standards/standard/5_P_all_antitumor_id.csv"
    merged_csv = "/data2/jiangsiyu/project/antitumor_standards/standard/5_merged_deduplicated.csv"

    # ===== 1. 单独转换 =====
    df1 = mgf_to_dataframe(mgf1)
    df2 = mgf_to_dataframe(mgf2)

    df1.to_csv(csv1, index=False)
    df2.to_csv(csv2, index=False)

    print(f"{mgf1} → {csv1} ({len(df1)} 条)")
    print(f"{mgf2} → {csv2} ({len(df2)} 条)")

    # ===== 2. 合并 =====
    merged_df = pd.concat([df1, df2], ignore_index=True)

    print(f"合并前总数: {len(merged_df)}")

    # ===== 3. 按 inchikey14 去重 =====
    merged_df = merged_df.drop_duplicates(subset=["inchikey14"])

    print(f"去重后总数: {len(merged_df)}")

    # ===== 4. 保存 =====
    merged_df.to_csv(merged_csv, index=False)

    print(f"合并文件已保存: {merged_csv}")


if __name__ == "__main__":
    main()