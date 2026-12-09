from pathlib import Path
from rdkit import Chem


def smiles_to_inchikey(smiles):
    """根据 SMILES 生成 InChIKey"""
    if not smiles:
        return ""

    try:
        mol = Chem.MolFromSmiles(smiles)
        if mol is None:
            return ""
        return Chem.MolToInchiKey(mol)
    except Exception:
        return ""


def parse_mgf(file_path):
    """按谱图块读取 MGF"""
    with open(file_path, "r", encoding="utf-8") as f:
        block = []
        for line in f:
            if line.strip() == "BEGIN IONS":
                block = [line]
            elif line.strip() == "END IONS":
                block.append(line)
                yield block
                block = []
            elif block:
                block.append(line)


def process_spectrum(block):
    """
    给谱图加 INCHIKEY，并返回 ionmode
    """
    ionmode = ""
    smiles = ""

    for line in block:
        if "=" in line:
            key, value = line.strip().split("=", 1)
            key_upper = key.upper()

            if key_upper == "IONMODE":
                ionmode = value.strip().lower()

            elif key_upper == "SMILES":
                smiles = value.strip()

    inchikey = smiles_to_inchikey(smiles)

    new_block = []
    inserted = False

    for line in block:
        new_block.append(line)

        if line.startswith("SMILES="):
            inserted = True
            if inchikey:
                new_block.append(f"INCHIKEY={inchikey}\n")
            else:
                new_block.append("INCHIKEY=\n")

    # 如果没有 SMILES 字段，则不插入
    return ionmode, new_block


def split_mgf(input_file):
    input_path = Path(input_file)

    pos_file = input_path.with_name(input_path.stem + "_positive.mgf")
    neg_file = input_path.with_name(input_path.stem + "_negative.mgf")

    pos_count = 0
    neg_count = 0
    skipped = 0

    with open(pos_file, "w", encoding="utf-8") as f_pos, \
         open(neg_file, "w", encoding="utf-8") as f_neg:

        for block in parse_mgf(input_file):
            try:
                ionmode, new_block = process_spectrum(block)

                if ionmode == "negative":
                    f_neg.writelines(new_block)
                    neg_count += 1
                else:
                    f_pos.writelines(new_block)
                    pos_count += 1

            except Exception as e:
                skipped += 1
                print(f"跳过一条错误谱图: {e}")

    print("处理完成")
    print(f"positive: {pos_count}")
    print(f"negative: {neg_count}")
    print(f"skipped: {skipped}")
    print(f"输出文件：")
    print(pos_file)
    print(neg_file)


if __name__ == "__main__":
    input_file = "/data2/jiangsiyu/project/antitumor_standards/MoNA/MoNA-export-LC-MS_Spectra.mgf"   # 改成你的文件名
    split_mgf(input_file)