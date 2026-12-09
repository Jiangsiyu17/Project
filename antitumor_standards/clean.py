# import os
# from matchms.importing import load_from_mgf
# from matchms.exporting import save_as_mgf
# from matchms.similarity import CosineGreedy
# from matchms import Spectrum
# from collections import defaultdict
# from tqdm import tqdm

# def spectrum_key(spectrum):
#     meta = spectrum.metadata
#     meta_lower = {k.lower(): v for k, v in meta.items()}
#     title = str(meta_lower.get("title", "")).strip().lower()
#     compound_name = str(meta_lower.get("compound_name", "")).strip().lower()
#     smiles = str(meta_lower.get("smiles", "")).strip().lower()
#     return (title, compound_name, smiles)

# def get_peaks_key(spectrum):
#     if not isinstance(spectrum.peaks, tuple) or len(spectrum.peaks) != 2:
#         return ""
#     mzs, intensities = spectrum.peaks
#     peaks = list(zip(mzs, intensities))
#     peaks_rounded = sorted([(round(mz, 4), round(intensity, 4)) for mz, intensity in peaks])
#     return str(peaks_rounded)

# def remove_duplicate_spectra(input_file, output_file):
#     print(f"读取 MGF 文件: {input_file}")
#     spectra = list(load_from_mgf(input_file))
#     print(f"共载入谱图数: {len(spectra)}")

#     grouped_spectra = defaultdict(list)
#     for spec in spectra:
#         grouped_spectra[spectrum_key(spec)].append(spec)
#     print(f"根据 key (title, compound_name, smiles) 分组后的组数: {len(grouped_spectra)}")

#     filtered_spectra = []

#     for key, group in tqdm(grouped_spectra.items()):
#         if len(group) == 1:
#             filtered_spectra.append(group[0])
#             continue

#         seen_peaks = set()
#         unique_spectra = []
#         for spec in group:
#             pkey = get_peaks_key(spec)
#             if pkey not in seen_peaks:
#                 seen_peaks.add(pkey)
#                 unique_spectra.append(spec)

#         if len(unique_spectra) == 1:
#             filtered_spectra.append(unique_spectra[0])
#             continue

#         similarity_measure = CosineGreedy(tolerance=0.1)

#         best_spec = unique_spectra[0]
#         best_score = 0.0

#         for i in range(len(unique_spectra)):
#             spec1 = unique_spectra[i]
#             score_sum = 0.0
#             count = 0
#             for j in range(len(unique_spectra)):
#                 if i == j:
#                     continue
#                 spec2 = unique_spectra[j]
#                 score = similarity_measure.pair(spec1, spec2).score
#                 if score is not None:
#                     score_sum += score
#                     count += 1
#             avg_score = score_sum / count if count > 0 else 0.0
#             if avg_score > best_score:
#                 best_spec = spec1
#                 best_score = avg_score

#         filtered_spectra.append(best_spec)

#     print(f"去重后剩余谱图数: {len(filtered_spectra)}")
#     save_as_mgf(filtered_spectra, output_file)
#     print(f"已保存去重后的 MGF 文件至: {output_file}")

# if __name__ == "__main__":
#     input_file = "/data2/jiangsiyu/project/antitumor_standards/P_fixed_cleaned.mgf"
#     output_file = "/data2/jiangsiyu/project/antitumor_standards/2_P_fixed_cleaned.mgf"
#     remove_duplicate_spectra(input_file, output_file)


# -*- coding: utf-8 -*-
# 将缺失 COMPOUND_NAME 的谱图，补上该字段，其值与 TITLE 相同

def add_compound_name_to_mgf(input_path, output_path):
    with open(input_path, 'r', encoding='utf-8') as infile, open(output_path, 'w', encoding='utf-8') as outfile:
        spectrum_lines = []
        inside_spectrum = False

        for line in infile:
            stripped = line.strip()
            if stripped == "BEGIN IONS":
                inside_spectrum = True
                spectrum_lines = [line]
            elif stripped == "END IONS":
                spectrum_lines.append(line)
                # 检查是否有 COMPOUND_NAME 字段
                has_compound_name = any(l.strip().upper().startswith("COMPOUND_NAME=") for l in spectrum_lines)
                if not has_compound_name:
                    # 查找 TITLE 字段
                    title_line = next((l for l in spectrum_lines if l.strip().upper().startswith("TITLE=")), None)
                    if title_line:
                        title_value = title_line.strip().split("=", 1)[1]
                        # 插入 COMPOUND_NAME=... 在 TITLE 后面
                        new_lines = []
                        for l in spectrum_lines:
                            new_lines.append(l)
                            if l.strip().upper().startswith("TITLE="):
                                new_lines.append(f"COMPOUND_NAME={title_value}\n")
                        spectrum_lines = new_lines
                # 写入修改后的谱图
                outfile.writelines(spectrum_lines)
                inside_spectrum = False
                spectrum_lines = []
            elif inside_spectrum:
                spectrum_lines.append(line)
            else:
                # BEGIN IONS 之外的其他内容直接写入
                outfile.write(line)

    print(f"处理完成，结果保存为：{output_path}")


# ==== 你可以在这里修改输入和输出文件路径 ====
input_path = "/data2/jiangsiyu/project/antitumor_standards/3_P_fixed_cleaned.mgf"
output_path = "/data2/jiangsiyu/project/antitumor_standards/4_P_fixed_cleaned.mgf"

# 运行函数
add_compound_name_to_mgf(input_path, output_path)
