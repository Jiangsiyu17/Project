#!/usr/bin/env python3
import os
from pathlib import Path
from matchms.importing import load_from_mgf
import pandas as pd

# ========== 参数 ==========
sample_folder = Path("/data2/jiangsiyu/project/samples/massive-ftp.ucsd.edu/1600/pos_split/dedup/group_12")
standard_mgf = Path("/data2/jiangsiyu/standard_backup/2/5_P_all.mgf")
output_folder = Path("/data2/jiangsiyu/project/samples/massive-ftp.ucsd.edu/1600/pos_split/filtered/12_P_mgf_filtered")
output_folder.mkdir(exist_ok=True, parents=True)
MS1_TOL = 0.01


# ========== 安全写入单条谱图 ==========
def write_single_spectrum(spec, f):
    f.write("BEGIN IONS\n")
    for key, value in spec.metadata.items():
        if key.lower() in ["peaks", "m/z array", "intensity array"]:
            continue
        if value is None:
            continue

        try:
            if key.lower() == "pepmass":
                if isinstance(value, (list, tuple)):
                    f.write(f"PEPMASS={' '.join(str(v) for v in value)}\n")
                else:
                    f.write(f"PEPMASS={value}\n")
            else:
                f.write(f"{key.upper()}={value}\n")
        except Exception:
            continue

    try:
        for mz, inten in zip(spec.peaks.mz, spec.peaks.intensities):
            f.write(f"{mz} {inten}\n")
    except Exception:
        pass
    f.write("END IONS\n\n")


# ========== Step 1: 读取标品母离子 ==========
standard_mzs = []
for spec in load_from_mgf(str(standard_mgf)):
    try:
        mz = float(spec.get("precursor_mz") or spec.get("pepmass")[0])
        standard_mzs.append(mz)
    except Exception:
        pass
standard_mzs = sorted(set(standard_mzs))
print(f"✅ 抗肿瘤标品库中共提取 {len(standard_mzs)} 个母离子。")


# ========== Step 2: 遍历样本文件夹 ==========
results = []
mgf_files = list(sample_folder.glob("*.mgf"))
if not mgf_files:
    print("⚠️ 未找到样本 MGF 文件，请检查路径。")
    exit()
print(f"发现 {len(mgf_files)} 个样本 MGF 文件。")

for mgf_path in mgf_files:
    output_mgf = output_folder / f"{mgf_path.stem}_filtered.mgf"
    match_count = 0

    with open(output_mgf, "w") as f:
        for spec in load_from_mgf(str(mgf_path)):
            try:
                sample_mz = float(spec.get("precursor_mz") or spec.get("pepmass")[0])
            except Exception:
                continue

            # 逐条匹配
            if any(abs(sample_mz - ref_mz) <= MS1_TOL for ref_mz in standard_mzs):
                match_count += 1
                write_single_spectrum(spec, f)
                results.append({"file": mgf_path.name, "precursor_mz": sample_mz})

    if match_count > 0:
        print(f"✅ {mgf_path.name}: 保留 {match_count} 条谱图 → {output_mgf}")
    else:
        print(f"⚠️ {mgf_path.name}: 无匹配谱图。")


# ========== Step 3: 导出匹配信息 ==========
if results:
    df = pd.DataFrame(results)
    csv_path = output_folder / "matched_summary.csv"
    df.to_csv(csv_path, index=False)
    print(f"💾 已导出匹配摘要：{csv_path}")
else:
    print("⚠️ 无任何匹配结果。")

print("✅ 所有文件处理完成！")
