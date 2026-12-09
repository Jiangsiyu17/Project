import pandas as pd
import re

def extract_inchikey_from_mgf(mgf_file):
    spectra = []
    current_spectrum = []
    inchikey_pattern = re.compile(r"INCHIKEY=(\S+)")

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
    # 读取CSV表格，确保INCHIKEY列存在并处理空值
    df = pd.read_csv(table_file)
    df['INCHIKEY'] = df['INCHIKEY'].fillna('')

    # 提取MGF中的INCHIKEY信息
    mgf_data = extract_inchikey_from_mgf(mgf_file)

    # 获取所有表格中的INCHIKEY列表
    inchi_keys_in_table = df['INCHIKEY'].tolist()

    # 提取MGF中的所有INCHIKEY
    inchi_keys_in_mgf = [inchikey for inchikey, _ in mgf_data]

    # 找出没有匹配到谱图的INCHIKEY值
    unmatched_inchi_keys = [inchikey for inchikey in inchi_keys_in_table if inchikey not in inchi_keys_in_mgf]

    # 获取表格中INCHIKEY没有匹配到谱图的行
    unmatched_rows = df[df['INCHIKEY'].isin(unmatched_inchi_keys)]

    # 匹配并保存符合条件的谱图
    with open(output_file, 'w') as out:
        for inchikey, spectrum in mgf_data:
            if inchikey and inchikey in inchi_keys_in_table:
                out.writelines(spectrum)

    # 保存未匹配的行到CSV文件
    unmatched_rows.to_csv(unmatched_output_file, index=False)

    print(f"匹配完成，结果已保存至 {output_file}")
    print(f"未匹配的表格数据已保存至 {unmatched_output_file}")

# 使用示例
match_and_export(
    '/data2/jiangsiyu/project/Anti-tumor_natural_products/npact/npact_data.csv', 
    '/data2/jiangsiyu/project/Anti-tumor_natural_products/nist_data/references_spectrums_positive.mgf', 
    '/data2/jiangsiyu/project/Anti-tumor_natural_products/npact/P/P_matched_output.mgf', 
    '/data2/jiangsiyu/project/Anti-tumor_natural_products/npact/P/P_Unmatched_table_data.csv'
)
