#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Screen MGF precursor ions for the triterpenes in the proposed pathway.

Example
-------
python screen_triterpenes.py \
  --input-dir /data2/jiangsiyu/project/Sample/text/pristimerin-紫珠属 \
  --out-dir /data2/jiangsiyu/project/Sample/text/pristimerin-紫珠属/screen_results \
  --ppm 5

The script does not claim identification.  It reports precursor-mass
matches and, for Pristimerin/Celastrol, whether selected diagnostic MS/MS
fragments are also present.
"""

from __future__ import annotations

import argparse
import csv
import math
import re
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager

# Use a CJK-capable font when available so plant names and Chinese labels are
# rendered correctly in the PNG files.
_cjk_font = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
if Path(_cjk_font).exists():
    font_manager.fontManager.addfont(_cjk_font)
    plt.rcParams["font.family"] = font_manager.FontProperties(fname=_cjk_font).get_name()
else:
    plt.rcParams["font.sans-serif"] = ["Noto Sans CJK SC", "Noto Sans CJK TC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


MASS = {"C": 12.0, "H": 1.00782503223, "O": 15.99491461957,
        "N": 14.00307400443, "S": 31.9720711744}
PROTON = 1.007276466621


def formula_mass(formula: str) -> float:
    """Calculate a neutral monoisotopic mass from a simple formula."""
    total = 0.0
    for element, count in re.findall(r"([A-Z][a-z]?)(\d*)", formula):
        total += MASS[element] * (int(count) if count else 1)
    return total


# Formula assignments follow the structures/names in the supplied pathway
# figure.  Some entries are isomers, so exact mass alone cannot distinguish
# them.  The two entries marked "assumed" should be checked against the
# original structure drawing before publication.
TARGETS = [
    {"name": "2,3-oxidosqualene", "formula": "C30H50O", "note": "same formula as Friedelin"},
    {"name": "Friedelin", "formula": "C30H50O", "note": "same formula as 2,3-oxidosqualene"},
    {"name": "29-hydroxyfriedelin", "formula": "C30H50O2", "note": ""},
    {"name": "3-oxo-friedelan-29-al", "formula": "C30H48O2", "note": ""},
    {"name": "Maytenoic acid / Polpunonic acid", "formula": "C30H48O3", "note": "isomeric/closely related candidates"},
    {"name": "Wilforic acid C / Salaspermic acid", "formula": "C30H48O4", "note": "isomers; precursor mass cannot distinguish"},
    {"name": "3-hydroxy-2-oxo-D:A-friedelan-3-en-29-oic acid", "formula": "C30H46O4", "note": "formula-level candidate"},
    {"name": "Orthosphenic acid", "formula": "C30H48O5", "note": "formula assignment from pathway figure"},
    {"name": "Wilforic acid E", "formula": "C30H46O5", "note": "formula assignment from pathway figure"},
    {"name": "Celastrol", "formula": "C29H38O4", "note": ""},
    {"name": "Pristimerin", "formula": "C30H40O4", "note": ""},
    {"name": "Cangoronin(e)", "formula": "C30H44O5", "note": "formula assignment should be checked"},
]

# Selected fragments are used only as supporting evidence, not as a library
# identification.  Tolerance is deliberately a little wider than the
# precursor tolerance because the MGF files contain centroided MS/MS peaks.
DIAGNOSTIC = {
    "Pristimerin": [201.0910, 215.1066, 241.1224],
    "Celastrol": [405.2794, 213.0928],
}


def parse_mgf(path: Path):
    """Yield one dict per BEGIN IONS ... END IONS block."""
    spectrum = None
    peaks = []
    with path.open("r", encoding="utf-8", errors="replace") as handle:
        for raw in handle:
            line = raw.strip()
            if not line:
                continue
            if line.upper() == "BEGIN IONS":
                spectrum = {"title": "", "rt": math.nan, "pepmass": math.nan}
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
                        spectrum["pepmass_intensity"] = float(parts[1]) if len(parts) > 1 else 0.0
                    except (ValueError, IndexError):
                        pass
            elif spectrum is not None:
                fields = line.split()
                if len(fields) >= 2:
                    try:
                        peaks.append((float(fields[0]), float(fields[1])))
                    except ValueError:
                        pass


def ppm_error(observed: float, expected: float) -> float:
    return (observed - expected) / expected * 1e6


def closest_peak(peaks, target, tolerance=0.03):
    candidates = [(abs(mz - target), intensity) for mz, intensity in peaks
                  if abs(mz - target) <= tolerance]
    return max(candidates, key=lambda x: x[1])[1] if candidates else 0.0


def plant_name(path: Path) -> str:
    # 大叶紫珠_P.mgf -> 大叶紫珠
    return re.sub(r"_[PN]$", "", path.stem)


def make_targets():
    result = []
    for target in TARGETS:
        neutral = formula_mass(target["formula"])
        for mode in ("P", "N"):
            expected = neutral + PROTON if mode == "P" else neutral - PROTON
            result.append({**target, "mode": mode, "neutral_mass": neutral,
                           "expected_mz": expected})
    return result


def write_csv(path: Path, rows, fieldnames):
    with path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def plot_heatmap(rows, out_path: Path, mode: str):
    names = [t["name"] for t in TARGETS]
    plants = sorted({r["plant"] for r in rows})
    matrix = np.zeros((len(names), len(plants)), dtype=int)
    name_i, plant_i = {x: i for i, x in enumerate(names)}, {x: i for i, x in enumerate(plants)}
    for row in rows:
        if row["mode"] == mode:
            matrix[name_i[row["target"]], plant_i[row["plant"]]] += 1

    fig_h = max(6, 0.42 * len(names) + 2)
    fig, ax = plt.subplots(figsize=(10, fig_h))
    image = ax.imshow(matrix, cmap="YlOrRd", aspect="auto")
    ax.set_xticks(range(len(plants)), plants, rotation=45, ha="right")
    ax.set_yticks(range(len(names)), names)
    ax.set_xlabel(f"植物（{mode} 离子模式）")
    ax.set_ylabel("目标化合物/分子式候选")
    ax.set_title(f"前体质量匹配数量热图（{mode}，±ppm 由命令行设置）")
    for i in range(matrix.shape[0]):
        for j in range(matrix.shape[1]):
            ax.text(j, i, str(matrix[i, j]), ha="center", va="center",
                    color="white" if matrix[i, j] > matrix.max() * 0.55 else "black", fontsize=8)
    fig.colorbar(image, ax=ax, label="匹配谱图数")
    fig.tight_layout()
    fig.savefig(out_path, dpi=220)
    plt.close(fig)


def plot_error(rows, out_path: Path):
    fig, ax = plt.subplots(figsize=(12, 6))
    targets = [t["name"] for t in TARGETS]
    xmap = {name: i for i, name in enumerate(targets)}
    colors = {"P": "#d95f02", "N": "#1b9e77"}
    for mode in ("P", "N"):
        subset = [r for r in rows if r["mode"] == mode]
        if subset:
            x = [xmap[r["target"]] + (-0.12 if mode == "P" else 0.12) for r in subset]
            y = [float(r["ppm_error"]) for r in subset]
            ax.scatter(x, y, s=18, alpha=0.55, label=mode, c=colors[mode])
    ax.axhline(0, color="black", lw=0.7)
    ax.set_xticks(range(len(targets)), targets, rotation=65, ha="right")
    ax.set_ylabel("前体质量误差（ppm）")
    ax.set_title("候选前体离子质量误差")
    ax.legend(title="离子模式")
    fig.tight_layout()
    fig.savefig(out_path, dpi=220)
    plt.close(fig)


def plot_diagnostic_spectra(rows, out_path: Path):
    selected = []
    for target in ("Pristimerin", "Celastrol"):
        hits = [r for r in rows if r["target"] == target and r["diagnostic_count"] > 0]
        hits.sort(key=lambda r: (-int(r["diagnostic_count"]), abs(float(r["ppm_error"]))))
        if hits:
            selected.append(hits[0])
    if not selected:
        return
    fig, axes = plt.subplots(len(selected), 1, figsize=(12, 3.5 * len(selected)), squeeze=False)
    for ax, row in zip(axes[:, 0], selected):
        mz = np.array(row["peak_mz"])
        intensity = np.array(row["peak_intensity"])
        intensity = intensity / intensity.max() * 100 if intensity.max() else intensity
        ax.vlines(mz, 0, intensity, color="#377eb8", linewidth=0.7)
        for fragment in DIAGNOSTIC.get(row["target"], []):
            ax.axvline(fragment, color="#e41a1c", ls="--", lw=0.9)
        ax.set_xlim(100, max(520, mz.max() + 10))
        ax.set_ylim(0, 105)
        ax.set_ylabel("相对强度 (%)")
        ax.set_title(f"{row['target']} | {row['plant']} | {row['mode']} | RT={row['rt_seconds']} s | precursor={row['observed_mz']}")
    axes[-1, 0].set_xlabel("m/z")
    fig.tight_layout()
    fig.savefig(out_path, dpi=220)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--ppm", type=float, default=5.0)
    args = parser.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)

    target_by_mode = make_targets()
    target_lookup = {(t["name"], t["mode"]): t for t in target_by_mode}
    hits = []
    all_spectra = 0
    mgf_files = sorted(args.input_dir.glob("N/*.mgf")) + sorted(args.input_dir.glob("P/*.mgf"))
    if not mgf_files:
        raise SystemExit(f"没有找到 MGF：{args.input_dir}/N/*.mgf 或 {args.input_dir}/P/*.mgf")

    for path in mgf_files:
        mode = path.parent.name.upper()
        if mode not in {"P", "N"}:
            continue
        plant = plant_name(path)
        for spectrum in parse_mgf(path):
            all_spectra += 1
            observed = spectrum["pepmass"]
            for target in TARGETS:
                expected = target_lookup[(target["name"], mode)]["expected_mz"]
                error = ppm_error(observed, expected)
                if abs(error) > args.ppm:
                    continue
                diag = DIAGNOSTIC.get(target["name"], [])
                diag_hits = [x for x in diag if closest_peak(spectrum["peaks"], x) > 0]
                precursor_i = closest_peak(spectrum["peaks"], observed, tolerance=0.02)
                top_i = max((i for _, i in spectrum["peaks"]), default=0.0)
                hits.append({
                    "file": str(path), "plant": plant, "mode": mode,
                    "target": target["name"], "formula": target["formula"],
                    "expected_mz": f"{expected:.7f}", "observed_mz": f"{observed:.7f}",
                    "ppm_error": f"{error:.3f}", "rt_seconds": f"{spectrum['rt']:.3f}",
                    "precursor_intensity": f"{precursor_i:.3f}",
                    "base_peak_intensity": f"{top_i:.3f}",
                    "diagnostic_count": len(diag_hits),
                    "diagnostic_mz": ";".join(f"{x:.4f}" for x in diag_hits),
                    "note": target["note"],
                    "peak_mz": [x for x, _ in spectrum["peaks"]],
                    "peak_intensity": [x for _, x in spectrum["peaks"]],
                })

    if not hits:
        raise SystemExit("没有找到质量匹配。可增大 --ppm 后重试，但应同步降低鉴定置信度。")

    hit_fields = ["file", "plant", "mode", "target", "formula", "expected_mz", "observed_mz",
                  "ppm_error", "rt_seconds", "precursor_intensity", "base_peak_intensity",
                  "diagnostic_count", "diagnostic_mz", "note"]
    write_csv(args.out_dir / "candidate_hits.csv", [{k: h[k] for k in hit_fields} for h in hits], hit_fields)

    summary = []
    grouped = defaultdict(list)
    for h in hits:
        grouped[(h["plant"], h["mode"], h["target"])].append(h)
    for (plant, mode, target), group in sorted(grouped.items()):
        summary.append({
            "plant": plant, "mode": mode, "target": target,
            "formula": group[0]["formula"], "hit_spectra": len(group),
            "diagnostic_supported_spectra": sum(int(x["diagnostic_count"]) > 0 for x in group),
            "best_abs_ppm": min(abs(float(x["ppm_error"])) for x in group),
            "retention_times_seconds": ";".join(x["rt_seconds"] for x in group),
        })
    summary_fields = list(summary[0].keys())
    write_csv(args.out_dir / "candidate_summary.csv", summary, summary_fields)

    plot_heatmap(hits, args.out_dir / "heatmap_P.png", "P")
    plot_heatmap(hits, args.out_dir / "heatmap_N.png", "N")
    plot_error(hits, args.out_dir / "mass_error_scatter.png")
    plot_diagnostic_spectra(hits, args.out_dir / "diagnostic_spectra.png")

    print(f"读取 MGF 文件: {len(mgf_files)}")
    print(f"读取谱图数: {all_spectra}")
    print(f"候选匹配数: {len(hits)}")
    print(f"结果目录: {args.out_dir}")
    print("输出: candidate_hits.csv, candidate_summary.csv, heatmap_P.png, heatmap_N.png, mass_error_scatter.png, diagnostic_spectra.png")


if __name__ == "__main__":
    main()
