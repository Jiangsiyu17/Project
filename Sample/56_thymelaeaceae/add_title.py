#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os

# =========================
# 输入输出文件夹
# =========================
input_folder = "/data2/jiangsiyu/project/1_sample_20251127/56_thymelaeaceae/mgf"
output_folder = "/data2/jiangsiyu/project/1_sample_20251127/56_thymelaeaceae/mgf_new"

os.makedirs(output_folder, exist_ok=True)


def add_title_to_mgf(input_file, output_file):
    """在BEGIN IONS后添加TITLE字段"""
    
    file_name = os.path.basename(input_file)
    title_name = os.path.splitext(file_name)[0]

    with open(input_file, "r") as f_in, open(output_file, "w") as f_out:
        for line in f_in:
            f_out.write(line)

            if line.strip() == "BEGIN IONS":
                f_out.write(f"TITLE={title_name}\n")


# =========================
# 批量处理
# =========================
count = 0

for file in os.listdir(input_folder):
    if file.endswith(".mgf"):
        input_path = os.path.join(input_folder, file)
        output_path = os.path.join(output_folder, file)

        add_title_to_mgf(input_path, output_path)
        count += 1
        print(f"Processed: {file}")

print(f"\n完成！共处理 {count} 个 MGF 文件")