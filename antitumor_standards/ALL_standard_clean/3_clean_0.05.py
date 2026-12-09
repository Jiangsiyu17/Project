#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import re

# =========================
# 参数设置（只改这里）
# =========================
INPUT_FILES = [
    "/data2/jiangsiyu/project/antitumor_standards/ALL_standard_clean/N_noisy_clean_deduplicated.mgf",
    "/data2/jiangsiyu/project/antitumor_standards/ALL_standard_clean/P_noisy_clean_deduplicated.mgf",
]

OUTPUT_FILES = [
    "/data2/jiangsiyu/project/antitumor_standards/ALL_standard_clean/3_N_noisy_clean_deduplicated.mgf",
    "/data2/jiangsiyu/project/antitumor_standards/ALL_standard_clean/3_P_noisy_clean_deduplicated.mgf",
]

INTENSITY_RATIO = 0.05  # 5%

TARGET_FIELDS = (
    "STANDARD",
    "TITLE",
    "COMPOUND_NAME",
    "NAME",
)


# =========================
# 工具函数
# =========================
def remove_chinese(text):
    """删除从第一个中文字符开始的所有内容"""
    match = re.search(r'[\u4e00-\u9fff]', text)
    if match:
        return text[:match.start()].rstrip()
    return text


def clean_metadata_line(line):
    """
    处理 metadata：
    1. 去引号
    2. 去中文尾部
    """
    if "=" in line:
        field, value = line.split("=", 1)
        field = field.strip()

        if field in TARGET_FIELDS:
            value = value.strip().strip('"')
            value = remove_chinese(value)
            return f"{field}={value}\n"

    return line


def is_peak_line(line):
    """判断是否为峰行"""
    line = line.strip()
    if not line:
        return False
    return line[0].isdigit()


#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import re

# =========================
# 参数设置（只改这里）
# =========================
INPUT_FILES = [
    "/data2/jiangsiyu/project/antitumor_standards/ALL_standard_clean/N_noisy_clean_deduplicated.mgf",
    "/data2/jiangsiyu/project/antitumor_standards/ALL_standard_clean/P_noisy_clean_deduplicated.mgf",
]

OUTPUT_FILES = [
    "/data2/jiangsiyu/project/antitumor_standards/ALL_standard_clean/3_N_noisy_clean_deduplicated.mgf",
    "/data2/jiangsiyu/project/antitumor_standards/ALL_standard_clean/3_P_noisy_clean_deduplicated.mgf",
]

INTENSITY_RATIO = 0.05  # 5%

TARGET_FIELDS = (
    "STANDARD",
    "TITLE",
    "COMPOUND_NAME",
    "NAME",
)


# =========================
# 工具函数
# =========================
def remove_chinese(text):
    """删除从第一个中文字符开始的所有内容"""
    match = re.search(r'[\u4e00-\u9fff]', text)
    if match:
        return text[:match.start()].rstrip()
    return text


def clean_metadata_line(line):
    """
    处理 metadata：
    1. 去引号
    2. 去中文尾部
    """
    if "=" in line:
        field, value = line.split("=", 1)
        field = field.strip()

        if field in TARGET_FIELDS:
            value = value.strip().strip('"')
            value = remove_chinese(value)
            return f"{field}={value}\n"

    return line


def is_peak_line(line):
    """判断是否为峰行"""
    line = line.strip()
    if not line:
        return False
    return line[0].isdigit()


def normalize_spectrum_metadata(spectrum_block):
    """
    保证：
    1. 必须存在 COMPOUND_NAME，否则丢弃
    2. TITLE 与 COMPOUND_NAME 内容一致
    """

    compound_name = None
    new_block = []
    inserted = False

    # 先提取 compound_name
    for line in spectrum_block:
        if line.startswith("COMPOUND_NAME="):
            compound_name = line.split("=", 1)[1].strip()
            break

    # 没有 COMPOUND_NAME -> 丢弃
    if not compound_name:
        return None

    for line in spectrum_block:
        if line.startswith("TITLE="):
            new_block.append(f"TITLE={compound_name}\n")
            inserted = True

        elif line.startswith("COMPOUND_NAME="):
            new_block.append(f"COMPOUND_NAME={compound_name}\n")

            if not inserted:
                new_block.append(f"TITLE={compound_name}\n")
                inserted = True

        else:
            new_block.append(line)

    # 极少数：有 COMPOUND_NAME 但循环中没插入 TITLE
    if not inserted:
        new_block.insert(1, f"TITLE={compound_name}\n")

    return new_block


def write_spectrum(out_f, spectrum_block, peaks, ratio):
    """写入单条谱图"""

    if not spectrum_block:
        return False

    spectrum_block = normalize_spectrum_metadata(spectrum_block)

    # 没有 COMPOUND_NAME -> 丢弃
    if spectrum_block is None:
        return False

    for line in spectrum_block:
        out_f.write(line)

    if peaks:
        max_intensity = max(i for _, i in peaks)
        threshold = max_intensity * ratio

        for mz, intensity in peaks:
            if intensity >= threshold:
                out_f.write(f"{mz} {intensity}\n")

    out_f.write("END IONS\n")
    return True


# =========================
# 核心函数
# =========================
def clean_mgf_file(input_path, output_path, ratio=0.05):
    kept = 0
    removed = 0

    with open(input_path, "r", encoding="utf-8") as fin, \
         open(output_path, "w", encoding="utf-8") as fout:

        in_spectrum = False
        spectrum_block = []
        peaks = []

        for line in fin:
            line_strip = line.strip()

            # 谱图开始
            if line_strip == "BEGIN IONS":
                in_spectrum = True
                spectrum_block = ["BEGIN IONS\n"]
                peaks = []
                continue

            # 谱图结束
            if line_strip == "END IONS":
                success = write_spectrum(fout, spectrum_block, peaks, ratio)

                if success:
                    kept += 1
                else:
                    removed += 1

                in_spectrum = False
                spectrum_block = []
                peaks = []
                continue

            # 谱图内部
            if in_spectrum:
                if is_peak_line(line):
                    parts = line_strip.split()
                    if len(parts) >= 2:
                        try:
                            mz = parts[0]
                            intensity = float(parts[1])
                            peaks.append((mz, intensity))
                        except ValueError:
                            pass
                else:
                    spectrum_block.append(clean_metadata_line(line))

            # 谱图外部
            else:
                fout.write(clean_metadata_line(line))

    print(f"✔ 已处理：{input_path} → {output_path}")
    print(f"   保留谱图：{kept}")
    print(f"   删除谱图（无 COMPOUND_NAME）：{removed}")


# =========================
# 主程序
# =========================
if __name__ == "__main__":
    assert len(INPUT_FILES) == len(OUTPUT_FILES), "输入和输出文件数量必须一致"

    for in_file, out_file in zip(INPUT_FILES, OUTPUT_FILES):
        print(f"Processing: {in_file}")
        os.makedirs(os.path.dirname(out_file), exist_ok=True)
        clean_mgf_file(in_file, out_file, INTENSITY_RATIO)

    print(f"🎉 MGF 清理完成（峰强度阈值：{INTENSITY_RATIO * 100:.1f}%）")
