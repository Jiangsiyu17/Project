import os

def merge_mgf_files(mgf_files, output_file):
    with open(output_file, "w", encoding="utf-8") as out_f:
        for mgf_file in mgf_files:
            with open(mgf_file, "r", encoding="utf-8") as in_f:
                for line in in_f:
                    # 统一替换 DATABASE=In-House
                    if line.strip() == "DATABASE=In-House":
                        line = "DATABASE=ATNP\n"

                    out_f.write(line)

                # 每个文件之间加一个空行，避免粘连
                out_f.write("\n")

    print(f"合并完成，输出文件：{output_file}")


# 指定需要合并的 MGF 文件列表
mgf_files = [
    "/data2/jiangsiyu/project/antitumor_standards/611_matabolites/2_611_all_N_output_tagged_add_fields.mgf",
    "/data2/jiangsiyu/project/antitumor_standards/1000_NPs/NEG/3_1000_N_spectra_renamed_tagged_add_database.mgf",
    "/data2/jiangsiyu/project/antitumor_standards/nist_data/nist_pumhub/nist_negative_deduplicated_tagged.mgf",
    "/data2/jiangsiyu/project/antitumor_standards/MoNA/MoNA_pumhub/MoNA_target_negative_annotated_mona.mgf",
]

output_file = "/data2/jiangsiyu/project/antitumor_standards/ALL_standard_clean/N.mgf"

merge_mgf_files(mgf_files, output_file)