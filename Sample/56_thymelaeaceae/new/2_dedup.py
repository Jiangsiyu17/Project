import pandas as pd
import os

# 输入和输出路径
input_folder = "/data2/jiangsiyu/project/Sample/56_thymelaeaceae/new/identity_search_results"
output_file = "/data2/jiangsiyu/project/Sample/56_thymelaeaceae/new/2_identity_output.csv"

# 读取所有 CSV 文件
all_files = [f for f in os.listdir(input_folder) if f.endswith('.csv')]

# 存储筛选后的数据
filtered_data = []

for file in all_files:
    file_path = os.path.join(input_folder, file)
    df = pd.read_csv(file_path)

    # 确保必要列存在
    if 'score' not in df.columns or 'name' not in df.columns:
        print(f"跳过文件 {file}，缺少必要的列")
        continue

    # ✅ 按 name 分组：保留 score 最高的那一行
    df_best = df.sort_values('score', ascending=False).drop_duplicates('name')

    # 添加到列表
    filtered_data.append(df_best)

# 合并结果
if filtered_data:
    result_df = pd.concat(filtered_data, ignore_index=True)

    # （可选）如果你希望所有文件合并后仍按 name 去重，则取消下面注释
    # result_df = result_df.sort_values('score', ascending=False).drop_duplicates('name')

    result_df.to_csv(output_file, index=False)
    print(f"筛选完成，结果已保存至 {output_file}")
else:
    print("未找到符合条件的数据")
