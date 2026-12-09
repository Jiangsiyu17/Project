import csv

def mgf_to_csv(mgf_file, csv_file):
    spectra = []
    current_meta = {}

    with open(mgf_file, 'r') as f:
        for line in f:
            line = line.strip()

            if line.startswith("BEGIN IONS"):
                current_meta = {}

            elif line.startswith("END IONS"):
                spectra.append(current_meta)

            elif "=" in line:
                key, value = line.split("=", 1)
                current_meta[key.strip()] = value.strip()

            else:
                # 忽略 m/z intensity 峰（子离子）
                continue

    # 获取所有字段名（防止字段不一致）
    all_keys = set()
    for spec in spectra:
        all_keys.update(spec.keys())

    all_keys = sorted(all_keys)

    # 写入 CSV
    with open(csv_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=all_keys)
        writer.writeheader()

        for spec in spectra:
            writer.writerow(spec)

    print(f"{mgf_file} -> {csv_file} 转换完成，共 {len(spectra)} 条谱图")


# ===============================
# 输入输出文件
# ===============================

mgf_file1 = "/data2/jiangsiyu/project/antitumor_standards/standard/5_N_filtered_id.mgf"
mgf_file2 = "/data2/jiangsiyu/project/antitumor_standards/standard/5_P_filtered_id.mgf"

csv_file1 = "/data2/jiangsiyu/project/antitumor_standards/standard/5_N_filtered_id.csv"
csv_file2 = "/data2/jiangsiyu/project/antitumor_standards/standard/5_P_filtered_id.csv"

# ===============================
# 执行
# ===============================

mgf_to_csv(mgf_file1, csv_file1)
mgf_to_csv(mgf_file2, csv_file2)