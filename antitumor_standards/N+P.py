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
mgf_files = ['/data2/jiangsiyu/project/antitumor_standards/611_matabolites/2_611_all_N_output_tagged.mgf',
             '/data2/jiangsiyu/project/antitumor_standards/1000_NPs/NEG/3_1000_N_spectra_renamed_tagged.mgf',
             '/data2/jiangsiyu/project/antitumor_standards/nist_data/last_nist_acnpd_npact/N_antitumor_nist.mgf',]
output_file = '/data2/jiangsiyu/project/antitumor_standards/standard/1_N.mgf'

merge_mgf_files(mgf_files, output_file)

