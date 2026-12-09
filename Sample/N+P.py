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
mgf_files = ['/data2/jiangsiyu/project/Sample/3/4_P_output.mgf',
             '/data2/jiangsiyu/project/Sample/56_thymelaeaceae/4_P_output.mgf',
             '/data2/jiangsiyu/project/Sample/337/NEG/4_N_output.mgf',
             '/data2/jiangsiyu/project/Sample/337/POS/4_P_output.mgf',
             '/data2/jiangsiyu/project/Sample/1600/NEG/4_N_output.mgf',
             '/data2/jiangsiyu/project/Sample/1600/POS/4_P_output.mgf',
             '/data2/jiangsiyu/project/Sample/san/NEG/4_N_output.mgf',
             '/data2/jiangsiyu/project/Sample/san/POS/4_P_output.mgf',
             '/data2/jiangsiyu/project/Sample/ZY_110/NEG/4_N_output.mgf',
             '/data2/jiangsiyu/project/Sample/ZY_110/POS/4_P_output.mgf',
             '/data2/jiangsiyu/project/Sample/ZY_169/NEG/4_N_output.mgf',
             '/data2/jiangsiyu/project/Sample/ZY_169/POS/4_P_output.mgf',
             '/data2/jiangsiyu/project/Sample/ZY_245/NEG/4_N_output.mgf',
             '/data2/jiangsiyu/project/Sample/ZY_245/POS/4_P_output.mgf',]
output_file = '/data2/jiangsiyu/project/Sample/20260529_sample_new/all_sample_score_0_1_new.mgf'

merge_mgf_files(mgf_files, output_file)

