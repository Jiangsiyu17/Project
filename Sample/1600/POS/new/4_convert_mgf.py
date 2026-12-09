import os
import pandas as pd

def extract_spectra_with_metadata(csv_file, mgf_folders, output_mgf):
    df = pd.read_csv(csv_file)

    required_columns = {
        'query_name', 'name', 'Chinese_name', 'Latin_name',
        'Tissue', 'precursor_mz', 'score', 'matched_spectrum_id', 'query_rt'
    }
    if not required_columns.issubset(df.columns):
        raise ValueError(f"CSV 文件缺少必要字段: {required_columns}")

    # 构建 query_map
    query_map = {}
    for _, row in df.iterrows():
        clean_name = row["query_name"].replace('""', '"').strip()
        meta = {
            "name": row["name"],
            "Chinese_name": row["Chinese_name"],
            "Latin_name": row["Latin_name"],
            "Tissue": row["Tissue"],
            "precursor_mz": float(row["precursor_mz"]),
            "score": row["score"],
            "matched_spectrum_id": row["matched_spectrum_id"],
            "query_rt": float(row["query_rt"]),
            "matched": False
        }
        query_map.setdefault(clean_name, []).append(meta)

    matched_spectra = []

    # 遍历 MGF 文件夹
    for mgf_folder in mgf_folders:
        for mgf_file in os.listdir(mgf_folder):
            if not mgf_file.endswith(".mgf"):
                continue

            mgf_path = os.path.join(mgf_folder, mgf_file)
            base = os.path.splitext(mgf_file)[0]

            # 模糊匹配 query_name 前缀
            matched_keys = [
                k for k in query_map
                if os.path.splitext(k)[0] in base or base in os.path.splitext(k)[0]
            ]
            if not matched_keys:
                continue

            # 收集匹配 metadata
            entries_to_match = []
            for k in matched_keys:
                entries_to_match.extend(query_map[k])

            print(f"正在处理 {mgf_file}，匹配到 CSV 中 {len(entries_to_match)} 条记录")

            # 读取 MGF 文件内容
            with open(mgf_path, "r") as f:
                spectrum_lines = []
                inside = False
                this_mz = None

                for line in f:
                    line = line.strip()
                    if line.startswith("BEGIN IONS"):
                        inside = True
                        spectrum_lines = ["BEGIN IONS"]
                        this_mz = None
                        continue
                    if not inside:
                        continue

                    spectrum_lines.append(line)

                    if line.startswith("PEPMASS="):
                        mz_val = line.split("=")[1].split()[0]
                        this_mz = float(mz_val)

                    if line.startswith("END IONS"):
                        inside = False

                        # 精确匹配 PEPMASS（浮点数四舍五入6位）
                        for meta in entries_to_match:
                            if round(this_mz, 6) == round(meta["precursor_mz"], 6):
                                new_spec = spectrum_lines[:-1]  # 去掉 END IONS
                                new_spec.insert(1, f"STANDARD={meta['name']}")
                                new_spec.insert(2, f"Chinese_name={meta['Chinese_name']}")
                                new_spec.insert(3, f"Latin_name={meta['Latin_name']}")
                                new_spec.insert(4, f"Tissue={meta['Tissue']}")
                                new_spec.insert(5, f"PRECURSOR_MZ={meta['precursor_mz']:.6f}")
                                new_spec.insert(6, f"SCORE={meta['score']}")
                                new_spec.insert(7, f"matched_spectrum_id={meta['matched_spectrum_id']}")
                                new_spec.append("END IONS")

                                matched_spectra.append("\n".join(new_spec))
                                meta["matched"] = True  # 标记已匹配

    # 输出文件
    with open(output_mgf, "w") as out:
        out.write("\n\n".join(matched_spectra))

    print(f"\n⭐ 匹配到的谱图总数：{len(matched_spectra)}")

    # 打印未匹配的 CSV 条目
    unmatched = []
    for k, metas in query_map.items():
        for meta in metas:
            if not meta["matched"]:
                unmatched.append(meta)

    print(f"\n❌ 未匹配的 CSV 条目数量: {len(unmatched)}")
    for u in unmatched:
        print(u)


# 设置路径
csv_file = '/data2/jiangsiyu/project/Sample/1600/POS/new/3_P_finally_match.csv'
mgf_folders = [
    '/data2/jiangsiyu/project/Sample/1600/pos_split/filtered/1_P_mgf_filtered',
    '/data2/jiangsiyu/project/Sample/1600/pos_split/filtered/2_P_mgf_filtered',
    '/data2/jiangsiyu/project/Sample/1600/pos_split/filtered/3_P_mgf_filtered',
    '/data2/jiangsiyu/project/Sample/1600/pos_split/filtered/4_P_mgf_filtered',
    '/data2/jiangsiyu/project/Sample/1600/pos_split/filtered/5_P_mgf_filtered',
    '/data2/jiangsiyu/project/Sample/1600/pos_split/filtered/6_P_mgf_filtered',
    '/data2/jiangsiyu/project/Sample/1600/pos_split/filtered/7_P_mgf_filtered',
    '/data2/jiangsiyu/project/Sample/1600/pos_split/filtered/8_P_mgf_filtered',
    '/data2/jiangsiyu/project/Sample/1600/pos_split/filtered/9_P_mgf_filtered',
    '/data2/jiangsiyu/project/Sample/1600/pos_split/filtered/10_P_mgf_filtered',
    '/data2/jiangsiyu/project/Sample/1600/pos_split/filtered/11_P_mgf_filtered',
    '/data2/jiangsiyu/project/Sample/1600/pos_split/filtered/12_P_mgf_filtered',
]
output_mgf = '/data2/jiangsiyu/project/Sample/1600/POS/new/4_P_output.mgf'

# 执行
extract_spectra_with_metadata(csv_file, mgf_folders, output_mgf)
