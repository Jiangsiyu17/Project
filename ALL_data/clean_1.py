# import re
# import os

# def clean_standard_name(value):
#     # 去除编号前缀，例如 FIO00067、FFF001、BML01060 等
#     value = re.sub(r'^(FIO\d+|FFF\d+|BML\d+)\s*', '', value)

#     # 去除中文及前面的空格（包括无空格的）
#     value = re.sub(r'\s*[\u4e00-\u9fff]+.*$', '', value)

#     return value.strip()

# def clean_mgf_file(input_path):
#     output_path = input_path.replace('.mgf', '_cleaned.mgf')

#     with open(input_path, 'r', encoding='utf-8') as infile, \
#          open(output_path, 'w', encoding='utf-8') as outfile:

#         for line in infile:
#             if line.startswith("STANDARD="):
#                 content = line[len("STANDARD="):].strip()
#                 cleaned = clean_standard_name(content)
#                 outfile.write(f"STANDARD={cleaned}\n")
#             else:
#                 outfile.write(line)

#     print(f"✅ 文件处理完成: {output_path}")

# # 替换为你自己的单个 MGF 文件路径
# mgf_file = "/data2/jiangsiyu/project/ALL_data/1_all_data.mgf"
# clean_mgf_file(mgf_file)

# clean_sample_library.py


import os
from matchms.importing import load_from_mgf
from matchms.exporting import save_as_mgf
from matchms.similarity import CosineGreedy
from matchms.filtering import default_filters
from matchms import Spectrum
from collections import defaultdict
from tqdm import tqdm

def spectrum_key(spectrum):
    meta = spectrum.metadata
    # 不区分大小写访问metadata
    meta_lower = {k.lower(): v for k, v in meta.items()}
    standard = str(meta_lower.get("standard", "")).strip().lower()
    chinese_name = str(meta_lower.get("chinese_name", "")).strip().lower()
    latin_name = str(meta_lower.get("latin_name", "")).strip().lower()
    smiles = str(meta_lower.get("smiles", "")).strip().lower()
    return (standard, chinese_name, latin_name, smiles)

def get_peaks_key(spectrum):
    """用于判断谱图峰值是否相同"""
    if not isinstance(spectrum.peaks, tuple) or len(spectrum.peaks) != 2:
        return ""
    mzs, intensities = spectrum.peaks
    peaks = list(zip(mzs, intensities))
    # 保留小数点后4位并排序
    peaks_rounded = sorted([(round(mz, 4), round(intensity, 4)) for mz, intensity in peaks])
    return str(peaks_rounded)

def remove_duplicate_spectra(input_file, output_file):
    print(f"读取 MGF 文件: {input_file}")
    spectra = list(load_from_mgf(input_file))
    print(f"共载入谱图数: {len(spectra)}")

    # 先按四字段分组
    grouped_spectra = defaultdict(list)
    for spec in spectra:
        grouped_spectra[spectrum_key(spec)].append(spec)
    print(f"根据 four-key 字段分组后的组数: {len(grouped_spectra)}")

    filtered_spectra = []

    for key, group in tqdm(grouped_spectra.items()):
        if len(group) == 1:
            filtered_spectra.append(group[0])
            continue

        # 去除峰值重复的谱图
        seen_peaks = set()
        unique_spectra = []
        for spec in group:
            pkey = get_peaks_key(spec)
            if pkey not in seen_peaks:
                seen_peaks.add(pkey)
                unique_spectra.append(spec)

        if len(unique_spectra) == 1:
            filtered_spectra.append(unique_spectra[0])
            continue

        # 如果还有多个，按 Cosine 相似度只保留一个代表谱图
        similarity_measure = CosineGreedy(tolerance=0.1)

        best_spec = unique_spectra[0]
        best_score = 0.0

        for i in range(len(unique_spectra)):
            spec1 = unique_spectra[i]
            score_sum = 0.0
            count = 0

            for j in range(len(unique_spectra)):
                if i == j:
                    continue
                spec2 = unique_spectra[j]
                score = similarity_measure.pair(spec1, spec2).score
                if score is not None:
                    score_sum += score
                    count += 1

            avg_score = score_sum / count if count > 0 else 0.0
            if avg_score > best_score:
                best_spec = spec1
                best_score = avg_score

        filtered_spectra.append(best_spec)

    print(f"去重后剩余谱图数: {len(filtered_spectra)}")
    save_as_mgf(filtered_spectra, output_file)
    print(f"已保存去重后的 MGF 文件至: {output_file}")

if __name__ == "__main__":
    input_file = "/data2/jiangsiyu/project/ALL_data/1_all_data_cleaned.mgf"
    output_file = "/data2/jiangsiyu/project/ALL_data/1_all_data_output.mgf"
    remove_duplicate_spectra(input_file, output_file)
