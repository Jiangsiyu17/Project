#!/usr/bin/env python3
# -*- coding:utf-8 -*-

import pandas as pd


def parse_mgf_to_dataframe(mgf_file):

    spectra = []

    current = None

    with open(mgf_file, "r", encoding="utf-8", errors="ignore") as f:

        for line in f:

            line = line.strip()

            if line == "BEGIN IONS":

                current = {}

                continue

            elif line == "END IONS":

                if current is not None:

                    spectra.append(current)

                current = None

                continue

            if current is None:

                continue

            # 只记录 metadata
            # m/z intensity 行直接跳过
            if "=" not in line:

                continue

            key, value = line.split("=", 1)

            key = key.strip()

            value = value.strip()

            current[key] = value

    df = pd.DataFrame(spectra)

    return df


###################################
# 修改这里
###################################

mgf1 = "/data2/jiangsiyu/project/antitumor_standards/ALL_standard_clean/2/1_N_noisy_clean_deduplicated_filtered.mgf"

mgf2 = "/data2/jiangsiyu/project/antitumor_standards/ALL_standard_clean/2/1_P_noisy_clean_deduplicated_filtered.mgf"

###################################

print("Reading file1...")
df1 = parse_mgf_to_dataframe(mgf1)

print("Reading file2...")
df2 = parse_mgf_to_dataframe(mgf2)

print("Writing Excel...")

df1.to_excel(
    "/data2/jiangsiyu/project/antitumor_standards/ALL_standard_clean/2/N.xlsx",
    index=False
)

df2.to_excel(
    "/data2/jiangsiyu/project/antitumor_standards/ALL_standard_clean/2/P.xlsx",
    index=False
)

merged = pd.concat(
    [df1, df2],
    ignore_index=True,
    sort=False
)

merged.to_excel(
    "/data2/jiangsiyu/project/antitumor_standards/ALL_standard_clean/2/all_compounds.xlsx",
    index=False
)

print()

print("MGF1 spectra:", len(df1))

print("MGF2 spectra:", len(df2))

print("Merged spectra:", len(merged))

print()

print("Done")