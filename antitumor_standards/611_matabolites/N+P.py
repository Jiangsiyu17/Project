#合并mgf文件
import os

def merge_mgf_files(mgf_files, output_file):
    with open(output_file, 'w') as out_f:
        for mgf_file in mgf_files:
            with open(mgf_file, 'r') as in_f:
                for line in in_f:
                    out_f.write(line)
                out_f.write("\n")  # 每个文件之间加一个空行，避免粘连
    print(f"合并完成，输出文件：{output_file}")

# 指定需要合并的 MGF 文件列表
mgf_files = ['/data2/jiangsiyu/project/antitumor_standards/611_matabolites/1_611_all_P_output.mgf',
             '/data2/jiangsiyu/project/antitumor_standards/1000_NPs/POS/1000_P_spectra.mgf',
             '/data2/jiangsiyu/project/antitumor_standards/nist_data/references_spectrums_positive.mgf',
             '/data2/jiangsiyu/project/antitumor_standards/npact/POS/P_matched_output.mgf',
             '/data2/jiangsiyu/project/antitumor_standards/table_data/P_50_nist.mgf']
output_file = '/data2/jiangsiyu/standard_backup/P_all.mgf'

merge_mgf_files(mgf_files, output_file)

# #!/usr/bin/env python3
# # -*- coding: utf-8 -*-

# input_file = "/data2/jiangsiyu/project/antitumor_standards/611_matabolites/611_all_N_output.mgf"
# output_file = "/data2/jiangsiyu/project/antitumor_standards/611_matabolites/1_611_all_N_output.mgf"

# def modify_mgf(input_file, output_file):
#     with open(input_file, "r", encoding="utf-8") as infile:
#         lines = infile.readlines()

#     new_lines = []
#     in_block = False
#     title_count = 0

#     for line in lines:
#         stripped = line.strip()

#         if stripped == "BEGIN IONS":
#             in_block = True
#             title_count = 0

#         elif stripped == "END IONS":
#             in_block = False

#         # 检测 TITLE 字段
#         if in_block and stripped.startswith("TITLE="):
#             title_count += 1
#             if title_count == 1:
#                 # 第一个 TITLE 改成 NUMBER
#                 line = line.replace("TITLE=", "NUMBER=")
#                 new_lines.append(line)
#                 continue
#             elif title_count == 2:
#                 # 第二个 TITLE：保留原行 + 紧接新增 COMPOUND_NAME
#                 compound_name = stripped.split("=", 1)[1]
#                 new_lines.append(line)
#                 new_lines.append(f"COMPOUND_NAME={compound_name}\n")
#                 continue

#         new_lines.append(line)

#     with open(output_file, "w", encoding="utf-8") as outfile:
#         outfile.writelines(new_lines)

# if __name__ == "__main__":
#     modify_mgf(input_file, output_file)

