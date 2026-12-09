#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Screen Isodon/Rabdosia MGF files for the Oridonin pathway.

P mode: [M+H]+ and [M+Na]+
N mode: [M-H]- and [M+Na-2H]-
Default precursor tolerance: ±5 ppm.

The output is a precursor-mass candidate screen. It does not replace
authentic-standard and full-MS/MS confirmation.
"""

from __future__ import annotations

import argparse
import csv
import math
import re
from collections import defaultdict
from pathlib import Path

from pyteomics import mgf


MASS = {
    "C": 12.0,
    "H": 1.00782503223,
    "O": 15.99491461957,
    "P": 30.97376199842,
}
PROTON = 1.007276466621
NA_CATION = 22.989218


TARGETS = [
    {"name": "GGPP", "formula": "C20H36O7P2", "role": "上游二磷酸前体", "type": "上游前体；离子化形式需谨慎解释", "note": "Geranylgeranyl diphosphate"},
    {"name": "ent-CPP", "formula": "C20H36O7P2", "role": "骨架形成中间体", "type": "通路中间体；与GGPP同分子式异构体", "note": "ent-Copalyl diphosphate"},
    {"name": "ent-Kaurene", "formula": "C20H32", "role": "骨架形成产物", "type": "通路中间体", "note": "ent-Kaur-16-ene"},
    {"name": "7β-Hydroxy-kaurene", "formula": "C20H32O", "role": "CYP氧化中间体", "type": "通路中间体", "note": "图中化合物84"},
    {"name": "15β-Hydroxy-kaurene", "formula": "C20H32O", "role": "CYP氧化中间体", "type": "通路中间体", "note": "图中化合物85"},
    {"name": "14β-Hydroxy-kaurene", "formula": "C20H32O", "role": "CYP氧化中间体", "type": "通路中间体", "note": "图中化合物86"},
    {"name": "Oridonin", "formula": "C20H28O6", "role": "通路终产物", "type": "目标终产物，不是中间体", "note": ""},
]

ADDUCTS = {
    "P": [
        ("[M+H]+", PROTON),
        ("[M+Na]+", NA_CATION),
    ],
    "N": [
        ("[M-H]-", -PROTON),
        ("[M+Na-2H]-", NA_CATION - 2 * PROTON),
    ],
}

# Published Oridonin negative-mode fragments are included only as supporting
# evidence. The precursor match remains the primary filter.
ORIDONIN_DIAGNOSTIC_N = [345.1707, 327.1601, 309.1496, 333.1702, 315.1596]


def formula_mass(formula: str) -> float:
    total = 0.0
    for element, count in re.findall(r"([A-Z][a-z]?)(\d*)", formula):
        total += MASS[element] * (int(count) if count else 1)
    return total


def ppm_error(observed: float, expected: float) -> float:
    return (observed - expected) / expected * 1e6


def parse_mgf(path: Path):
    spectrum = None
    peaks = []
    with path.open("r", encoding="utf-8", errors="replace") as handle:
        for raw in handle:
            line = raw.strip()
            if not line:
                continue
            if line.upper() == "BEGIN IONS":
                spectrum = {"title": "", "rt": math.nan, "pepmass": math.nan,
                            "pepmass_intensity": 0.0}
                peaks = []
            elif line.upper() == "END IONS":
                if spectrum is not None and not math.isnan(spectrum["pepmass"]):
                    spectrum["peaks"] = peaks
                    yield spectrum
                spectrum, peaks = None, []
            elif spectrum is not None and "=" in line:
                key, value = line.split("=", 1)
                key = key.upper()
                if key == "TITLE":
                    spectrum["title"] = value
                elif key == "RTINSECONDS":
                    try:
                        spectrum["rt"] = float(value.split()[0])
                    except ValueError:
                        pass
                elif key == "PEPMASS":
                    try:
                        parts = value.split()
                        spectrum["pepmass"] = float(parts[0])
                        if len(parts) > 1:
                            spectrum["pepmass_intensity"] = float(parts[1])
                    except (ValueError, IndexError):
                        pass
            elif spectrum is not None:
                fields = line.split()
                if len(fields) >= 2:
                    try:
                        peaks.append((float(fields[0]), float(fields[1])))
                    except ValueError:
                        pass


def plant_name(path: Path) -> str:
    return re.sub(r"_[PN]$", "", path.stem)


def closest_intensity(peaks, target, tolerance=0.01):
    values = [intensity for mz, intensity in peaks if abs(mz - target) <= tolerance]
    return max(values) if values else 0.0


def safe_name(text: str) -> str:
    return "".join(c if c.isalnum() or c in "._-" else "_" for c in text)


def write_mgf(path: Path, rows):
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    spectra = []
    for row in rows:
        spectra.append({
            "params": {
                "title": row["title"],
                "pepmass": (float(row["observed_mz"]), float(row["pepmass_intensity"])),
                "rtinseconds": float(row["rt_seconds"]),
                "plant": row["plant"],
                "compound": row["target"],
                "formula": row["formula"],
                "adduct": row["adduct"],
                "expectedmz": row["expected_mz"],
                "ppmerror": row["ppm_error"],
                "pathwayrole": row["role"],
                "intermediatetype": row["type"],
                "diagnosticcount": row["diagnostic_count"],
                "sourcefile": row["source_file"],
            },
            "m/z array": [x[0] for x in row["peaks"]],
            "intensity array": [x[1] for x in row["peaks"]],
        })
    mgf.write(spectra, str(path))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, default=Path(__file__).parent)
    parser.add_argument("--out-dir", type=Path,
                        default=Path(__file__).parent / "oridonin_pathway_matches_5ppm")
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
                for target in TARGETS:
                    neutral = formula_mass(target["formula"])
                    for adduct, shift in ADDUCTS[mode]:
                        expected = neutral + shift
                        error = ppm_error(observed, expected)
                        if abs(error) > args.ppm:
                            continue
                        diagnostic = []
                        if target["name"] == "Oridonin" and mode == "N":
                            diagnostic = [x for x in ORIDONIN_DIAGNOSTIC_N
                                          if closest_intensity(spectrum["peaks"], x) > 0]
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
                            "pepmass_intensity": f"{spectrum.get('pepmass_intensity', 0.0):.3f}",
                            "role": target["role"],
                            "type": target["type"],
                            "diagnostic_count": len(diagnostic),
                            "diagnostic_mz": ";".join(f"{x:.4f}" for x in diagnostic),
                            "peaks": spectrum["peaks"],
                        })

    detail_fields = ["source_file", "plant", "mode", "target", "formula", "adduct",
                     "expected_mz", "observed_mz", "ppm_error", "rt_seconds",
                     "pepmass_intensity", "diagnostic_count", "diagnostic_mz", "role", "type"]
    with (args.out_dir / "matched_spectra_detail.csv").open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=detail_fields)
        writer.writeheader()
        writer.writerows({k: row[k] for k in detail_fields} for row in hits)

    grouped = defaultdict(list)
    for row in hits:
        grouped[(row["plant"], row["target"])].append(row)
    summary = []
    for (plant, target), rows in sorted(grouped.items()):
        summary.append({
            "plant": plant,
            "target": target,
            "formula": rows[0]["formula"],
            "role": rows[0]["role"],
            "type": rows[0]["type"],
            "modes": ";".join(sorted(set(x["mode"] for x in rows))),
            "adducts": ";".join(sorted(set(x["adduct"] for x in rows))),
            "matched_spectra": len(rows),
            "diagnostic_supported_spectra": sum(int(x["diagnostic_count"]) > 0 for x in rows),
            "best_abs_ppm": f"{min(abs(float(x['ppm_error'])) for x in rows):.3f}",
            "retention_times_seconds": ";".join(sorted(set(x["rt_seconds"] for x in rows))),
        })
    summary_fields = ["plant", "target", "formula", "role", "type", "modes", "adducts",
                      "matched_spectra", "diagnostic_supported_spectra", "best_abs_ppm",
                      "retention_times_seconds"]
    with (args.out_dir / "plant_compound_summary.csv").open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=summary_fields)
        writer.writeheader()
        writer.writerows(summary)

    plants = sorted({plant_name(p) for mode in ("P", "N")
                     for p in (args.input_dir / mode).glob("*.mgf")})
    summary_lookup = {(x["plant"], x["target"]): x for x in summary}
    matrix_fields = ["plant", "target", "formula", "role", "type", "detected_within_5ppm",
                     "modes", "adducts", "matched_spectra", "diagnostic_supported_spectra",
                     "best_abs_ppm", "retention_times_seconds"]
    matrix = []
    for plant in plants:
        for target in TARGETS:
            key = (plant, target["name"])
            if key in summary_lookup:
                row = dict(summary_lookup[key])
                row["detected_within_5ppm"] = "是（质量候选）"
            else:
                row = {
                    "plant": plant, "target": target["name"], "formula": target["formula"],
                    "role": target["role"], "type": target["type"],
                    "detected_within_5ppm": "否", "modes": "", "adducts": "",
                    "matched_spectra": 0, "diagnostic_supported_spectra": 0,
                    "best_abs_ppm": "", "retention_times_seconds": "",
                }
            matrix.append({k: row.get(k, "") for k in matrix_fields})
    with (args.out_dir / "plant_compound_matrix.csv").open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=matrix_fields)
        writer.writeheader()
        writer.writerows(matrix)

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
    print(f"匹配记录数: {len(hits)}")
    print(f"植物-化合物组合数: {len(summary)}")
    print(f"输出目录: {args.out_dir}")


if __name__ == "__main__":
    main()
