import os

def process_mgf(input_file, output_file):
    with open(input_file, 'r') as f:
        lines = f.readlines()

    new_lines = []
    block = []
    in_block = False

    for line in lines:
        if line.startswith("BEGIN IONS"):
            in_block = True
            block = [line]
        elif line.startswith("END IONS"):
            block.append(line)
            new_block = process_block(block)
            new_lines.extend(new_block)
            in_block = False
        else:
            if in_block:
                block.append(line)
            else:
                new_lines.append(line)

    with open(output_file, 'w') as f:
        f.writelines(new_lines)


def process_block(block):
    compound_name = None
    title_line = None
    new_block = []

    # 找 COMPOUND_NAME 和 TITLE
    for line in block:
        if line.startswith("COMPOUND_NAME="):
            compound_name = line.strip().split("=",1)[1]
        if line.startswith("TITLE="):
            title_line = line

    for line in block:
        if line.startswith("TITLE="):
            # 原 TITLE 改为 NUMBER
            new_block.append(line.replace("TITLE=", "NUMBER=", 1))
        elif line.startswith("COMPOUND_NAME="):
            # 在 COMPOUND_NAME 前加入新的 TITLE
            if compound_name:
                new_block.append(f"TITLE={compound_name}\n")
            new_block.append(line)
        else:
            new_block.append(line)

    return new_block


# ===== 输入文件 =====
mgf_files = [
    "/data2/jiangsiyu/project/antitumor_standards/standard/2_N_with_inchikey_drop_unknown_deduplicated.mgf",
    "/data2/jiangsiyu/project/antitumor_standards/standard/2_P_with_inchikey_drop_unknown_deduplicated.mgf"
]

for mgf in mgf_files:
    output = mgf.replace(".mgf", "_add_title.mgf")
    process_mgf(mgf, output)
    print(f"处理完成: {output}")