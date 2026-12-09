#!/usr/bin/env python3
import os

def add_ids_to_mgf(input_file, output_file):
    """
    给 MGF 文件中的每个谱图添加 ID 字段（从 1 开始）
    :param input_file: 输入的 MGF 文件路径
    :param output_file: 输出的 MGF 文件路径
    :return: 该文件中的谱图数量
    """
    with open(input_file, "r") as f:
        lines = f.readlines()

    new_lines = []
    spectrum_id = 1
    spectrum_count = 0

    for line in lines:
        if line.strip().upper() == "BEGIN IONS":
            new_lines.append(line)
            # 在 BEGIN IONS 后面加上 ID
            new_lines.append(f"ID={spectrum_id}\n")
            spectrum_id += 1
            spectrum_count += 1
        else:
            new_lines.append(line)

    with open(output_file, "w") as f:
        f.writelines(new_lines)

    return spectrum_count


if __name__ == "__main__":
    # 输入的两个 MGF 文件
    mgf1 = "/data2/jiangsiyu/project/antitumor_standards/4_N_fixed_cleaned.mgf"
    mgf2 = "/data2/jiangsiyu/project/antitumor_standards/4_P_fixed_cleaned.mgf"

    # 输出文件
    out1 = "/data2/jiangsiyu/project/antitumor_standards/5_N_fixed_cleaned.mgf"
    out2 = "/data2/jiangsiyu/project/antitumor_standards/5_P_fixed_cleaned.mgf"

    # 分别处理两个文件
    count1 = add_ids_to_mgf(mgf1, out1)
    count2 = add_ids_to_mgf(mgf2, out2)

    # 输出统计结果
    print(f"{mgf1} 谱图数量: {count1}")
    print(f"{mgf2} 谱图数量: {count2}")
