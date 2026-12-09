#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Export pathway precursor-mass matches from the Callicarpa MGF files.

P mode: [M+H]+ and [M+Na]+
N mode: [M-H]- and [M+Na-2H]-
Tolerance: ±5 ppm by default.

The output MGF blocks are annotated with plant, target, adduct, ppm error,
pathway role and source file.  These are precursor-mass candidates, not
confirmed identifications.
"""

from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from pathlib import Path

from pyteomics import mgf

from screen_triterpenes import PROTON, TARGETS, formula_mass, parse_mgf, plant_name, ppm_error


NA_CATION = 22.989218

ROLES = {
    "2,3-oxidosqualene": ("上游骨架前体", "不是图片通路中的最终产物"),
    "Friedelin": ("核心骨架/早期中间体", "通路中间体"),
    "29-hydroxyfriedelin": ("CYP712K4氧化中间体", "通路中间体"),
    "3-oxo-friedelan-29-al": ("CYP712K4氧化中间体", "通路中间体"),
    "Maytenoic acid / Polpunonic acid": ("CYP712K4相关产物", "通路中间体"),
    "Wilforic acid C / Salaspermic acid": ("后续氧化分支", "通路中间体/异构体候选"),
    "3-hydroxy-2-oxo-D:A-friedelan-3-en-29-oic acid": ("后续氧化分支", "通路中间体候选"),
    "Orthosphenic acid": ("后续氧化分支", "通路中间体/分支产物候选"),
    "Wilforic acid E": ("后续氧化分支", "通路中间体/分支产物候选"),
    "Celastrol": ("醌甲基三萜分支产物；Pristimerin前体", "通路中间体/分支终产物"),
    "Cangoronin(e)": ("后续氧化分支", "通路中间体/分支产物候选"),
    "Pristimerin": ("甲基化终产物", "目标终产物，不是中间体"),
}

# Only the requested adducts are used here.
ADDUCTS = {
    "P": [
        ("[M+H]+", 1, PROTON),
        ("[M+Na]+", 1, NA_CATION),
    ],
    "N": [
        ("[M-H]-", 1, -PROTON),
        # For an acidic molecule in negative ESI, a sodium-containing ion is
        # conventionally written [M+Na-2H]- rather than [M+Na]+.
        ("[M+Na-2H]-", 1, NA_CATION - 2 * PROTON),
    ],
}


def safe_name(text: str) -> str:
    return "".join(c if c.isalnum() or c in "._-" else "_" for c in text)


def write_mgf(path: Path, records):
    """Write records in pyteomics MGF format."""
    if not records:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    spectra = []
    for rec in records:
        params = {
            "title": rec["title"],
            "pepmass": (float(rec["observed_mz"]), float(rec["precursor_intensity"])),
            "rtinseconds": float(rec["rt_seconds"]),
            "plant": rec["plant"],
            "compound": rec["target"],
            "formula": rec["formula"],
            "adduct": rec["adduct"],
            "expectedmz": rec["expected_mz"],
            "ppmerror": rec["ppm_error"],
            "pathwayrole": rec["pathway_role"],
            "intermediatetype": rec["intermediate_type"],
            "sourcefile": rec["source_file"],
        }
        spectra.append({
            "params": params,
            "m/z array": [x[0] for x in rec["peaks"]],
            "intensity array": [x[1] for x in rec["peaks"]],
        })
    mgf.write(spectra, str(path))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, default=Path(__file__).parent)
    parser.add_argument("--out-dir", type=Path,
                        default=Path(__file__).parent / "pathway_matches_5ppm")
    parser.add_argument("--ppm", type=float, default=5.0)
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    hits = []
    total = {"P": 0, "N": 0}

    for mode in ("P", "N"):
        for path in sorted((args.input_dir / mode).glob("*.mgf")):
            plant = plant_name(path)
            for spectrum in parse_mgf(path):
                total[mode] += 1
                observed = spectrum["pepmass"]
                precursor_intensity = spectrum.get("pepmass_intensity", 0.0)
                for target in TARGETS:
                    neutral = formula_mass(target["formula"])
                    role, intermediate_type = ROLES[target["name"]]
                    for adduct, multiplier, shift in ADDUCTS[mode]:
                        expected = neutral * multiplier + shift
                        error = ppm_error(observed, expected)
                        if abs(error) > args.ppm:
                            continue
                        title = f"{plant}|{target['name']}|{adduct}|RT={spectrum['rt']:.3f}|m/z={observed:.6f}"
                        hits.append({
                            "title": title,
                            "source_file": str(path),
                            "plant": plant,
                            "mode": mode,
                            "target": target["name"],
                            "formula": target["formula"],
                            "adduct": adduct,
                            "expected_mz": f"{expected:.7f}",
                            "observed_mz": f"{observed:.7f}",
                            "ppm_error": f"{error:.3f}",
                            "rt_seconds": f"{spectrum['rt']:.3f}",
                            "precursor_intensity": f"{precursor_intensity:.3f}",
                            "pathway_role": role,
                            "intermediate_type": intermediate_type,
                            "peaks": spectrum["peaks"],
                        })

    # Detailed row-level table.
    detail_fields = ["source_file", "plant", "mode", "target", "formula", "adduct",
                     "expected_mz", "observed_mz", "ppm_error", "rt_seconds",
                     "precursor_intensity", "pathway_role", "intermediate_type"]
    with (args.out_dir / "matched_spectra_detail.csv").open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=detail_fields)
        writer.writeheader()
        writer.writerows({k: row[k] for k in detail_fields} for row in hits)

    # Summary table: one row per plant x compound. Adducts are kept separate
    # in the column so a user can see whether the evidence is P or N.
    grouped = defaultdict(list)
    for row in hits:
        grouped[(row["plant"], row["target"])].append(row)
    summary = []
    for (plant, target), rows in sorted(grouped.items()):
        summary.append({
            "plant": plant,
            "target": target,
            "formula": rows[0]["formula"],
            "pathway_role": rows[0]["pathway_role"],
            "intermediate_type": rows[0]["intermediate_type"],
            "modes": ";".join(sorted(set(r["mode"] for r in rows))),
            "adducts": ";".join(sorted(set(r["adduct"] for r in rows))),
            "matched_spectra": len(rows),
            "best_abs_ppm": f"{min(abs(float(r['ppm_error'])) for r in rows):.3f}",
            "retention_times_seconds": ";".join(sorted(set(r["rt_seconds"] for r in rows))),
        })
    summary_fields = ["plant", "target", "formula", "pathway_role", "intermediate_type",
                      "modes", "adducts", "matched_spectra", "best_abs_ppm",
                      "retention_times_seconds"]
    with (args.out_dir / "plant_compound_summary.csv").open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=summary_fields)
        writer.writeheader()
        writer.writerows(summary)

    # Complete matrix including plants/targets with no mass match.
    plants = sorted({plant_name(p) for mode in ("P", "N")
                     for p in (args.input_dir / mode).glob("*.mgf")})
    summary_lookup = {(r["plant"], r["target"]): r for r in summary}
    matrix_fields = ["plant", "target", "formula", "pathway_role", "intermediate_type",
                     "detected_within_5ppm", "modes", "adducts", "matched_spectra",
                     "best_abs_ppm", "retention_times_seconds"]
    matrix_rows = []
    for plant in plants:
        for target in TARGETS:
            key = (plant, target["name"])
            role, intermediate_type = ROLES[target["name"]]
            if key in summary_lookup:
                row = summary_lookup[key].copy()
                row["detected_within_5ppm"] = "是（质量候选）"
            else:
                row = {
                    "plant": plant, "target": target["name"], "formula": target["formula"],
                    "pathway_role": role, "intermediate_type": intermediate_type,
                    "detected_within_5ppm": "否", "modes": "", "adducts": "",
                    "matched_spectra": 0, "best_abs_ppm": "", "retention_times_seconds": "",
                }
            matrix_rows.append({k: row.get(k, "") for k in matrix_fields})
    with (args.out_dir / "plant_compound_matrix.csv").open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=matrix_fields)
        writer.writeheader()
        writer.writerows(matrix_rows)

    # Export plant-level files and compound/plant/adduct-specific files.
    by_plant_mode = defaultdict(list)
    by_target = defaultdict(list)
    for row in hits:
        by_plant_mode[(row["plant"], row["mode"])].append(row)
        by_target[(row["target"], row["plant"], row["mode"], row["adduct"])].append(row)
    for (plant, mode), rows in by_plant_mode.items():
        write_mgf(args.out_dir / "matched_spectra" / mode / f"{safe_name(plant)}_{mode}_matched.mgf", rows)
    for (target, plant, mode, adduct), rows in by_target.items():
        fname = f"{safe_name(plant)}_{mode}_{safe_name(adduct)}.mgf"
        write_mgf(args.out_dir / "by_compound" / safe_name(target) / fname, rows)

    print(f"P模式读取谱图: {total['P']}; N模式读取谱图: {total['N']}")
    print(f"匹配记录数（化合物-加合离子-谱图）: {len(hits)}")
    print(f"植物-化合物组合数: {len(summary)}")
    print(f"输出目录: {args.out_dir}")
    print("汇总表: plant_compound_summary.csv")
    print("完整矩阵: plant_compound_matrix.csv")
    print("明细表: matched_spectra_detail.csv")


if __name__ == "__main__":
    main()
