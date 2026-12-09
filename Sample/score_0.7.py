def filter_mgf_by_score(input_mgf, output_mgf, score_threshold=0.7):
    """
    筛选MGF文件中SCORE大于阈值的谱图，并写入新的MGF文件

    :param input_mgf: 输入MGF文件路径
    :param output_mgf: 输出MGF文件路径
    :param score_threshold: SCORE阈值
    """
    filtered_spectra = []
    with open(input_mgf, 'r', encoding='utf-8') as f:
        spectrum = []
        score = None
        for line in f:
            line = line.strip()
            if line == "BEGIN IONS":
                spectrum = [line]
                score = None
            elif line.startswith("SCORE="):
                score = float(line.split("=")[1])
                spectrum.append(line)
            elif line == "END IONS":
                spectrum.append(line)
                if score is not None and score > score_threshold:
                    filtered_spectra.append(spectrum)
            else:
                spectrum.append(line)

    # 写入新的MGF文件
    with open(output_mgf, 'w', encoding='utf-8') as f:
        for spec in filtered_spectra:
            f.write("\n".join(spec) + "\n")

if __name__ == "__main__":
    input_file = "/data2/jiangsiyu/project/Sample/20260529_sample_new/all_sample_score_0_1_new.mgf"   # 替换为你的输入文件
    output_file = "/data2/jiangsiyu/project/Sample/20260529_sample_new/all_sample_score_0.7_new.mgf"  # 输出文件名
    filter_mgf_by_score(input_file, output_file, score_threshold=0.7)
    print(f"筛选完成，结果已保存至 {output_file}")
