import pickle
import pandas as pd
import numpy as np
from tqdm import tqdm

# 1. 读取负离子模式谱图数据
with open('/home/jiangsiyu/project/antineoplastic/1000_NPs/Wuhan/W_all_spectra_negative.pkl', "rb") as f:
    all_spectra_positive = pickle.load(f)  # 假设是一个包含谱图信息的列表或字典

# 2. 读取母离子质量表格
tag_mz = pd.read_excel('/home/jiangsiyu/project/antineoplastic/1000_NPs/1000_母离子质量.xlsx')  # 替换为实际文件名

# 提取 M-H 和 M-Cl 列
M_H = tag_mz['M-H'].to_numpy()
M_Na = tag_mz['M+Cl'].to_numpy()

# 3. 提取谱图的母离子质量信息
i_list = []
mz_list = []

# 遍历负离子模式下的谱图
for i, spec in enumerate(tqdm(all_spectra_positive)):
    i_list.append(i)
    mz_list.append(spec.get("precursor_mz"))  # 获取谱图中的母离子质量

# 转换为 NumPy 数组
i_array = np.array(i_list)
mz_array = np.array(mz_list)

# 4. 根据  M-H 和 M-Cl 筛选谱图
tolerance = 0.02  # 公差范围
spec_ids_H, tag_ids_H = np.where((np.abs(mz_array.reshape(-1, 1) - M_H.reshape(1, -1)) <= tolerance))
spec_ids_Na, tag_ids_Na = np.where((np.abs(mz_array.reshape(-1, 1) - M_Na.reshape(1, -1)) <= tolerance))

# 合并 M-H 和 M-Cl的匹配结果
spec_ids = np.concatenate([spec_ids_H, spec_ids_Na])

# 5. 筛选出匹配的谱图
filtered_spectra = [all_spectra_positive[i] for i in spec_ids]

# 6. 保存筛选后的谱图为新文件
with open('/home/jiangsiyu/project/antineoplastic/1000_NPs/Wuhan/1000_W_filtered_spectra_negative.pkl', "wb") as f:
    pickle.dump(filtered_spectra, f)

print(f"筛选后的谱图数量: {len(filtered_spectra)}")
print("筛选后的谱图已保存为 '1000_W_filtered_spectra_negative.pkl'")

