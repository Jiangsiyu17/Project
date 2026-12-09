#!/usr/bin/env python3
import pandas as pd
from pyteomics import mgf
from tqdm import tqdm  # ✅ 进度条

# ========== 参数设置 ==========
mgf_file = "/data2/jiangsiyu/project/antitumor_standards/611_matabolites/other_stds/Tar-P-mixSTD-1-209-300.mgf"  # ✅ 单个输入文件
excel_file = "/data2/jiangsiyu/project/antitumor_standards/611_matabolites/标准品_带SMILES_CAS匹配.xlsx"
output_mgf = "/data2/jiangsiyu/project/antitumor_standards/611_matabolites/other_stds/P_other_standards_output.mgf"

# 匹配容差（单位 ppm）
tolerance_ppm = 500

# ========== 读取 Excel ==========
df = pd.read_excel(excel_file)
df.columns = [col.strip().lower() for col in df.columns]

# 确保所需列存在
required = ["[m+h]+", "product name", "formula", "来源"]
if not all(col in df.columns for col in required):
    raise ValueError(f"❌ Excel 中缺少必要列，请确保包含：{required}")

# 若存在 smiles 列则使用
has_smiles = "smiles" in df.columns

# ✅ 只保留 “来源”为 other standards” 的行，且 [M+H]+ 有值
if has_smiles:
    df = df.dropna(subset=["[m+h]+", "product name", "formula", "来源", "smiles"])
else:
    df = df.dropna(subset=["[m+h]+", "product name", "formula", "来源"])

df = df[df["来源"].astype(str).str.contains("other standards", case=False, na=False)]
print(f"✅ 从 Excel 读取到 {len(df)} 条来源为 other standards 的数据用于匹配（正离子模式 [M+H]+）。")

# ========== 工具函数 ==========
def calculate_ppm(m1, m2):
    """计算两质量间的 ppm 误差"""
    return abs((m1 - m2) / m2) * 1e6

def find_match(mz, df, tolerance_ppm):
    """查找匹配的母离子质量"""
    best_row = None
    best_ppm = float('inf')
    for _, row in df.iterrows():
        target = row["[m+h]+"]
        if pd.isna(target):
            continue
        ppm_error = calculate_ppm(mz, target)
        if ppm_error <= tolerance_ppm and ppm_error < best_ppm:
            best_row = row
            best_ppm = ppm_error
    return best_row

# ========== 匹配过程 ==========
matched_spectra = []
unmatched_count = 0

print(f"🔍 正在匹配文件：{mgf_file}")

# ✅ 遍历该单个 MGF 文件中的谱图
for spec in tqdm(mgf.read(mgf_file), desc="匹配进度", ncols=80):
    pepmass = spec["params"].get("pepmass", [None])[0]
    if pepmass is None or not isinstance(pepmass, (int, float)):
        continue

    match = find_match(pepmass, df, tolerance_ppm)
    if match is not None:
        # 添加匹配信息
        spec["params"]["TITLE"] = str(match["product name"])
        spec["params"]["Formula"] = str(match["formula"])
        if has_smiles:
            spec["params"]["SMILES"] = str(match["smiles"])
        spec["params"]["DATABASE"] = "ATNP"
        matched_spectra.append(spec)
    else:
        unmatched_count += 1

# ========== 输出结果 ==========
if matched_spectra:
    mgf.write(matched_spectra, output_mgf)
    print(f"\n✅ 已保存 {len(matched_spectra)} 条匹配成功的谱图到：{output_mgf}")
else:
    print("\n❌ 没有匹配成功的谱图。")

# 输出统计信息
total_spectra = len(matched_spectra) + unmatched_count
match_rate = (len(matched_spectra) / total_spectra * 100) if total_spectra else 0
print(f"⚠️ 未匹配谱图数量: {unmatched_count}")
print(f"📊 匹配成功率: {match_rate:.2f}%")
print(f"📏 使用的容差: ±{tolerance_ppm} ppm")
