###根据查询谱，与最初的植物名称匹配，得到是哪种植物中含有该种化合物
import pandas as pd

# 文件路径
csv_file_path = '/data2/jiangsiyu/project/Sample/ZY_110/POS/new/2_identity_output.csv'  # 替换为你的 CSV 文件路径
excel_file_path = '/data2/jiangsiyu/project/Sample/ZY_110/110个小样（100克）.xlsx'
output_file_path = '/data2/jiangsiyu/project/Sample/ZY_110/POS/new/3_P_finally_match.csv'

# 读取数据
csv_df = pd.read_csv(csv_file_path)
mapping_df = pd.read_excel(excel_file_path)

# 确保列名正确
query_col = 'query_name'
mw_col = '迈维编号'
chinese_name_col = '名称'
latin_name_col = '拉丁名'
tissue_col = '采集部位'

# 生成新的“中文名”、“拉丁名”和“组织”列
def match_species_info(row):
    query_name = row[query_col]

    # 处理以 MWX 开头的情况
    if query_name.startswith('MWX'):
        return 'QC', 'QC', 'QC'

    # 遍历查找匹配项
    for _, mw_row in mapping_df.iterrows():
        if mw_row[mw_col] in query_name:
            return mw_row[chinese_name_col], mw_row[latin_name_col], mw_row[tissue_col]

    return 'QC', 'QC', 'QC'

# 应用匹配函数
csv_df[['Chinese_name', 'Latin_name', 'Tissue']] = csv_df.apply(match_species_info, axis=1, result_type='expand')

# 删除匹配到 QC 的行
csv_df = csv_df[~((csv_df['Chinese_name'] == 'QC') & (csv_df['Latin_name'] == 'QC') & (csv_df['Tissue'] == 'QC'))]

# # ============
# # ⭐ 新增：按多列去重
# # ============
# dedup_columns = [
#     'query_name',
#     'precursor_mz',
#     'matched_spectrum_id',
#     'name',
#     'score',
#     'Latin_name'
# ]

# # 保留第一条重复记录
# csv_df = csv_df.drop_duplicates(subset=dedup_columns, keep='first')

# 保存结果
csv_df.to_csv(output_file_path, index=False, encoding='utf-8-sig')

print(f'匹配完成并去重，结果已保存至 {output_file_path}')
