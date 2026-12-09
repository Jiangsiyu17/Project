import os

# =========================
# 参数设置（只改这里）
# =========================
INPUT_FILES = [
    # "/data2/jiangsiyu/project/1_sample_20251127/20260317kangzhongliu/all_sample_score_0_1_0.7.mgf",
    "/data2/jiangsiyu/project/Sample/20260529_sample_new/1_all_sample_score_0.7_new_clean.mgf",
]

OUTPUT_FILES = [
    # "/data2/jiangsiyu/project/1_sample_20251127/20260317kangzhongliu/all_sample_score_0_1_0.7_clean.mgf",
    "/data2/jiangsiyu/project/Sample/20260529_sample_new/2_all_sample_score_0.7_new_clean.mgf",
]

INTENSITY_RATIO = 0.05  # 5%

# =========================
# 核心函数
# =========================
def clean_mgf_file(input_path, output_path, ratio=0.05):
    with open(input_path, "r") as f:
        lines = f.readlines()

    output_lines = []
    spectrum_block = []
    in_spectrum = False
    peaks = []

    for line in lines:
        line_strip = line.strip()

        if line_strip == "BEGIN IONS":
            in_spectrum = True
            spectrum_block = ["BEGIN IONS\n"]
            peaks = []

        elif line_strip == "END IONS":
            # 处理峰
            if peaks:
                max_intensity = max(i for _, i in peaks)
                threshold = max_intensity * ratio

                for mz, intensity in peaks:
                    if intensity >= threshold:
                        spectrum_block.append(f"{mz} {intensity}\n")

            spectrum_block.append("END IONS\n")
            output_lines.extend(spectrum_block)

            in_spectrum = False
            spectrum_block = []
            peaks = []

        elif in_spectrum:
            # 峰行
            if line_strip and line_strip[0].isdigit():
                try:
                    mz, intensity = line_strip.split()[:2]
                    peaks.append((mz, float(intensity)))
                except ValueError:
                    pass
            else:
                # metadata 行直接保留
                spectrum_block.append(line)

        else:
            output_lines.append(line)

    with open(output_path, "w") as f:
        f.writelines(output_lines)

    print(f"✅ Cleaned MGF saved to: {output_path}")


# =========================
# 主程序
# =========================
if __name__ == "__main__":
    assert len(INPUT_FILES) == len(OUTPUT_FILES), "输入和输出文件数量必须一致"

    for in_file, out_file in zip(INPUT_FILES, OUTPUT_FILES):
        print(f"Processing: {in_file}")
        os.makedirs(os.path.dirname(out_file), exist_ok=True)
        clean_mgf_file(in_file, out_file, INTENSITY_RATIO)

    print("🎉 两个 MGF 文件清理完成（0.5% 强度阈值）")
