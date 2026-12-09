import pandas as pd
import re

def extract_inchikey_from_mgf(mgf_file):
    spectra = []
    current_spectrum = []
    inchikey_pattern = re.compile(r"INCHIKEY=(\S+)", re.IGNORECASE)

    with open(mgf_file, 'r') as f:
        for line in f:
            if line.startswith('BEGIN IONS'):
                current_spectrum = [line]

            elif line.startswith('END IONS'):
                current_spectrum.append(line)
                spectra.append(current_spectrum)
                current_spectrum = []

            else:
                current_spectrum.append(line)

    mgf_data = []

    for spectrum in spectra:

        inchikey = None

        for line in spectrum:

            match = inchikey_pattern.search(line)

            if match:
                inchikey = match.group(1)
                break

        mgf_data.append((inchikey, spectrum))

    return mgf_data


def match_and_export(table_file, mgf_file, output_file, unmatched_output_file):

    # ======================
    # 读取 CSV
    # ======================

    df = pd.read_csv(table_file)

    df['INCHIKEY'] = df['INCHIKEY'].fillna('')

    # 提取前14位
    df['INCHIKEY14'] = df['INCHIKEY'].str[:14]

    # 用 set 加速
    table_inchikey_set = set(df['INCHIKEY14'])

    print("CSV InChIKey 数量:", len(table_inchikey_set))


    # ======================
    # 读取 MGF
    # ======================

    mgf_data = extract_inchikey_from_mgf(mgf_file)

    matched_spectra = []
    mgf_inchikey14 = set()

    for inchikey, spectrum in mgf_data:

        if inchikey:

            key14 = inchikey[:14]

            mgf_inchikey14.add(key14)

            if key14 in table_inchikey_set:

                matched_spectra.append(spectrum)


    # ======================
    # 输出匹配谱图
    # ======================

    with open(output_file, 'w') as out:

        for spectrum in matched_spectra:

            out.writelines(spectrum)


    # ======================
    # 找未匹配的表格数据
    # ======================

    unmatched_rows = df[~df['INCHIKEY14'].isin(mgf_inchikey14)]

    unmatched_rows.to_csv(unmatched_output_file, index=False)


    # ======================
    # 打印统计
    # ======================

    print("MGF 总谱图:", len(mgf_data))
    print("匹配谱图:", len(matched_spectra))
    print("未匹配化合物:", len(unmatched_rows))

    print(f"\n匹配谱图已保存: {output_file}")
    print(f"未匹配表格已保存: {unmatched_output_file}")



# ======================
# 使用示例
# ======================

match_and_export(
    '/data2/jiangsiyu/project/antitumor_standards/npact/npact_data.csv',
    '/data2/jiangsiyu/project/antitumor_standards/nist_data/nist_pumhub/nist_positive_deduplicated.mgf',
    '/data2/jiangsiyu/project/antitumor_standards/nist_data/nist_pmhub_npact/P_npact_nist_pmhub.mgf',
    '/data2/jiangsiyu/project/antitumor_standards/nist_data/nist_pmhub_npact/P_Unmatched_table_data.csv'
)