#!/usr/bin/env python3
import os
import csv
import sys
from pathlib import Path
import multiprocessing as mp
from tqdm import tqdm

# === 设置 MSEntropy 根目录 ===
MSE_PATH = "/data2/jiangsiyu/MSEntropy"
if MSE_PATH not in sys.path:
    sys.path.insert(0, MSE_PATH)

# ====== import ======
from ms_entropy.entropy_search.flash_entropy_search import FlashEntropySearch
from ms_entropy.file_io.mgf_file import read_one_spectrum
from ms_entropy.spectra import clean_spectrum

# ===== 固定路径 =====
INPUT_FOLDER = "/data2/jiangsiyu/project/Sample/56_thymelaeaceae/mgf_filter"
LIBRARY_PATH = "/data2/jiangsiyu/project/antitumor_standards/ALL_standard_clean/2/1_P_noisy_clean_deduplicated_filtered.mgf"
OUTPUT_FOLDER = "/data2/jiangsiyu/project/Sample/56_thymelaeaceae/new/identity_search_results"

# ===== 搜索参数 =====
MS1_TOL = 0.01
MS2_TOL = 0.02
TOP_K = 10

# ===== multiprocessing 全局变量 =====
SEARCHER = None
LIB_IDS = None
LIB_NAMES = None
PRECURSORS = None


# ------------------------
# 安全解析 mz
# ------------------------
def parse_mz(value):
    """解析 mz，兼容 '453.34 None' / list / string"""
    if value is None:
        return None

    if isinstance(value, list):
        value = value[0]

    if isinstance(value, str):
        value = value.split()[0]

    try:
        return float(value)
    except:
        return None


# ------------------------
# 加载库谱
# ------------------------
def load_library(library_path):

    spectra = []
    std_ids = []
    std_names = []
    precursor_list = []

    skipped_count = 0

    for spec in read_one_spectrum(library_path):

        mz = None

        if "pepmass" in spec:
            mz = parse_mz(spec["pepmass"])

        elif "precursor_mz" in spec:
            mz = parse_mz(spec["precursor_mz"])

        if mz is None:
            skipped_count += 1
            print(f"[跳过库谱] TITLE={spec.get('title')} 没有有效PEPMASS")
            continue

        spec["pepmass"] = [mz]
        spec["precursor_mz"] = mz

        title = spec.get("title") or spec.get("compound_name") or ""
        spec["TITLE"] = title

        spectra.append(spec)
        std_ids.append(spec.get("standard_id"))
        std_names.append(title)
        precursor_list.append(mz)

    print(f"[信息] 有效库谱数量: {len(spectra)}")
    print(f"[信息] 跳过谱图数量: {skipped_count}")

    return spectra, std_ids, std_names, precursor_list


# ------------------------
# multiprocessing 初始化
# ------------------------
def init_worker(searcher_obj, lib_ids, lib_names, precursors):

    global SEARCHER, LIB_IDS, LIB_NAMES, PRECURSORS

    SEARCHER = searcher_obj
    LIB_IDS = lib_ids
    LIB_NAMES = lib_names
    PRECURSORS = precursors


