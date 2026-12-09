#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from pathlib import Path


# ====== 正负离子 MGF 文件 ======
mgf_files = [
    (
        "/data2/jiangsiyu/project/antitumor_standards/611_matabolites/2_611_all_P_output_tagged.mgf",
        "positive",
    ),
    (
        "/data2/jiangsiyu/project/antitumor_standards/611_matabolites/2_611_all_N_output_tagged.mgf",
        "negative",
    ),
]


def process_mgf(input_file, ionmode):
    input_path = Path(input_file)
    output_path = input_path.with_name(input_path.stem + "_add_fields.mgf")

    with open(input_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    new_lines = []
    block = []
    inside_block = False

    for line in lines:
        if line.startswith("BEGIN IONS"):
            inside_block = True
            block = [line]
            continue

        if inside_block:
            if line.startswith("END IONS"):
                has_database = any(x.startswith("DATABASE=") for x in block)
                has_smiles = any(x.startswith("SMILES=") for x in block)

                processed_block = []

                for item in block:
                    if item.startswith("IONMODE="):
                        continue

                    processed_block.append(item)

                    if item.startswith("SMILES="):
                        processed_block.append(f"IONMODE={ionmode}\n")

                        if not has_database:
                            processed_block.append("DATABASE=ATNP\n")

                # 没有 SMILES 时，放在 END IONS 前
                if not has_smiles:
                    processed_block.append(f"IONMODE={ionmode}\n")
                    if not has_database:
                        processed_block.append("DATABASE=ATNP\n")

                processed_block.append(line)
                new_lines.extend(processed_block)

                inside_block = False
                block = []
            else:
                block.append(line)
        else:
            new_lines.append(line)

    with open(output_path, "w", encoding="utf-8") as f:
        f.writelines(new_lines)

    print(f"已输出: {output_path}")


if __name__ == "__main__":
    for mgf_file, ionmode in mgf_files:
        process_mgf(mgf_file, ionmode)