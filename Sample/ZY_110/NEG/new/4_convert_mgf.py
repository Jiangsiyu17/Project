import os
import pandas as pd

def extract_spectra_with_metadata(csv_file, mgf_folder, output_mgf):
        # === 组织部位中英文对照表 ===
    tissue_translation = {
        "地上部分": "Aerial parts",
        "根": "Root",
        "根+地上": "Root and aerial parts",
        "根茎": "Rhizome",
        "果": "Fruit",
        "果实": "Fruit",
        "花": "Flower",
        "茎秆": "Stem",
        "皮": "Bark",
        "皮+枝干": "Bark and stem",
        "全株": "Whole plant",
        "藤茎": "Vine stem",
        "叶": "Leaf",
        "叶片": "Leaf",
        "枝叶": "Twig and leaf",
        "种子": "Seed"
    }

    # 读取 CSV 文件
    df = pd.read_csv(csv_file)

    # 确保包含必要的列
    required_columns = {
        'query_name', 'name', 'Chinese_name', 'Latin_name',
        'Tissue', 'precursor_mz', 'score', 'matched_spectrum_id'
    }
    if not required_columns.issubset(df.columns):
        raise ValueError(f"CSV 文件中必须包含 {required_columns} 字段")

    # 构建 query_name → metadata 映射
    query_to_metadata = {}
    for _, row in df.iterrows():
        tissue = str(row['Tissue'])
        tissue_en = tissue_translation.get(tissue, tissue)  # 转成英文（找不到就保留原文）

        # ★★★ 清洗 CSV 的 query_name，将 "" 替换成 " ★★★
        clean_query = row['query_name'].replace('""', '"').strip()

        metadata = {
            'name': row['name'],
            'Chinese_name': row['Chinese_name'],
            'Latin_name': row['Latin_name'],
            'Tissue': tissue_en,
            'precursor_mz': f"{row['precursor_mz']:.3f}",
            'score': row['score'],
            'matched_spectrum_id': row['matched_spectrum_id']
        }
        query_to_metadata.setdefault(clean_query, []).append(metadata)

    matched_spectra = []

    # 遍历 MGF 文件夹
    for mgf_file in os.listdir(mgf_folder):
        if not mgf_file.endswith('.mgf'):
            continue

        mgf_path = os.path.join(mgf_folder, mgf_file)

        with open(mgf_path, 'r') as f:
            spectrum = []
            current_title = None

            for line in f:
                line = line.strip()

                if line.startswith('BEGIN IONS'):
                    spectrum = ['BEGIN IONS']

                elif line.startswith('TITLE='):
                    current_title = line.split('=', 1)[1].strip()
                    spectrum.append(line)

                elif line.startswith('END IONS'):
                    spectrum.append('END IONS')

                    # ★★★ TITLE 完全比对清洗后的 CSV query_name ★★★
                    if current_title in query_to_metadata:
                        for metadata in query_to_metadata[current_title]:
                            spectrum_copy = spectrum.copy()
                            spectrum_copy.insert(1, f"STANDARD={metadata['name']}")
                            spectrum_copy.insert(2, f"Chinese_name={metadata['Chinese_name']}")
                            spectrum_copy.insert(3, f"Latin_name={metadata['Latin_name']}")
                            spectrum_copy.insert(4, f"Tissue={metadata['Tissue']}")
                            spectrum_copy.insert(5, f"PRECURSOR_MZ={metadata['precursor_mz']}")
                            spectrum_copy.insert(6, f"SCORE={metadata['score']}")
                            spectrum_copy.insert(7, f"matched_spectrum_id={metadata['matched_spectrum_id']}")
                            matched_spectra.append("\n".join(spectrum_copy))

                else:
                    spectrum.append(line)

    # 输出新的 MGF 文件
    with open(output_mgf, 'w') as out_f:
        out_f.write("\n".join(matched_spectra))

    print(f"已生成包含匹配结果的 MGF 文件: {output_mgf}")

# 设置路径
csv_file = '/data2/jiangsiyu/project/Sample/ZY_110/NEG/new/3_N_finally_match.csv'
mgf_folder = '/data2/jiangsiyu/project/Sample/ZY_110/mgf/ZY_NEG_filtered'
output_mgf = '/data2/jiangsiyu/project/Sample/ZY_110/NEG/new/4_N_output.mgf'               

# 执行匹配和导出
extract_spectra_with_metadata(csv_file, mgf_folder, output_mgf)
