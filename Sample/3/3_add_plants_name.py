import pandas as pd
import re

# 文件路径
csv_file_path = '/data2/jiangsiyu/project/Sample/3/2_identity_output.csv'
excel_file_path = '/data2/jiangsiyu/project/Sample/3/metadata.xlsx'
output_file_path = '/data2/jiangsiyu/project/Sample/3/3_finally_match.csv'

# 读取数据
csv_df = pd.read_csv(csv_file_path)
metadata_df = pd.read_excel(excel_file_path)

# 预处理 metadata，去掉后缀 .mzML，新增一列 filename_prefix 用于匹配
metadata_df["filename_prefix"] = metadata_df["filename "].str.replace(".mzML", "", regex=False)

# 定义一个函数，从 query_name 中提取前缀
def extract_prefix_from_query(query_name):
    """
    提取例如 '050418_LP__P03_35_pos' 作为匹配键
    """
    if isinstance(query_name, str):
        # 从 File:"xxx.raw" 中提取
        match = re.search(r'File:"([^"]+)\.raw"', query_name)
        if match:
            return match.group(1)

        # 或者从前缀.123.123.1 中提取
        match = re.match(r'^([A-Za-z0-9_\-]+)\.\d+\.\d+\.\d+', query_name)
        if match:
            return match.group(1)

    return None

# 提取前缀用于匹配
csv_df['filename_prefix'] = csv_df['query_name'].apply(extract_prefix_from_query)

# 合并
merged_df = pd.merge(
    csv_df,
    metadata_df,
    how='left',
    left_on='filename_prefix',
    right_on='filename_prefix'
)

# 重命名列（如果你只需要指定的列）
merged_df = merged_df.rename(columns={
    'ATTRIBUTE_species': 'Latin_name',
    'Chinese_name': 'Chinese_name',
    'ATTRIBUTE_plant_part': 'Tissue'
})


# # =====================================================
# # 🔥 去重逻辑：按 6 个字段去重，保留第一条
# # =====================================================
# dedup_columns = [
#     'query_name',
#     'precursor_mz',
#     'matched_spectrum_id',
#     'name',
#     'score',
#     'Latin_name'
# ]

# # 去重
# merged_df = merged_df.drop_duplicates(subset=dedup_columns, keep='first')

# 保存结果
merged_df.to_csv(output_file_path, index=False, encoding='utf-8-sig')
print(f"匹配 + 去重完成，结果已保存至 {output_file_path}")
