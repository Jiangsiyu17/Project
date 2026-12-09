#!/usr/bin/env python3
# -*- coding: utf-8 -*-

def read_mgf_as_blocks(file_path):
    """
    读取MGF，按谱图分块
    """
    with open(file_path, 'r') as f:
        content = f.read()

    blocks = content.split("BEGIN IONS")
    spectra = []

    for block in blocks:
        block = block.strip()
        if not block:
            continue
        spectra.append("BEGIN IONS\n" + block)

    return spectra


def extract_peak_lines(spectrum_block):
    """
    提取碎片峰（核心匹配依据）
    """
    lines = spectrum_block.splitlines()

    peak_lines = []
    for line in lines:
        line = line.strip()

        # 跳过metadata
        if "=" in line:
            continue
        if line in ["BEGIN IONS", "END IONS"]:
            continue
        if not line:
            continue

        # 标准化（去多余空格）
        parts = line.split()
        if len(parts) >= 2:
            mz = parts[0]
            intensity = parts[1]
            peak_lines.append(f"{mz} {intensity}")

    return tuple(peak_lines)


def filter_mgf(id_file, noid_file, output_file):

    # ===== 读取 =====
    noid_blocks = read_mgf_as_blocks(noid_file)
    id_blocks = read_mgf_as_blocks(id_file)

    print(f"\nnoid 文件谱图数: {len(noid_blocks)}")
    print(f"id 文件谱图数: {len(id_blocks)}")

    # ===== 建立 noid 索引 =====
    noid_peak_set = set()

    for block in noid_blocks:
        peaks = extract_peak_lines(block)
        noid_peak_set.add(peaks)

    # ===== 筛选 =====
    filtered_blocks = []

    for block in id_blocks:
        peaks = extract_peak_lines(block)

        if peaks in noid_peak_set:
            filtered_blocks.append(block)

    print(f"筛选后谱图数: {len(filtered_blocks)}")

    # ===== 写入（逐条写，绝对不会丢）=====
    with open(output_file, "w") as f:
        for block in filtered_blocks:
            f.write(block.strip() + "\n\n")


# ===== 路径 =====
mgf_noid_pos = "/data2/jiangsiyu/project/antitumor_standards/standard/3_P_with_inchikey_drop_unknown_deduplicated_add_title.mgf"
mgf_id_pos   = "/data2/jiangsiyu/project/antitumor_standards/standard/4_P_with_inchikey_title_id.mgf"
output_pos   = "/data2/jiangsiyu/project/antitumor_standards/standard/5_P_filtered_id.mgf"

mgf_noid_neg = "/data2/jiangsiyu/project/antitumor_standards/standard/3_N_with_inchikey_drop_unknown_deduplicated_add_title.mgf"
mgf_id_neg   = "/data2/jiangsiyu/project/antitumor_standards/standard/4_N_with_inchikey_title_id.mgf"
output_neg   = "/data2/jiangsiyu/project/antitumor_standards/standard/5_N_filtered_id.mgf"


# ===== 执行 =====
filter_mgf(mgf_id_pos, mgf_noid_pos, output_pos)
filter_mgf(mgf_id_neg, mgf_noid_neg, output_neg)