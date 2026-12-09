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

# ===== 固定路径 =====
INPUT_FOLDER = "/data2/jiangsiyu/project/Sample/1600/neg_split/filtered/12_N_mgf_filtered"
LIBRARY_PATH = "/data2/jiangsiyu/project/antitumor_standards/ALL_standard_clean/4_N_noisy_clean_deduplicated.mgf"
OUTPUT_FOLDER = "/data2/jiangsiyu/project/Sample/1600/NEG/identity_search_results"

# ===== 搜索参数 =====
MS1_TOL = 0.01
MS2_TOL = 0.02
TOP_K = 10

SEARCHER = None
LIB_IDS = None
LIB_NAMES = None
PRECURSORS = None


# ------------------------
# 解析 precursor m/z
# ------------------------
def parse_precursor(mz_val):

    if mz_val is None:
        return None

    if isinstance(mz_val, list):
        mz_val = mz_val[0]

    if isinstance(mz_val, str):
        mz_val = mz_val.split()[0]

    try:
        return float(mz_val)
    except:
        return None


# ------------------------
# 库谱加载
# ------------------------
def load_library(library_path):

    spectra = []
    std_ids = []
    std_names = []
    precursor_list = []

    skipped_count = 0

    for spec in read_one_spectrum(library_path):

        mz = None

        if "pepmass" in spec and spec["pepmass"]:
            mz = parse_precursor(spec["pepmass"])

        elif "precursor_mz" in spec and spec["precursor_mz"]:
            mz = parse_precursor(spec["precursor_mz"])

        if mz is None:
            skipped_count += 1
            print(f"[跳过库谱] TITLE={spec.get('title')} 没有有效 precursor")
            continue

        spec["pepmass"] = [mz]
        spec["precursor_mz"] = mz

        title = spec.get("title") or spec.get("compound_name") or ""
        spec["TITLE"] = title

        spectra.append(spec)
        std_ids.append(spec.get("standard_id"))
        std_names.append(title)
        precursor_list.append(mz)

    print(f"[信息] 有效库谱数量: {len(spectra)}, 被跳过谱图: {skipped_count}")

    return spectra, std_ids, std_names, precursor_list


# ------------------------
# 子进程初始化
# ------------------------
def init_worker(searcher_obj, lib_ids, lib_names, precursors):

    global SEARCHER, LIB_IDS, LIB_NAMES, PRECURSORS

    SEARCHER = searcher_obj
    LIB_IDS = lib_ids
    LIB_NAMES = lib_names
    PRECURSORS = precursors


# ------------------------
# 处理单个 mgf 文件
# ------------------------
def process_one_file(args):

    mgf_file, output_path = args

    fout = open(output_path, "w", newline='')
    writer = csv.writer(fout)

    writer.writerow([
        "query_scan", "query_rt", "query_name", "precursor_mz",
        "ion_mode", "charge", "matched_spectrum_id", "name",
        "score", "search_type"
    ])

    spec_list = list(read_one_spectrum(mgf_file))

    print(f"[子进程] 搜索文件：{mgf_file}")

    for spec_query in tqdm(spec_list, desc=f"{Path(mgf_file).name}", ncols=80):

        query_name = spec_query.get("title") or spec_query.get("compound_name") or ""
        query_scan = spec_query.get("scan") or ""
        query_rt = spec_query.get("rtinseconds") or ""

        precursor_mz = None

        if "pepmass" in spec_query and spec_query["pepmass"]:
            precursor_mz = parse_precursor(spec_query["pepmass"])

        elif "precursor_mz" in spec_query and spec_query["precursor_mz"]:
            precursor_mz = parse_precursor(spec_query["precursor_mz"])

        if precursor_mz is None:
            print(f"[跳过查询谱] TITLE={query_name} precursor 无效")
            continue

        ion_mode = spec_query.get("ionmode") or ""
        charge = spec_query.get("charge") or ""

        try:

            res_dict = SEARCHER.search(
                precursor_mz=precursor_mz,
                peaks=spec_query.get("peaks", []),
                ms1_tolerance_in_da=MS1_TOL,
                ms2_tolerance_in_da=MS2_TOL,
                method="identity",
                target="cpu",
            )

        except Exception:

            writer.writerow([
                query_scan, query_rt, query_name,
                precursor_mz, ion_mode, charge,
                None, None, 0.0, "identity"
            ])

            continue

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

            if score <= 0.0 or score > 1.0:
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

    fout.close()

    print(f"[完成] {output_path}")

    return str(output_path)


# ------------------------
# 并行搜索主程序
# ------------------------
def parallel_identity_search():

    os.makedirs(OUTPUT_FOLDER, exist_ok=True)

    print(">>> 加载库谱图 ...")

    lib_spectra, lib_ids, lib_names, precursors = load_library(LIBRARY_PATH)

    print(">>> 构建库索引 ...")

    searcher = FlashEntropySearch(max_ms2_tolerance_in_da=MS2_TOL)

    searcher.build_index(lib_spectra)

    try:
        searcher.save_memory_for_multiprocessing()
    except Exception as e:
        print("warning:", e)

    mgf_files = list(Path(INPUT_FOLDER).glob("*.mgf"))

    print(f">>> 发现 {len(mgf_files)} 个 mgf 文件")

    tasks = [
        (str(mgf), str(Path(OUTPUT_FOLDER) / f"{mgf.stem}_identity_top10.csv"))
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


if __name__ == "__main__":
    parallel_identity_search()