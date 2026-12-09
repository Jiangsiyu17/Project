def parse_mgf(file_path):
    """解析MGF文件为谱图列表，每个谱图为一组字符串列表"""
    spectra = []
    with open(file_path, 'r', encoding='utf-8') as f:
        spectrum = []
        for line in f:
            line = line.strip()
            if line == "BEGIN IONS":
                spectrum = [line]
            elif line == "END IONS":
                spectrum.append(line)
                spectra.append(spectrum)
                spectrum = []
            elif spectrum:
                spectrum.append(line)
    return spectra


def extract_metadata(spectrum_lines):
    """从谱图中提取metadata字典"""
    metadata = {}
    for line in spectrum_lines:
        if "=" in line:
            key, value = line.split("=", 1)
            metadata[key.strip().upper()] = value.strip()
    return metadata


def write_mgf(spectra_lines, output_path):
    """将谱图写入MGF文件"""
    with open(output_path, 'w', encoding='utf-8') as f:
        for spectrum in spectra_lines:
            f.write("\n".join(spectrum) + "\n")


def main(mgf1_path, mgf2_path):
    # 解析两个MGF文件
    lib_spectra = parse_mgf(mgf1_path)
    query_spectra = parse_mgf(mgf2_path)

    # ======================================================
    # 1️⃣ 构建 STANDARD_ID → {SMILES, DATABASE} 映射（来自 mgf1）
    # ======================================================
    id_to_info = {}

    for spec in lib_spectra:
        meta = extract_metadata(spec)

        standard_id = meta.get("STANDARD_ID", "").strip()
        smiles = meta.get("SMILES", "")
        database = meta.get("DATABASE", "")

        if standard_id:
            id_to_info[standard_id] = {
                "smiles": smiles,
                "database": database
            }

    # ======================================================
    # 2️⃣ 遍历 mgf2，用 MATCHED_SPECTRUM_ID 匹配
    # ======================================================
    updated_spectra = []

    for spec in query_spectra:
        meta = extract_metadata(spec)

        matched_id = meta.get("MATCHED_SPECTRUM_ID", "").strip()

        new_spec = []
        inserted = False

        for line in spec:
            # 🚫 跳过旧的字段（实现“覆盖”而不是“追加”）
            if line.startswith(("SMILES=", "DATABASE=", "IONMODE=")):
                continue

            # 在 TITLE 行之前插入新的注释
            if not inserted and line.startswith("TITLE="):

                if matched_id and matched_id in id_to_info:
                    info = id_to_info[matched_id]

                    if info["smiles"]:
                        new_spec.append(f"SMILES={info['smiles']}")
                    if info["database"]:
                        new_spec.append(f"DATABASE={info['database']}")


                # 🔥 新增 — 在 SMILES 后插入 IONMODE=negative
                new_spec.append("IONMODE=positive")

                inserted = True

            new_spec.append(line)

        updated_spectra.append(new_spec)

    # 覆盖写回 mgf2
    write_mgf(updated_spectra, mgf2_path)

    print(f"SMILES / DATABASE / IONMODE 已写入原文件: {mgf2_path}")

if __name__ == "__main__":
    mgf1_path = "/data2/jiangsiyu/project/antitumor_standards/ALL_standard_clean/2/1_P_noisy_clean_deduplicated_filtered.mgf"  # 标品库路径
    mgf2_path = "/data2/jiangsiyu/project/Sample/56_thymelaeaceae/new/4_P_output.mgf"      # 查询谱图路径

    main(mgf1_path, mgf2_path)
