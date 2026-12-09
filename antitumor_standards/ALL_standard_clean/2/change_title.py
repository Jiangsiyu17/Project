#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# ========= 输入文件 =========
mgf_files = [
    "/data2/jiangsiyu/project/antitumor_standards/ALL_standard_clean/2/1_N_noisy_clean_deduplicated_filtered.mgf",
    "/data2/jiangsiyu/project/antitumor_standards/ALL_standard_clean/2/1_P_noisy_clean_deduplicated_filtered.mgf",
]


def fix_title(input_file):

    changed = 0
    added = 0
    total = 0

    with open(input_file, "r", encoding="utf-8", errors="ignore") as f:
        lines = f.readlines()

    new_lines = []

    title_idx = None
    compound_name = None
    inside_block = False

    for line in lines:

        stripped = line.strip()

        # ========= 开始一个谱图 =========
        if stripped == "BEGIN IONS":

            inside_block = True

            title_idx = None
            compound_name = None

        # ========= 解析字段 =========
        if inside_block:

            if stripped.startswith("TITLE="):

                title_idx = len(new_lines)

            elif stripped.startswith("COMPOUND_NAME="):

                compound_name = stripped.split("=",1)[1]

            elif stripped == "END IONS":

                total += 1

                # ---------- 有 COMPOUND_NAME ----------
                if compound_name:

                    # CASE1:
                    # TITLE存在 → 修改
                    if title_idx is not None:

                        old_title = new_lines[title_idx].strip()

                        if old_title != f"TITLE={compound_name}":

                            new_lines[title_idx] = (
                                f"TITLE={compound_name}\n"
                            )

                            changed += 1

                    # CASE2:
                    # TITLE不存在 → 新增
                    else:

                        new_lines.append(
                            f"TITLE={compound_name}\n"
                        )

                        added += 1

                inside_block = False

        new_lines.append(line)

    # ========= 覆盖 =========
    with open(input_file, "w", encoding="utf-8") as f:

        f.writelines(new_lines)

    print("\n完成:", input_file)

    print("总谱图数:", total)

    print("修改 TITLE 数量:", changed)

    print("新增 TITLE 数量:", added)


# ========= 执行 =========

for file in mgf_files:

    fix_title(file)

print("\n全部完成")