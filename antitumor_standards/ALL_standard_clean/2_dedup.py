#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from pathlib import Path
import tempfile
import os

from matchms.importing import load_from_mgf
from rdkit import Chem
from rdkit.Chem import inchi
from rdkit import RDLogger

RDLogger.DisableLog("rdApp.*")


# ===== 输入文件 =====
mgf_files = [
    "/data2/jiangsiyu/project/antitumor_standards/ALL_standard_clean/N_noisy_clean.mgf",
    "/data2/jiangsiyu/project/antitumor_standards/ALL_standard_clean/P_noisy_clean.mgf",
]


def normalize_pepmass(input_file):
    """
    清洗每条谱图：
    - 优先使用 PEPMASS
    - 如果 PEPMASS 无效，则用 PRECURSOR_MZ 补
    - 两者都无效则丢弃该谱图
    - 自动修正逗号分隔
    """

    tmp = tempfile.NamedTemporaryFile(
        mode="w",
        suffix=".mgf",
        delete=False,
        encoding="utf-8",
    )

    dropped = 0
    kept = 0

    with open(input_file, "r", encoding="utf-8", errors="ignore") as f:
        block = []
        inside = False

        for line in f:
            s = line.strip()

            if s.upper() == "BEGIN IONS":
                inside = True
                block = [line]
                continue

            if not inside:
                continue

            block.append(line)

            if s.upper() == "END IONS":
                pepmass = None
                precursor_mz = None
                new_block = []

                for b in block:
                    bs = b.strip()
                    upper = bs.upper()

                    if upper.startswith("PEPMASS"):
                        _, value = bs.split("=", 1)
                        value = value.strip()

                        if value.lower() not in {"none", "null", ""}:
                            if "," in value:
                                parts = [x.strip() for x in value.split(",") if x.strip()]
                            else:
                                parts = value.split()

                            if len(parts) > 0:
                                try:
                                    float(parts[0])
                                    pepmass = parts[0]
                                except Exception:
                                    pass

                        continue

                    elif upper.startswith("PRECURSOR_MZ"):
                        _, value = bs.split("=", 1)
                        value = value.strip()

                        if value.lower() not in {"none", "null", ""}:
                            try:
                                float(value)
                                precursor_mz = value
                            except Exception:
                                pass

                        new_block.append(b)
                        continue

                    new_block.append(b)

                final_mz = pepmass if pepmass is not None else precursor_mz

                if final_mz is None:
                    dropped += 1
                else:
                    output_block = []
                    inserted = False

                    for b in new_block:
                        output_block.append(b)

                        if (
                            not inserted
                            and b.strip().upper() == "BEGIN IONS"
                        ):
                            output_block.append(f"PEPMASS={final_mz}\n")
                            inserted = True

                    tmp.writelines(output_block)
                    kept += 1

                inside = False
                block = []

    tmp.close()

    print(f"预处理保留谱图: {kept}")
    print(f"预处理删除谱图: {dropped}")
    print(f"临时文件: {tmp.name}")

    return tmp.name


def smiles_to_inchikey(smiles):
    """SMILES 转 InChIKey"""
    if not smiles:
        return None

    try:
        mol = Chem.MolFromSmiles(smiles)
        if mol is None:
            return None
        return inchi.MolToInchiKey(mol)
    except Exception:
        return None


def get_inchikey(spectrum):
    """获取谱图 InChIKey，不存在则由 SMILES 生成"""
    inchikey = spectrum.get("inchikey")

    if inchikey:
        return str(inchikey).strip()

    smiles = spectrum.get("smiles")
    if smiles:
        return smiles_to_inchikey(smiles)

    return None


def get_precursor_mz(spectrum):
    """获取母离子质量"""
    mz = spectrum.get("precursor_mz")

    if mz is None:
        mz = spectrum.get("pepmass")

    if mz is None:
        return None

    if isinstance(mz, (tuple, list)):
        if len(mz) == 0:
            return None
        mz = mz[0]

    try:
        return round(float(mz), 6)
    except Exception:
        return None


def total_intensity(spectrum):
    """总峰强度"""
    try:
        return float(spectrum.peaks.intensities.sum())
    except Exception:
        return 0.0


def write_spectra_one_by_one(spectra, output_file):
    """逐条写入 MGF"""

    with open(output_file, "w", encoding="utf-8") as f:
        for spec in spectra:
            f.write("BEGIN IONS\n")

            metadata = dict(spec.metadata)

            # 避免重复写 BEGIN IONS / END IONS
            metadata.pop("begin ions", None)
            metadata.pop("end ions", None)

            for key, value in metadata.items():
                if value is None:
                    continue

                key = str(key).upper()

                if isinstance(value, (list, tuple)):
                    if len(value) == 0:
                        continue
                    value = value[0]

                f.write(f"{key}={value}\n")

            mzs = spec.peaks.mz
            intensities = spec.peaks.intensities

            for mz, intensity in zip(mzs, intensities):
                f.write(f"{float(mz):.6f} {float(intensity):.6f}\n")

            f.write("END IONS\n\n")


def deduplicate_mgf(input_file, output_file):
    temp_file = normalize_pepmass(input_file)

    try:
        spectra = list(load_from_mgf(temp_file))

        best_spectra = {}
        total_count = 0
        removed_invalid = 0
        removed_duplicate = 0

        for spec in spectra:
            total_count += 1

            inchikey = get_inchikey(spec)

            # 无法获得 inchikey -> 删除
            if not inchikey:
                removed_invalid += 1
                continue

            precursor_mz = get_precursor_mz(spec)

            # 无母离子质量 -> 删除
            if precursor_mz is None:
                removed_invalid += 1
                continue

            # 补回 inchikey
            spec = spec.set("inchikey", inchikey)

            key = (inchikey[:14], precursor_mz)
            intensity = total_intensity(spec)

            if key not in best_spectra:
                best_spectra[key] = (spec, intensity)
            else:
                if intensity > best_spectra[key][1]:
                    best_spectra[key] = (spec, intensity)
                removed_duplicate += 1

        kept = [x[0] for x in best_spectra.values()]
        write_spectra_one_by_one(kept, str(output_file))

        print(f"\n处理完成: {input_file}")
        print(f"总谱图数: {total_count}")
        print(f"无效删除: {removed_invalid}")
        print(f"重复删除: {removed_duplicate}")
        print(f"保留数量: {len(kept)}")
        print(f"输出文件: {output_file}")

    finally:
        if os.path.exists(temp_file):
            os.remove(temp_file)


def main():
    for file in mgf_files:
        input_path = Path(file)
        output_path = input_path.with_name(
            input_path.stem + "_deduplicated.mgf"
        )

        deduplicate_mgf(input_path, output_path)


if __name__ == "__main__":
    main()