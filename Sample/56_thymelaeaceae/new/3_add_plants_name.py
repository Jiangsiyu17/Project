import pandas as pd
import re

# =========================
# 文件路径
# =========================
csv_file_path = '/data2/jiangsiyu/project/Sample/56_thymelaeaceae/new/2_identity_output.csv'
excel_file_path = '/data2/jiangsiyu/project/Sample/56_thymelaeaceae/Thymelaeaceae extracts metadata.xlsx'
output_file_path = '/data2/jiangsiyu/project/Sample/56_thymelaeaceae/new/3_finally_match.csv'

# =========================
# 读取数据
# =========================
csv_df = pd.read_csv(csv_file_path)
metadata_df = pd.read_excel(excel_file_path)

# =========================
# 提取匹配键
# 例如:
# Thy34_Wpi_w_ddms2_Q-Exactive
# -> Thy34_Wpi-w
# =========================
def extract_sample_number(query_name):

    if isinstance(query_name, str):
        parts = query_name.split("_")

        if len(parts) >= 3:
            prefix = f"{parts[0]}_{parts[1]}"
            plant_part = parts[2]  # 取首字母
            return f"{prefix}-{plant_part}"

    return None


csv_df["Sample_Number"] = csv_df["query_name"].apply(extract_sample_number)

# =========================
# 合并
# =========================
merged_df = pd.merge(
    csv_df,
    metadata_df,
    how="left",
    left_on="Sample_Number",
    right_on="Sample Number"
)

# =========================
# 写入标准字段
# =========================
merged_df["Latin_name"] = merged_df["Species"]
merged_df["Tissue"] = merged_df["Part"]
merged_df["Chinese_name"] = merged_df["Chinese name"]

# =========================
# 保存
# =========================
merged_df.to_csv(output_file_path, index=False, encoding="utf-8-sig")

print(f"匹配完成，结果已保存至: {output_file_path}")