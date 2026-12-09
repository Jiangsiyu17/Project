#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
根据参考 MGF 的 InChIKey 对目标 MGF 进行标记：

- 命中参考库：ANTITUMOR=TRUE
- 未命中：ANTITUMOR=FALSE

同时新增：
- COMPOUND_NAME = TITLE

并将两个字段插入到 IONMODE 后面。
"""

from pathlib import Path


# =========================
# 修改这里的文件路径
# =========================

# 待处理文件
target_pos = "/data2/jiangsiyu/project/antitumor_standards/MoNA/MoNA_pumhub/MoNA_positive_deduplicated.mgf"
target_neg = "/data2/jiangsiyu/project/antitumor_standards/MoNA/MoNA_pumhub/MoNA_negative_deduplicated.mgf"

# 参考文件
ref_pos = "/data2/jiangsiyu/project/antitumor_standards/MoNA/MoNA_antitumor/P_antitumor_MoNA.mgf"
ref_neg = "/data2/jiangsiyu/project/antitumor_standards/MoNA/MoNA_antitumor/N_antitumor_MoNA.mgf"

# 输出文件
output_pos = "/data2/jiangsiyu/project/antitumor_standards/MoNA/MoNA_pumhub/MoNA_target_positive_annotated.mgf"
output_neg = "/data2/jiangsiyu/project/antitumor_standards/MoNA/MoNA_pumhub/MoNA_target_negative_annotated.mgf"


# =========================
# 工具函数
# =========================

def parse_blocks(mgf_path):
    """按 BEGIN IONS / END IONS 拆分谱图块"""
    with open(mgf_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    blocks = []
    current = []
    inside = False

    for line in lines:
        if line.strip() == "BEGIN IONS":
            current = [line]
            inside = True
        elif line.strip() == "END IONS":
            current.append(line)
            blocks.append(current)
            current = []
            inside = False
        elif inside:
            current.append(line)

    return blocks


def get_field(block, field):
    """获取某个字段内容"""
    prefix = field.upper() + "="
    for line in block:
        if line.upper().startswith(prefix):
            return line.strip().split("=", 1)[1]
    return None


def get_inchikey14(block):
    """获取 InChIKey 前14位"""
    inchikey = get_field(block, "INCHIKEY")
    if inchikey:
        return inchikey[:14]
    return None


def collect_reference_inchikeys(ref_file):
    """收集参考库中的 InChIKey"""
    blocks = parse_blocks(ref_file)

    keys = set()
    for block in blocks:
        key = get_inchikey14(block)
        if key:
            keys.add(key)

    return keys


def annotate_block(block, ref_keys):
    """
    给单条谱图添加：
    - ANTITUMOR
    - COMPOUND_NAME

    插入在 IONMODE 后
    """
    title = get_field(block, "TITLE")
    inchikey = get_inchikey14(block)

    antitumor = "FALSE"
    if inchikey and inchikey in ref_keys:
        antitumor = "TRUE"

    new_block = []

    for line in block:
        stripped = line.strip()

        # 跳过旧字段（避免重复）
        if stripped.startswith("ANTITUMOR="):
            continue
        if stripped.startswith("COMPOUND_NAME="):
            continue

        new_block.append(line)

        # 插入到 IONMODE 后
        if stripped.upper().startswith("IONMODE="):
            new_block.append(f"ANTITUMOR={antitumor}\n")
            new_block.append(f"COMPOUND_NAME={title if title else ''}\n")

    return new_block


def process_file(target_file, ref_file, output_file):
    """处理一个 MGF 文件"""
    ref_keys = collect_reference_inchikeys(ref_file)
    blocks = parse_blocks(target_file)

    annotated = []

    total = 0
    matched = 0

    for block in blocks:
        total += 1

        key = get_inchikey14(block)
        if key and key in ref_keys:
            matched += 1

        annotated.extend(annotate_block(block, ref_keys))

    with open(output_file, "w", encoding="utf-8") as f:
        f.writelines(annotated)

    print(f"\n处理完成: {target_file}")
    print(f"参考文件: {ref_file}")
    print(f"总谱图数: {total}")
    print(f"匹配数: {matched}")
    print(f"输出文件: {output_file}")


# =========================
# 主程序
# =========================

if __name__ == "__main__":
    process_file(target_pos, ref_pos, output_pos)
    process_file(target_neg, ref_neg, output_neg)

    print("\n全部完成。")