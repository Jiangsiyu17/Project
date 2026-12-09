import pandas as pd
import re
import os

# 文件路径
csv_file_path = '/data2/jiangsiyu/project/Sample/1600/POS/new/2_identity_output.csv'
excel_file_path = '/data2/jiangsiyu/project/Sample/1600/211221_metadata_vgf.xlsx'
output_file_path = '/data2/jiangsiyu/project/Sample/1600/POS/new/3_P_finally_match.csv'


# 读取数据
csv_df = pd.read_csv(csv_file_path)
metadata_df = pd.read_excel(excel_file_path)

# ---- 从 query_name 中提取 sample_id 匹配格式（如 VGF143_G11） ----
def extract_sample_id(query_name):
    if isinstance(query_name, str):
        # 提取不带后缀的文件名
        match = re.search(r'([^\\/]+)\.mgf', query_name)
        if match:
            base = match.group(1)
            # 去掉 _neg 或 _pos 等后缀（可根据需要调整）
            base = re.sub(r'_(neg|pos|NEG|POS)$', '', base)
            return base
    return None

csv_df['sample_id'] = csv_df['query_name'].apply(extract_sample_id)

# ---- metadata 中确保 sample_id 字段存在 ----
if 'sample_id' not in metadata_df.columns:
    raise ValueError("metadata 中缺少 sample_id 字段")

# ---- 合并 ----
merged_df = pd.merge(
    csv_df,
    metadata_df,
    how='left',
    on='sample_id'
)

# ---- 删除 sample_type = qc 的行（不区分大小写） ----
if 'sample_type' in merged_df.columns:
    before = len(merged_df)
    merged_df = merged_df[~merged_df['sample_type'].astype(str).str.lower().eq('qc')]
    after = len(merged_df)
    print(f"🧹 已去掉 sample_type='qc' 的 {before - after} 行")
else:
    print("⚠ merged_df 中不存在 sample_type 列，无法执行 QC 过滤")

# ---- 字段重命名（如果列存在） ----
rename_dict = {}
if 'organism_species' in merged_df.columns:
    rename_dict['organism_species'] = 'Latin_name'
if 'Chinese_name' in merged_df.columns:
    rename_dict['Chinese_name'] = 'Chinese_name'
if 'organism_organ' in merged_df.columns:
    rename_dict['organism_organ'] = 'Tissue'

merged_df = merged_df.rename(columns=rename_dict)

# # ---- 去重逻辑（6 列） ----
# dedup_columns = [
#     'query_name',
#     'precursor_mz',
#     'matched_spectrum_id',
#     'name',
#     'score',
#     'Latin_name'
# ]

# existing_cols = [col for col in dedup_columns if col in merged_df.columns]
# merged_df = merged_df.drop_duplicates(subset=existing_cols, keep='first')

# ---- 保存 ----
merged_df.to_csv(output_file_path, index=False, encoding='utf-8-sig')
print(f"✅ 匹配 + 去重完成，共保留 {len(merged_df)} 条，结果已保存至 {output_file_path}")