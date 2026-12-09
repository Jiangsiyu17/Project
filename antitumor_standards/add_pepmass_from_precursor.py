# def fix_mgf_add_pepmass(input_path, output_path):
#     with open(input_path, 'r', encoding='utf-8') as infile:
#         lines = infile.readlines()

#     new_lines = []
#     in_block = False
#     precursor_mz = None
#     inserted_pepmass = False

#     for i, line in enumerate(lines):
#         stripped = line.strip()

#         if stripped == "BEGIN IONS":
#             in_block = True
#             precursor_mz = None
#             inserted_pepmass = False
#             new_lines.append(line)
#             continue

#         # 捕获 PRECURSOR_MZ，允许行前有空格
#         if in_block and "PRECURSOR_MZ=" in stripped:
#             try:
#                 precursor_mz = stripped.split("PRECURSOR_MZ=")[1].strip()
#             except IndexError:
#                 precursor_mz = None
#             new_lines.append(line)
#             continue

#         # 在首次写字段行时插入 PEPMASS（优先）
#         if in_block and not inserted_pepmass and precursor_mz and (
#             stripped.startswith("COMPOUND_NAME=")
#             or stripped.startswith("ADDUCT=")
#             or stripped.startswith("PARENT_MASS=")
#             or stripped.startswith("SMILES=")
#             or stripped.startswith("IONMODE=")
#         ):
#             new_lines.append(f"PEPMASS={precursor_mz}\n")
#             inserted_pepmass = True

#         new_lines.append(line)

#         if stripped == "END IONS":
#             # 如果漏掉插入，最后也补上
#             if not inserted_pepmass and precursor_mz:
#                 new_lines.insert(-1, f"PEPMASS={precursor_mz}\n")
#             in_block = False

#     with open(output_path, 'w', encoding='utf-8') as outfile:
#         outfile.writelines(new_lines)

#     print(f"✅ PEPMASS added based on PRECURSOR_MZ: {output_path}")


# if __name__ == "__main__":
#     fix_mgf_add_pepmass("/data2/jiangsiyu/project/antitumor_standards/P.mgf", "/data2/jiangsiyu/project/antitumor_standards/P_fixed.mgf")

import re
import os

def clean_title_or_name(value):
    # 去除编号前缀，例如 FIO00067、FFF001、BML01060 等
    value = re.sub(r'^(FIO\d+|FFF\d+|BML\d+)\s*', '', value)

    # 去除中文及前面的空格（包括无空格的）
    value = re.sub(r'\s*[\u4e00-\u9fff]+.*$', '', value)

    return value.strip()

def clean_mgf_file(input_path):
    output_path = input_path.replace('.mgf', '_cleaned.mgf')

    with open(input_path, 'r', encoding='utf-8') as infile, \
         open(output_path, 'w', encoding='utf-8') as outfile:

        for line in infile:
            if line.startswith("TITLE="):
                content = line[len("TITLE="):].strip()
                cleaned = clean_title_or_name(content)
                outfile.write(f"TITLE={cleaned}\n")

            elif line.startswith("COMPOUND_NAME="):
                content = line[len("COMPOUND_NAME="):].strip()
                cleaned = clean_title_or_name(content)
                outfile.write(f"COMPOUND_NAME={cleaned}\n")

            else:
                outfile.write(line)

    print(f"✅ 文件处理完成: {output_path}")

# 示例：替换为你自己的两个 MGF 文件路径
mgf_files = [
    "/data2/jiangsiyu/project/antitumor_standards/N_fixed.mgf",
    "/data2/jiangsiyu/project/antitumor_standards/P_fixed.mgf",
]

for file_path in mgf_files:
    clean_mgf_file(file_path)
