#!/usr/bin/env python3
# -*- coding: utf-8 -*-

input_mgf = "/data2/jiangsiyu/project/Sample/20260529_sample_new/all_sample_score_0.7_new.mgf"
output_mgf = "/data2/jiangsiyu/project/Sample/20260529_sample_new/all_sample_score_0.7_new_clean.mgf"

def should_remove(block_lines):
    """
    判断一个谱图 block 是否需要删除
    """
    flags = {
        "Chinese_name": False,
        "Latin_name": False,
        "Tissue": False
    }

    for line in block_lines:
        line = line.strip()
        if line == "Chinese_name=nan":
            flags["Chinese_name"] = True
        elif line == "Latin_name=nan":
            flags["Latin_name"] = True
        elif line == "Tissue=nan":
            flags["Tissue"] = True

    return all(flags.values())


with open(input_mgf, "r") as fin, open(output_mgf, "w") as fout:
    block = []
    in_block = False
    removed_count = 0
    kept_count = 0

    for line in fin:
        if line.strip() == "BEGIN IONS":
            block = [line]
            in_block = True
        elif line.strip() == "END IONS" and in_block:
            block.append(line)
            in_block = False

            if should_remove(block):
                removed_count += 1
            else:
                fout.writelines(block)
                kept_count += 1

            block = []
        elif in_block:
            block.append(line)
        else:
            # 非谱图内容（如文件头部注释）
            fout.write(line)

print(f"删除谱图数: {removed_count}")
print(f"保留谱图数: {kept_count}")
print(f"输出文件: {output_mgf}")
