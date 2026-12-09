from rdkit import Chem
from rdkit.Chem import inchi
import os


def smiles_to_inchikey_full(smiles):
    try:
        mol = Chem.MolFromSmiles(smiles)
        if mol is None:
            print(f"❌ RDKit 无法解析 SMILES: {smiles}")
            return None
        return inchi.MolToInchiKey(mol)
    except Exception as e:
        print(f"⚠ 转换失败: {smiles}")
        print("RDKit 错误:", e)
        return None


def add_inchikey_after_smiles_and_drop_unknown(input_mgf, output_mgf):
    if not os.path.exists(input_mgf):
        print(f"❌ 输入不存在：{input_mgf}")
        return 0

    with open(input_mgf, "r") as f:
        lines = f.readlines()

    new_lines = []
    block = []
    in_block = False

    unknown_count = 0
    kept_count = 0

    for line in lines:

        if line.strip() == "BEGIN IONS":
            in_block = True
            block = [line]
            continue

        if line.strip() == "END IONS":
            block.append(line)
            in_block = False

            smiles = None
            new_block = []
            drop_this_block = False

            # 1️⃣ 找 SMILES
            for l in block:
                if l.lower().startswith("smiles="):
                    smiles = l.strip().split("=", 1)[1].strip()

            # 2️⃣ 重写 block
            for l in block:
                # 跳过旧 INCHIKEY
                if l.lower().startswith("inchikey="):
                    continue

                new_block.append(l)

                if l.lower().startswith("smiles="):
                    if smiles:
                        smiles_clean = smiles.replace(" ", "").strip()
                        inchikey = smiles_to_inchikey_full(smiles_clean)

                        if inchikey:
                            print(f"✔ {smiles_clean} → {inchikey}")
                            new_block.append(f"INCHIKEY={inchikey}\n")
                        else:
                            print(f"🗑 删除谱图（UNKNOWN）: {smiles_clean}")
                            unknown_count += 1
                            drop_this_block = True
                            break
                    else:
                        print("🗑 删除谱图（无 SMILES）")
                        unknown_count += 1
                        drop_this_block = True
                        break

            # 3️⃣ 是否保留该谱图
            if not drop_this_block:
                new_lines.extend(new_block)
                kept_count += 1

            continue

        if in_block:
            block.append(line)
        else:
            new_lines.append(line)

    with open(output_mgf, "w") as f:
        f.writelines(new_lines)

    print("\n==============================")
    print(f"✅ 输出文件：{output_mgf}")
    print(f"🧪 保留谱图数量：{kept_count}")
    print(f"🗑 删除 UNKNOWN 谱图数量：{unknown_count}")
    print("==============================")

    return unknown_count


# =============== 批量处理 ===============
input_mgf_list = [
    "/data2/jiangsiyu/project/antitumor_standards/standard/1_N.mgf",
    "/data2/jiangsiyu/project/antitumor_standards/standard/1_P.mgf"
]

total_unknown = 0

for mgf in input_mgf_list:
    output_mgf = mgf.replace(".mgf", "_with_inchikey_drop_unknown.mgf")
    total_unknown += add_inchikey_after_smiles_and_drop_unknown(mgf, output_mgf)

print(f"\n🚨 总删除 UNKNOWN 谱图数量：{total_unknown}")
