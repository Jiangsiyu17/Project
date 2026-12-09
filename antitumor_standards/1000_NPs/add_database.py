#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from pathlib import Path


# ====== 这里填你的两个 MGF 文件路径 ======
mgf_files = [
    "/data2/jiangsiyu/project/antitumor_standards/1000_NPs/NEG/3_1000_N_spectra_renamed_tagged.mgf",
    "/data2/jiangsiyu/project/antitumor_standards/1000_NPs/POS/3_1000_P_spectra_renamed_tagged.mgf",
]


def add_database_field(input_file):
    input_path = Path(input_file)
    output_path = input_path.with_name(input_path.stem + "_add_database.mgf")

    with open(input_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    new_lines = []
    i = 0

    while i < len(lines):
        line = lines[i]
        new_lines.append(line)

        # 在 SMILES 字段下面插入 DATABASE=ATNP
        if line.startswith("SMILES="):
            # 防止重复添加
            if i + 1 < len(lines) and lines[i + 1].startswith("DATABASE="):
                pass
            else:
                new_lines.append("DATABASE=ATNP\n")

        i += 1

    with open(output_path, "w", encoding="utf-8") as f:
        f.writelines(new_lines)

    print(f"已输出: {output_path}")


if __name__ == "__main__":
    for mgf_file in mgf_files:
        add_database_field(mgf_file)