
import re
import os

def process_mgf_file(input_path, output_path):
    with open(input_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    spectra = []
    spectrum = []
    deleted_count = 0
    modified_count = 0
    added_ionmode_count = 0

    def extract_metadata(spectrum_lines):
        meta = {}
        for line in spectrum_lines:
            if '=' in line:
                key, val = line.strip().split('=', 1)
                meta[key.strip().upper()] = val.strip()
        return meta

    for line in lines:
        if line.strip() == "BEGIN IONS":
            spectrum = [line]
        elif line.strip() == "END IONS":
            spectrum.append(line)

            metadata = extract_metadata(spectrum)
            standard = metadata.get("STANDARD", "").lower()
            chinese_name = metadata.get("CHINESE_NAME", "").lower()

            # 删除无效谱图
            if standard == 'nan' or chinese_name == 'nan':
                deleted_count += 1
                continue

            modified = False
            new_spectrum = []
            has_ionmode = False

            for l in spectrum:
                upper_l = l.upper()
                # 修改 DATABASE 字段
                if upper_l.startswith("DATABASE="):
                    val = l.strip().split('=', 1)[1].strip()
                    if val == "In-House":
                        new_spectrum.append("DATABASE=ATNP\n")
                        modified = True
                    elif val.lower() == "nist":
                        new_spectrum.append("DATABASE=NIST\n")
                        modified = True
                    else:
                        new_spectrum.append(l)
                elif upper_l.startswith("IONMODE="):
                    has_ionmode = True
                    new_spectrum.append(l)
                else:
                    new_spectrum.append(l)

            # 如果没有 IONMODE 字段，尝试添加
            if not has_ionmode:
                title_line = next((l for l in new_spectrum if l.upper().startswith("TITLE=")), None)
                ionmode = None
                if title_line:
                    title = title_line.split("=", 1)[1].lower()
                    if "_n" in title:
                        ionmode = "negative"
                    elif "_p" in title:
                        ionmode = "positive"
                    elif "negative" in title:
                        ionmode = "negative"
                    elif "positive" in title:
                        ionmode = "positive"
                if ionmode:
                    # 添加到 title 后面
                    result = []
                    for l in new_spectrum:
                        result.append(l)
                        if l.upper().startswith("TITLE="):
                            result.append(f"IONMODE={ionmode}\n")
                            added_ionmode_count += 1
                            modified = True
                    new_spectrum = result

            if modified:
                modified_count += 1

            spectra.append(new_spectrum)
        else:
            spectrum.append(line)

    with open(output_path, 'w', encoding='utf-8') as out:
        for s in spectra:
            out.writelines(s)

    print(f"处理完成 ✅")
    print(f"删除无效谱图数：{deleted_count}")
    print(f"修改 DATABASE 字段或添加 IONMODE 的谱图数：{modified_count}")
    print(f"添加 IONMODE 的谱图数：{added_ionmode_count}")
    print(f"最终保留谱图数：{len(spectra)}")


# 示例调用
input_mgf = "/data2/jiangsiyu/project/ALL_data/1_2_all_data_output.mgf"
output_mgf = "/data2/jiangsiyu/project/ALL_data/1_3_all_data_output.mgf"
process_mgf_file(input_mgf, output_mgf)
