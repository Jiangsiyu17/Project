#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import pandas as pd
from rdkit import Chem
from matchms.importing import load_from_mgf

# =========================
# 配置路径
# =========================
input_excel = "/data2/jiangsiyu/project/antitumor_standards/nist_data/nist_pmhub_acnpd/ACNPD抗肿瘤天然产物.xlsx"
output_excel = "/data2/jiangsiyu/project/antitumor_standards/nist_data/nist_pmhub_acnpd/output_with_inchikey.xlsx"

nist_pos_mgf = "/data2/jiangsiyu/project/antitumor_standards/nist_data/nist_pumhub/nist_positive_deduplicated.mgf"
nist_neg_mgf = "/data2/jiangsiyu/project/antitumor_standards/nist_data/nist_pumhub/nist_negative_deduplicated.mgf"

matched_pos_mgf = "/data2/jiangsiyu/project/antitumor_standards/nist_data/nist_pmhub_acnpd/P_acnpd_nist_pmhub.mgf"
matched_neg_mgf = "/data2/jiangsiyu/project/antitumor_standards/nist_data/nist_pmhub_acnpd/N_acnpd_nist_pmhub.mgf"


# =========================
# 1  SMILES → InChIKey
# =========================

print("正在生成 InChIKey ...")

df = pd.read_excel(input_excel)

def smiles_to_inchikey(smiles):
    try:
        mol = Chem.MolFromSmiles(smiles)
        if mol:
            return Chem.MolToInchiKey(mol)
    except:
        pass
    return None

df["InChIKey"] = df["SMILES"].apply(smiles_to_inchikey)
df["InChIKey14"] = df["InChIKey"].str[:14]

df.to_excel(output_excel, index=False)

print("InChIKey 生成完成")


# =========================
# 2  建立 InChIKey14 集合
# =========================

inchikey_set = set(df["InChIKey14"].dropna())

print("需要匹配的 InChIKey14 数量:", len(inchikey_set))


# =========================
# 3  匹配谱图
# =========================

def match_spectra(mgf_file):

    matched = []

    spectra = load_from_mgf(mgf_file)

    for spec in spectra:

        inchikey = spec.get("inchikey")

        if inchikey is None:
            continue

        if inchikey[:14] in inchikey_set:
            matched.append(spec)

    return matched


print("匹配正离子库...")
matched_pos = match_spectra(nist_pos_mgf)
print("正离子匹配:", len(matched_pos))

print("匹配负离子库...")
matched_neg = match_spectra(nist_neg_mgf)
print("负离子匹配:", len(matched_neg))


# =========================
# 4  写入 MGF（手动写最稳定）
# =========================

def write_mgf(spectra, outfile):

    with open(outfile, "w") as f:

        for spec in spectra:

            f.write("BEGIN IONS\n")

            for k, v in spec.metadata.items():
                f.write(f"{k.upper()}={v}\n")

            mz = spec.peaks.mz
            intensity = spec.peaks.intensities

            for m, i in zip(mz, intensity):
                f.write(f"{m} {i}\n")

            f.write("END IONS\n\n")


print("写入正离子结果...")
write_mgf(matched_pos, matched_pos_mgf)

print("写入负离子结果...")
write_mgf(matched_neg, matched_neg_mgf)

print("全部完成")