# ------------------------
# 处理单个 mgf
# ------------------------
def process_one_file(args):

    mgf_file, output_path = args

    fout = open(output_path, "w", newline='')
    writer = csv.writer(fout)

    writer.writerow([
        "query_scan",
        "query_rt",
        "query_name",
        "precursor_mz",
        "ion_mode",
        "charge",
        "matched_spectrum_id",
        "name",
        "score",
        "search_type"
    ])

    spec_list = list(read_one_spectrum(mgf_file))

    print(f"[子进程] 搜索文件: {mgf_file}")

    for spec_query in tqdm(spec_list, desc=Path(mgf_file).name, ncols=80):

        try:

            query_name = spec_query.get("title") or spec_query.get("compound_name") or ""
            query_scan = spec_query.get("scan") or ""
            query_rt = spec_query.get("rtinseconds") or ""

            precursor_mz = None

            if "pepmass" in spec_query:
                precursor_mz = parse_mz(spec_query["pepmass"])

            elif "precursor_mz" in spec_query:
                precursor_mz = parse_mz(spec_query["precursor_mz"])

            if precursor_mz is None:
                continue

            ion_mode = spec_query.get("ionmode") or ""
            charge = spec_query.get("charge") or ""

            # ------------------------
            # clean query spectrum
            # ------------------------
            query_peaks = clean_spectrum(
                precursor_mz=precursor_mz,
                peaks=spec_query.get("peaks", []),
                noise_threshold=0.01
            )

            # clean 后没有峰
            if query_peaks is None or len(query_peaks) == 0:
                continue

            res_dict = SEARCHER.search(
                precursor_mz=precursor_mz,
                peaks=query_peaks,
                ms1_tolerance_in_da=MS1_TOL,
                ms2_tolerance_in_da=MS2_TOL,
                method="identity",
                target="cpu",
            )

            sim_array = res_dict.get("identity_search", None)

            if sim_array is None or len(sim_array) == 0:
                writer.writerow([
                    query_scan, query_rt, query_name,
                    precursor_mz, ion_mode, charge,
                    None, None, 0.0, "identity"
                ])
                continue

            top_matches = SEARCHER.get_topn_matches(
                sim_array,
                topn=TOP_K,
                min_similarity=0.0
            )

            if len(top_matches) == 0:
                writer.writerow([
                    query_scan, query_rt, query_name,
                    precursor_mz, ion_mode, charge,
                    None, None, 0.0, "identity"
                ])
                continue

            for item in top_matches:

                matched_id = (
                    item.get("standard_id")
                    or item.get("STANDARD_ID")
                    or item.get("ID")
                    or item.get("TITLE")
                )

                matched_name = item.get("name") or item.get("TITLE")

                score = item.get("entropy_similarity", 0.0)

                if score <= 0 or score > 1:
                    continue

                writer.writerow([
                    query_scan,
                    query_rt,
                    query_name,
                    precursor_mz,
                    ion_mode,
                    charge,
                    matched_id,
                    matched_name,
                    round(float(score), 6),
                    "identity"
                ])

        except Exception as e:
            print(f"[谱图异常] {e}")
            continue

    fout.close()

    print(f"[完成] {output_path}")

    return str(output_path)


# ------------------------
# 主程序
# ------------------------
def parallel_identity_search():

    os.makedirs(OUTPUT_FOLDER, exist_ok=True)

    print(">>> 加载库谱 ...")

    lib_spectra, lib_ids, lib_names, precursors = load_library(LIBRARY_PATH)

    print(">>> 构建索引 ...")

    searcher = FlashEntropySearch(
        max_ms2_tolerance_in_da=MS2_TOL
    )

    searcher.build_index(lib_spectra)

    try:
        searcher.save_memory_for_multiprocessing()
    except Exception as e:
        print("warning:", e)

    mgf_files = list(Path(INPUT_FOLDER).glob("*.mgf"))

    print(f">>> 发现 {len(mgf_files)} 个 mgf 文件")

    tasks = [
        (
            str(mgf),
            str(Path(OUTPUT_FOLDER) / f"{mgf.stem}_identity_top10.csv")
        )
        for mgf in mgf_files
    ]

    ctx = mp.get_context("fork")

    with ctx.Pool(
        processes=mp.cpu_count(),
        initializer=init_worker,
        initargs=(searcher, lib_ids, lib_names, precursors)
    ) as pool:

        list(
            tqdm(
                pool.imap_unordered(process_one_file, tasks),
                total=len(tasks),
                ncols=80
            )
        )

    print(">>> 全部完成!")


# ------------------------
# run
# ------------------------
if __name__ == "__main__":
    parallel_identity_search()