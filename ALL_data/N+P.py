# ###合并csv文件
# import pandas as pd

# # 文件路径
# csv_file_1 = '/data2/jiangsiyu/project/Anti-tumor_natural_products/table_data/N/N_finally_match.csv'  # 第一个 CSV 文件路径
# csv_file_2 = '/data2/jiangsiyu/project/Anti-tumor_natural_products/table_data/P/P_finally_match.csv'  # 第二个 CSV 文件路径
# output_file_path = '/data2/jiangsiyu/project/Anti-tumor_natural_products/table_data/all_match.csv'  # 合并后的 CSV 文件路径

# # 读取两个 CSV 文件
# df1 = pd.read_csv(csv_file_1)
# df2 = pd.read_csv(csv_file_2)

# # 合并两个 DataFrame
# merged_df = pd.concat([df1, df2], ignore_index=True)

# # 保存合并后的结果
# merged_df.to_csv(output_file_path, index=False, encoding='utf-8-sig')

# print(f'文件已合并，结果已保存至 {output_file_path}')


#加入到all_data.mgf文件
import os

def append_mgf_files(mgf_files, target_file):
    with open(target_file, 'a') as out_f:  # 使用 'a' 模式追加
        for mgf_file in mgf_files:
            with open(mgf_file, 'r') as in_f:
                for line in in_f:
                    out_f.write(line)
                out_f.write("\n")  # 每个文件后加空行防止粘连
    print(f"追加完成，输出文件：{target_file}")

# 要追加的 MGF 文件列表（不要包括 all_data.mgf 自己）
mgf_files = [
    '/data2/jiangsiyu/project/samples/massive-ftp.ucsd.edu/1600/all_1600.mgf'
]

target_file = '/data2/jiangsiyu/project/ALL_data/all_data.mgf'

append_mgf_files(mgf_files, target_file)

