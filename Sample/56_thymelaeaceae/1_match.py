#!/usr/bin/env python3
import os
import csv
import sys
from pathlib import Path
import multiprocessing as mp
from tqdm import tqdm


# ====== import ======
from ms_entropy import (
    FlashEntropySearch,
    clean_spectrum
)
from ms_entropy.file_io.mgf_file import read_one_spectrum

import ms_entropy

print(ms_entropy.__file__)
print(ms_entropy.__version__)

# ===== 固定路径 =====
INPUT_FOLDER = "/data2/jiangsiyu/project/Sample/56_thymelaeaceae/mgf_filter"
LIBRARY_PATH = "/data2/jiangsiyu/project/antitumor_standards/ALL_standard_clean/2/1_P_noisy_clean_deduplicated_filtered.mgf"
OUTPUT_FOLDER = "/data2/jiangsiyu/project/Sample/56_thymelaeaceae/identity_search_results"

# ===== 搜索参数 =====
MS1_TOL = 0.01
MS2_TOL = 0.02
TOP_K = 10

# 全局（由 initializer 在子进程中设置）
SEARCHER = None
LIB_IDS = None
LIB_NAMES = None
PRECURSORS = None


# ------------------------
# PEPMASS 容错解析
# ------------------------
def parse_precursor_mz(mz_val):
    """
    兼容：
        772.5
        [772.5]
        '772.5'
        '772.5 1000'
        '772.5 None'
    """

    if mz_val is None:
        return None

    # list / tuple
    if isinstance(mz_val, (list, tuple)):
        if len(mz_val) == 0:
            return None
        mz_val = mz_val[0]

    # 已经是数字
    if isinstance(mz_val, (int, float)):
        return float(mz_val)

    # 字符串
    mz_str = str(mz_val).strip()

    if mz_str == "":
        return None

    # 只取第一个字段
    mz_str = mz_str.split()[0]

    try:
        return float(mz_str)
    except:
        return None


# ------------------------
# 库谱加载
# ------------------------
def load_library(library_path):
    """
    加载库谱图，确保 PEPMASS 是 float，TITLE 不为 None，兼容单值或列表。
    适配 read_one_spectrum() 将 key 转为小写的情况。

    返回：
        spectra: 有效谱图列表
        std_ids: 对应 STANDARD_ID
        std_names: 对应 TITLE / COMPOUND_NAME
        precursor_list: 对应 float 型前体质荷比
    """
    spectra = []
    std_ids = []
    std_names = []
    precursor_list = []

    skipped_count = 0

    for spec in read_one_spectrum(library_path):

        # --- 提取前体质荷比 ---
        mz = None

        if "pepmass" in spec and spec["pepmass"]:
            mz = parse_precursor_mz(spec["pepmass"])

        elif "precursor_mz" in spec and spec["precursor_mz"]:
            mz = parse_precursor_mz(spec["precursor_mz"])

        if mz is None:
            skipped_count += 1
            print(f"[跳过库谱] TITLE={spec.get('title')} 没有有效 PEPMASS")
            continue

        # 写回标准格式
        spec["pepmass"] = [mz]
        spec["precursor_mz"] = mz

        # --- 提取 TITLE ---
        title = spec.get("title") or spec.get("compound_name") or ""
        spec["TITLE"] = title

        spectra.append(spec)
        std_ids.append(spec.get("standard_id"))
        std_names.append(title)
        precursor_list.append(mz)

    print(f"[信息] 有效库谱数量: {len(spectra)}, 被跳过的无效谱图数量: {skipped_count}")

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
    """并行处理一个 mgf 文件"""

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

    # 读取查询 mgf
    spec_list = list(read_one_spectrum(mgf_file))

    print(f"[子进程] 搜索文件：{mgf_file}")

    for spec_query in tqdm(
        spec_list,
        desc=f"{Path(mgf_file).name}",
        ncols=80
    ):

        # metadata
        query_name = spec_query.get("title") or spec_query.get("compound_name") or ""
        query_scan = spec_query.get("scan") or ""
        query_rt = spec_query.get("rtinseconds") or ""

        # --- 提取 precursor mz ---
        precursor_mz = None

        if "pepmass" in spec_query and spec_query["pepmass"]:
            precursor_mz = parse_precursor_mz(spec_query["pepmass"])

        elif "precursor_mz" in spec_query and spec_query["precursor_mz"]:
            precursor_mz = parse_precursor_mz(spec_query["precursor_mz"])

        if precursor_mz is None:
            print(f"[跳过查询谱] TITLE={query_name} 没有有效 PEPMASS")
            continue

        ion_mode = spec_query.get("ionmode") or ""
        charge = spec_query.get("charge") or ""

        # clean query spectrum
        query_peaks = clean_spectrum(
            spec_query.get("peaks", []),
            min_ms2_difference_in_da=MS2_TOL,
            noise_threshold=0.01,
            max_peak_num=100
        )

        if query_peaks is None or len(query_peaks) == 0:
            continue

        # identity search
        try:

            sim_array = SEARCHER.identity_search(
                precursor_mz=precursor_mz,
                peaks=query_peaks,
                ms1_tolerance_in_da=MS1_TOL,
                ms2_tolerance_in_da=MS2_TOL,
            )

        except Exception as e:

            writer.writerow([
                query_scan,
                query_rt,
                query_name,
                precursor_mz,
                ion_mode,
                charge,
                None,
                None,
                0.0,
                "identity"
            ])

            continue

        if sim_array is None or len(sim_array) == 0:

            writer.writerow([
                query_scan,
                query_rt,
                query_name,
                precursor_mz,
                ion_mode,
                charge,
                None,
                None,
                0.0,
                "identity"
            ])

            continue

        # top-K
        top_matches = SEARCHER.get_topn_matches(
            sim_array,
            topn=TOP_K,
            min_similarity=0.0
        )

        if len(top_matches) == 0:

            writer.writerow([
                query_scan,
                query_rt,
                query_name,
                precursor_mz,
                ion_mode,
                charge,
                None,
                None,
                0.0,
                "identity"
            ])

            continue

        for item in top_matches:

            matched_id = (
                item.get("standard_id")
                or item.get("STANDARD_ID")
                or item.get("ID")
                or item.get("TITLE")
                or None
            )

            matched_name = (
                item.get("name")
                or item.get("TITLE")
                or None
            )

            score = item.get("entropy_similarity", 0.0)

            # 只保留有效 score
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

    print(">>> 构建库索引（一次性） ...")

    searcher = FlashEntropySearch(
        max_ms2_tolerance_in_da=MS2_TOL
    )

    searcher.build_index(lib_spectra)

    try:
        searcher.save_memory_for_multiprocessing()

    except Exception as e:
        print("warning: save_memory_for_multiprocessing() failed:", e)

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


if __name__ == "__main__":
    parallel_identity_search()