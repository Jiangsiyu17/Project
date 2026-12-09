import pandas as pd
import re

# 文件路径
csv_file_path = '/data2/jiangsiyu/project/Sample/ZY_245/NEG/new/2_identity_output.csv'
excel_file_path = '/data2/jiangsiyu/project/Sample/ZY_245/245样品.xlsx'
output_file_path = '/data2/jiangsiyu/project/Sample/ZY_245/NEG/new/3_N_finally_match.csv'

# 读取数据
csv_df = pd.read_csv(csv_file_path)
mapping_df = pd.read_excel(excel_file_path)

# 列名
query_col = 'query_name'
mw_col = '样本编号'
chinese_name_col = '中文名'
latin_name_col = '拉丁名'
tissue_col = '组织部位'

# ========= 1. 提取 query_name 中的样本编号 =========
def extract_sample_id(query_name):
    """
    从 query_name 中提取类似 T25387375a 的样本编号
    """
    match = re.search(r'T\d+[a-zA-Z]?', query_name)
    if match:
        return match.group(0)
    return None

csv_df['sample_id'] = csv_df[query_col].apply(extract_sample_id)

# ========= 2. 构建映射字典（更快更稳） =========
mapping_df[mw_col] = mapping_df[mw_col].astype(str)

mapping_dict = mapping_df.set_index(mw_col)[
    [chinese_name_col, latin_name_col, tissue_col]
].to_dict(orient='index')

# ========= 3. 匹配物种信息 =========
def match_species_info(sample_id):
    if sample_id in mapping_dict:
        info = mapping_dict[sample_id]
        return info[chinese_name_col], info[latin_name_col], info[tissue_col]
    return None, None, None

csv_df[['Chinese_name', 'Latin_name', 'Tissue']] = (
    csv_df['sample_id']
    .apply(match_species_info)
    .apply(pd.Series)
)

# ========= 4. 删除未匹配成功的行 =========
csv_df = csv_df.dropna(subset=['Chinese_name', 'Latin_name', 'Tissue'])

# ========= 5. 保存结果 =========
csv_df.drop(columns=['sample_id'], inplace=True)

csv_df.to_csv(output_file_path, index=False, encoding='utf-8-sig')

print(f'匹配完成，结果已保存至 {output_file_path}')
