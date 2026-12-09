import json


def extract_metadata(meta_list, key):
    """从 metaData 里提取字段"""
    if not meta_list:
        return None
    for item in meta_list:
        if item.get("name", "").lower() == key.lower():
            return item.get("value")
    return None


def get_adduct(meta_list, adduct_name):
    """获取加合物质量"""
    if not meta_list:
        return None
    for item in meta_list:
        if item.get("name") == adduct_name:
            return item.get("value")
    return None


def parse_spectrum(spectrum_str):
    """解析 m/z:intensity"""
    peaks = []
    if not spectrum_str:
        return peaks

    for pair in spectrum_str.strip().split():
        try:
            mz, intensity = pair.split(":")
            peaks.append((float(mz), float(intensity)))
        except:
            continue
    return peaks


def process_one_record(data, out):
    """处理单条记录"""
    try:
        compounds = data.get("compound", [])
        if not compounds:
            return

        compound = compounds[0]

        # ---------- 基本信息 ----------
        name = compound.get("names", [{}])[0].get("name", "Unknown")
        compound_meta = compound.get("metaData", [])

        smiles = extract_metadata(compound_meta, "SMILES")
        formula = extract_metadata(compound_meta, "molecular formula")

        # ---------- MS信息 ----------
        meta = data.get("metaData", [])
        ionmode = extract_metadata(meta, "ionization mode")
        rt = extract_metadata(meta, "retention time")

        # ---------- PEPMASS ----------
        pepmass = None
        if ionmode and ionmode.lower() == "negative":
            pepmass = get_adduct(compound_meta, "[M-H]-")
        else:
            pepmass = get_adduct(compound_meta, "[M+H]+")

        if pepmass is None:
            pepmass = extract_metadata(meta, "exact mass")

        # ---------- 谱图 ----------
        peaks = parse_spectrum(data.get("spectrum", ""))

        if not peaks:
            return  # 没谱图就跳过

        # ---------- 写入MGF ----------
        out.write("BEGIN IONS\n")
        out.write(f"TITLE={name}\n")

        if pepmass:
            out.write(f"PEPMASS={pepmass}\n")

        if ionmode:
            out.write(f"IONMODE={ionmode}\n")

        if rt:
            try:
                rt_sec = float(rt.split()[0]) * 60
                out.write(f"RTINSECONDS={rt_sec:.2f}\n")
            except:
                pass

        if smiles:
            out.write(f"SMILES={smiles}\n")

        if formula:
            out.write(f"FORMULA={formula}\n")

        if data.get("id"):
            out.write(f"SCANS={data['id']}\n")

        # peaks
        for mz, intensity in peaks:
            out.write(f"{mz} {intensity}\n")

        out.write("END IONS\n\n")

    except Exception as e:
        print("跳过一条错误数据:", e)


def json_to_mgf(input_json, output_mgf):
    with open(input_json, "r", encoding="utf-8") as f:
        data = json.load(f)

    with open(output_mgf, "w", encoding="utf-8") as out:

        # ✅ 情况1：整个文件是 list
        if isinstance(data, list):
            for record in data:
                process_one_record(record, out)

        # ✅ 情况2：只有一条（你刚刚那种）
        elif isinstance(data, dict):
            process_one_record(data, out)

        else:
            print("未知JSON结构")


# ===== 使用 =====
json_to_mgf("/data2/jiangsiyu/project/antitumor_standards/MoNA/MoNA-export-LC-MS_Spectra.json", 
            "/data2/jiangsiyu/project/antitumor_standards/MoNA/MoNA-export-LC-MS_Spectra.mgf")