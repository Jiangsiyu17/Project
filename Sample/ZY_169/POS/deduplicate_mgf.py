#!/usr/bin/env python3
import os
from matchms.importing import load_from_mgf
from matchms.exporting import save_as_mgf
import numpy as np
from tqdm import tqdm
from joblib import Parallel, delayed

# ========== 参数 ==========
ppm_tol = 5  # 母离子质量容差（ppm）
rt_tol = 30  # 保留时间容差（秒）
n_jobs = 8   # 并行线程数

# 多个输入输出路径（可自行添加）
input_dirs = [
        "/data2/jiangsiyu/project/1_sample_20251127/ZY_169/POS/mgf",
        ]
output_root = "/data2/jiangsiyu/project/1_sample_20251127/ZY_169/POS/mgf_dedup"


# ===== 工具函数 =====
def safe_float(x):
    if x is None:
        return None
    if isinstance(x, (float, int)):
        return float(x)
    if isinstance(x, (tuple, list)):
        if len(x) > 0:
            return safe_float(x[0])
        else:
            return None
    try:
        return float(str(x).split()[0])
    except Exception:
        return None


def get_precursor_mz(spec):
    mz = spec.get("precursor_mz") or spec.get("pepmass") or spec.metadata.get("pepmass")
    return safe_float(mz)


def get_rt(spec):
    rt = spec.get("rtinseconds") or spec.get("retention_time") or spec.metadata.get("rtinseconds")
    return safe_float(rt)


def total_intensity(spec):
    if spec.peaks is None or len(spec.peaks.mz) == 0:
        return 0
    return float(np.sum(spec.peaks.intensities))


def deduplicate_spectra(spectra):
    if not spectra:
        return []

    valid = []
    for s in spectra:
        mz = get_precursor_mz(s)
        rt = get_rt(s)
        if mz is not None and rt is not None:
            valid.append((mz, rt, s))

    if not valid:
        return []

    valid.sort(key=lambda x: (x[0], x[1]))

    result = []
    group = [valid[0]]

    for curr in valid[1:]:
        last = group[-1]
        mz_close = abs(curr[0] - last[0]) <= last[0] * ppm_tol * 1e-6
        rt_close = abs(curr[1] - last[1]) <= rt_tol

        if mz_close and rt_close:
            group.append(curr)
        else:
            best = max(group, key=lambda x: total_intensity(x[2]))
            result.append(best[2])
            group = [curr]

    if group:
        best = max(group, key=lambda x: total_intensity(x[2]))
        result.append(best[2])

    return result


def write_mgf_manual(spectra, output_path):
    """手动写 MGF 文件，保留原始字段格式"""
    lines = []
    for spec in spectra:
        lines.append("BEGIN IONS")
        for k, v in spec.metadata.items():
            if v is None:
                continue
            # 如果是tuple/list，写第一个元素（原始 MGF 的行为）
            if isinstance(v, (tuple, list)):
                if len(v) > 0:
                    val = v[0]
                else:
                    continue
            else:
                val = v
            lines.append(f"{k.upper()}={val}")
        if spec.peaks is not None and len(spec.peaks.mz) > 0:
            for mz, inten in zip(spec.peaks.mz, spec.peaks.intensities):
                lines.append(f"{mz} {inten}")
        lines.append("END IONS\n")

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def process_mgf_file(in_path, out_path):
    try:
        spectra = list(load_from_mgf(in_path))
        if not spectra:
            return
        deduped = deduplicate_spectra(spectra)
        if not deduped:
            return
        write_mgf_manual(deduped, out_path)
        print(f"✅ {os.path.basename(in_path)}: {len(spectra)} → {len(deduped)}")
    except Exception as e:
        print(f"❌ Error {in_path}: {e}")


def process_folder(input_dir):
    folder_name = os.path.basename(input_dir.rstrip("/"))
    out_dir = os.path.join(output_root, folder_name)
    os.makedirs(out_dir, exist_ok=True)

    mgf_files = [f for f in os.listdir(input_dir) if f.endswith(".mgf")]
    tasks = [(os.path.join(input_dir, f), os.path.join(out_dir, f)) for f in mgf_files]

    Parallel(n_jobs=n_jobs)(
        delayed(process_mgf_file)(in_path, out_path)
        for in_path, out_path in tqdm(tasks, desc=f"Processing {folder_name}")
    )


if __name__ == "__main__":
    for folder in input_dirs:
        process_folder(folder)
    print("🎉 全部文件夹完成！")