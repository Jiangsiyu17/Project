import pandas as pd
import pickle

# 加载筛选后的谱图数据
filtered_spectra_path = '/home/jiangsiyu/project/antineoplastic/1000_NPs/Wuhan/NEG/1000_W_filtered_spectra_negative.pkl'
with open(filtered_spectra_path, "rb") as f:
    filtered_spectra = pickle.load(f)

# 整理谱图信息到表格
data = []
for spectrum in filtered_spectra:
    # 提取关键信息
    precursor_mz = spectrum.get("precursor_mz", None)  # 母离子质量
    retention_time = spectrum.get("retention_time", None)  # 保留时间
    precursor_intensity = spectrum.get("precursor_intensity", None)  # 母离子强度

    # 碎片信息
    number_of_fragments = spectrum.get("number_of_fragments", None)  # 如果谱图中已包含碎片数量
    mz_array = spectrum.get("m/z array", [])
    intensity_array = spectrum.get("intensity_array", [])

    # 如果 "number_of_fragments" 不存在，则通过 m/z array 的长度计算
    if number_of_fragments is None:
        number_of_fragments = len(mz_array)

    # 转换碎片的 m/z 和 intensity 数组为字符串（用于保存到表格中）
    mz_array_str = ", ".join(map(str, mz_array)) if len(mz_array) > 0 else ""
    intensity_array_str = ", ".join(map(str, intensity_array)) if len(intensity_array) > 0 else ""

    # 将信息加入到表格数据
    data.append({
        "Precursor m/z": precursor_mz,
        "Retention Time": retention_time,
        "Precursor Intensity": precursor_intensity,
        "Number of Fragments": number_of_fragments,
        "Fragment m/z Array": mz_array_str,
        "Fragment Intensity Array": intensity_array_str,
    })

# 转换为 Pandas DataFrame
df = pd.DataFrame(data)

# 保存为 Excel 文件
output_excel_path = '/home/jiangsiyu/project/antineoplastic/1000_NPs/Wuhan/NEG/1000_W_neg_filtered_spectra_summary.xlsx'
df.to_excel(output_excel_path, index=False)

print(f"谱图信息表格已保存为：{output_excel_path}")
