# import os

# def rename_productname_to_compoundname(input_mgf, output_mgf):
#     """
#     将 MGF 文件中的 PRODUCTNAME 字段改为 COMPOUND_NAME
#     """
#     if not os.path.exists(input_mgf):
#         print(f"文件不存在: {input_mgf}")
#         return
    
#     with open(input_mgf, "r", encoding="utf-8") as fin, \
#          open(output_mgf, "w", encoding="utf-8") as fout:
        
#         for line in fin:
#             if line.startswith("PRODUCTNAME="):
#                 line = line.replace("PRODUCTNAME=", "COMPOUND_NAME=", 1)
#             fout.write(line)
    
#     print(f"完成: {input_mgf} -> {output_mgf}")


# # ===============================
# # 待处理 MGF 文件列表
# # ===============================
# mgf_files = [
#     "/data2/jiangsiyu/project/antitumor_standards/1000_NPs/NEG/1_1000_N_spectra.mgf",
#     "/data2/jiangsiyu/project/antitumor_standards/1000_NPs/POS/1000_P_spectra.mgf",
#     # 可以继续添加更多文件
# ]

# # ===============================
# # 执行处理
# # ===============================
# for mgf in mgf_files:
#     output_mgf = mgf.replace(".mgf", "_renamed.mgf")
#     rename_productname_to_compoundname(mgf, output_mgf)

# print("全部处理完成")


import os

def add_antitumor_field(input_mgf, output_mgf):
    """
    在 MGF 文件每条谱图的 COMPOUND_NAME 后添加 ANTITUMOR=TRUE
    """
    
    with open(input_mgf, "r", encoding="utf-8") as fin, \
         open(output_mgf, "w", encoding="utf-8") as fout:

        for line in fin:
            fout.write(line)

            # 在 COMPOUND_NAME 后插入字段
            if line.startswith("COMPOUND_NAME="):
                fout.write("ANTITUMOR=TRUE\n")

    print(f"完成: {input_mgf} -> {output_mgf}")


# ===============================
# 需要处理的 mgf 文件
# ===============================

mgf_files = [
    "/data2/jiangsiyu/project/antitumor_standards/611_matabolites/1_611_all_N_output.mgf",
    "/data2/jiangsiyu/project/antitumor_standards/611_matabolites/1_611_all_P_output.mgf",
    "/data2/jiangsiyu/project/antitumor_standards/1000_NPs/NEG/2_1000_N_spectra_renamed.mgf",
    "/data2/jiangsiyu/project/antitumor_standards/1000_NPs/POS/2_1000_P_spectra_renamed.mgf",
]

# ===============================
# 执行
# ===============================

for mgf in mgf_files:
    
    if not os.path.exists(mgf):
        print(f"文件不存在: {mgf}")
        continue

    output_mgf = mgf.replace(".mgf", "_tagged.mgf")

    add_antitumor_field(mgf, output_mgf)

print("全部完成")