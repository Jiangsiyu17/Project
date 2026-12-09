#!/usr/bin/env python3
# 仅添加 STANDARD_ID 字段；
# 若无 TITLE 字段，则在 COMPOUNDNAME 字段上方添加 TITLE（内容与 COMPOUNDNAME 相同）

def add_standardid_and_title(input_mgf, output_mgf):
    spectrum_id = 1
    block_lines = []
    inside_block = False

    with open(input_mgf, "r", encoding="utf-8") as fin, \
         open(output_mgf, "w", encoding="utf-8") as fout:

        for line in fin:
            line_stripped = line.strip()

            # --- 开始一个谱图块 ---
            if line_stripped.upper() == "BEGIN IONS":
                inside_block = True
                block_lines = ["BEGIN IONS\n", f"STANDARD_ID={spectrum_id}\n"]
                spectrum_id += 1
                continue

            # --- 块内处理 ---
            if inside_block:
                # 到达块结尾
                if line_stripped.upper() == "END IONS":
                    # 检查是否需要添加 TITLE
                    has_title = any(l.strip().upper().startswith("TITLE=") for l in block_lines)
                    compoundname_line = None
                    for i, l in enumerate(block_lines):
                        if l.strip().upper().startswith("COMPOUNDNAME="):
                            compoundname_line = (i, l)
                            break

                    # 若没有 TITLE 且有 COMPOUNDNAME，则在它上方插入 TITLE
                    if not has_title and compoundname_line:
                        idx, comp_line = compoundname_line
                        comp_value = comp_line.strip().split("=", 1)[1]
                        block_lines.insert(idx, f"TITLE={comp_value}\n")

                    # 写出 block
                    block_lines.append("END IONS\n")
                    fout.writelines(block_lines)
                    inside_block = False
                    block_lines = []
                    continue

                # 其他行原样保存
                block_lines.append(line)

            else:
                # block 外部内容直接写出
                fout.write(line)

    print(f"[INFO] 已完成: {output_mgf}")
    print(f"[INFO] 总谱图数量: {spectrum_id-1}")


if __name__ == "__main__":
    input_mgf = "/data2/jiangsiyu/project/antitumor_standards/ALL_standard_clean/2/P_noisy_clean_deduplicated_filtered.mgf"
    output_mgf = "/data2/jiangsiyu/project/antitumor_standards/ALL_standard_clean/2/1_P_noisy_clean_deduplicated_filtered.mgf"
    add_standardid_and_title(input_mgf, output_mgf)
