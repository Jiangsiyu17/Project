import pandas as pd
import re
import os

# 文件路径
csv_file_path = '/data2/jiangsiyu/project/Sample/337/POS/new/2_identity_output.csv'
excel_file_path = '/data2/jiangsiyu/project/Sample/337/KP337_Positive_Metadata.xlsx'
output_file_path = '/data2/jiangsiyu/project/Sample/337/POS/new/3_P_finally_match.csv'

# 读取数据
csv_df = pd.read_csv(csv_file_path)
metadata_df = pd.read_excel(excel_file_path)

# ---- 从 query_name 中提取 KP131_Negative（不带 .mgf 后缀） ----
def extract_mgf_prefix(query_name):
    if isinstance(query_name, str):
        match = re.search(r'([^\\/]+)\.mgf', query_name)
        if match:
            return match.group(1)
    return None

csv_df['filename_prefix'] = csv_df['query_name'].apply(extract_mgf_prefix)

# ---- 从 metadata 的 filename 中去掉 .mzXML/.mzML 后缀 ----
metadata_df['filename_prefix'] = (
    metadata_df['filename']
    .str.replace('.mzML', '', regex=False)
    .str.replace('.mzXML', '', regex=False)
)

# ---- 合并 ----
merged_df = pd.merge(
    csv_df,
    metadata_df,
    how='left',
    on='filename_prefix'
)

# ---- 字段重命名（如果列存在） ----
rename_dict = {}
if 'ATTRIBUTE_species' in merged_df.columns:
    rename_dict['ATTRIBUTE_species'] = 'Latin_name'
if 'Chinese_name' in merged_df.columns:
    rename_dict['Chinese_name'] = 'Chinese_name'
if 'ATTRIBUTE_Plant_part' in merged_df.columns:
    rename_dict['ATTRIBUTE_Plant_part'] = 'Tissue'

merged_df = merged_df.rename(columns=rename_dict)

# ============================================
# ✅ 新增：按字段分组后取 score 最大
# ============================================

# # 去掉不存在的字段
# dedupe_cols = [
#     'query_name',
#     'precursor_mz',
#     'name',
#     'Latin_name',
#     'Tissue',
# ]
# dedupe_cols = [col for col in dedupe_cols if col in merged_df.columns]

# # 必须确保 score 存在
# if 'score' not in merged_df.columns:
#     raise ValueError("❌ merged_df 中没有 score 列，无法按最高 score 去重！")

# before = len(merged_df)

# # ⭐ 核心逻辑：按 dedupe_cols 分组，保留 score 最大的行
# merged_df = (
#     merged_df.sort_values('score', ascending=False)
#              .drop_duplicates(subset=dedupe_cols, keep='first')
# )

# after = len(merged_df)

# print(f"🔎 按字段分组取最高 score 完成：共删除 {before - after} 条重复记录，保留 {after} 条")

# ---- 保存结果 ----
merged_df.to_csv(output_file_path, index=False, encoding='utf-8-sig')

print(f"✅ 匹配完成，共匹配到 {merged_df['filename'].notna().sum()} 条，结果已保存至 {output_file_path}")
