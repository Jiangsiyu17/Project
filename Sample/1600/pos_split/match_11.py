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
INPUT_FOLDER = "/data2/jiangsiyu/project/Sample/1600/pos_split/filtered/11_P_mgf_filtered"
LIBRARY_PATH = "/data2/jiangsiyu/project/antitumor_standards/ALL_standard_clean/4_P_noisy_clean_deduplicated.mgf"
OUTPUT_FOLDER = "/data2/jiangsiyu/project/Sample/1600/POS/identity_search_results"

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
        # --- 提取前体质荷比（key 已经是小写） ---
        mz = None
        if "pepmass" in spec and spec["pepmass"]:
            mz_val = spec["pepmass"]
            if isinstance(mz_val, list):
                mz = mz_val[0]
            else:
                mz = mz_val
        elif "precursor_mz" in spec and spec["precursor_mz"]:
            mz_val = spec["precursor_mz"]
            if isinstance(mz_val, list):
                mz = mz_val[0]
            else:
                mz = mz_val

        if mz is None:
            skipped_count += 1
            print(f"[跳过库谱] TITLE={spec.get('title')} 没有 PEPMASS 或 PRECURSOR_MZ")
            continue

        # 转 float
        try:
            mz_float = float(mz)
        except (TypeError, ValueError):
            skipped_count += 1
            print(f"[跳过库谱] TITLE={spec.get('title')} PEPMASS/precursor_mz 无效: {mz}")
            continue

        # 写回 PEPMASS 和 PRECURSOR_MZ
        spec["pepmass"] = [mz_float]
        spec["precursor_mz"] = mz_float

        # --- 提取 TITLE ---
        title = spec.get("title") or spec.get("compound_name") or ""
        spec["TITLE"] = title  # 写回大写，兼容后续代码

        spectra.append(spec)
        std_ids.append(spec.get("standard_id"))
        std_names.append(title)
        precursor_list.append(mz_float)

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
    """并行处理一个 mgf 文件 — 在子进程中运行，使用全局 SEARCHER"""
    mgf_file, output_path = args

    fout = open(output_path, "w", newline='')
    writer = csv.writer(fout)
    writer.writerow([
        "query_scan", "query_rt", "query_name", "precursor_mz",
        "ion_mode", "charge", "matched_spectrum_id", "name",
        "score", "search_type"
    ])

    # 读取查询 mgf（read_one_spectrum 返回 key 已经是小写）
    spec_list = list(read_one_spectrum(mgf_file))

    print(f"[子进程] 搜索文件：{mgf_file}")
    for spec_query in tqdm(spec_list, desc=f"{Path(mgf_file).name}", ncols=80):
        # 取 metadata & peaks
        query_name = spec_query.get("title") or spec_query.get("compound_name") or ""
        query_scan = spec_query.get("scan") or ""
        query_rt = spec_query.get("rtinseconds") or ""

        # 提取 PEPMASS / PRECURSOR_MZ
        precursor_mz = None
        if "pepmass" in spec_query and spec_query["pepmass"]:
            mz_val = spec_query["pepmass"]
            if isinstance(mz_val, list):
                precursor_mz = float(mz_val[0])
            else:
                precursor_mz = float(mz_val)
        elif "precursor_mz" in spec_query and spec_query["precursor_mz"]:
            mz_val = spec_query["precursor_mz"]
            if isinstance(mz_val, list):
                precursor_mz = float(mz_val[0])
            else:
                precursor_mz = float(mz_val)

        if precursor_mz is None:
            print(f"[跳过查询谱] TITLE={query_name} 没有 PEPMASS")
            continue

        ion_mode = spec_query.get("ionmode") or ""
        charge = spec_query.get("charge") or ""

        # 使用 SEARCHER.search 进行 identity 搜索
        try:
            res_dict = SEARCHER.search(
                precursor_mz=precursor_mz,
                peaks=spec_query.get("peaks", []),
                ms1_tolerance_in_da=MS1_TOL,
                ms2_tolerance_in_da=MS2_TOL,
                method="identity",
                target="cpu",
            )
        except Exception as e:
            # 如果 SEARCHER 抛错，写一行空结果并继续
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

        # 取 top-K 匹配
        top_matches = SEARCHER.get_topn_matches(sim_array, topn=TOP_K, min_similarity=0.0)
        if len(top_matches) == 0:
            writer.writerow([
                query_scan, query_rt, query_name,
                precursor_mz, ion_mode, charge,
                None, None, 0.0, "identity"
            ])
            continue

        for item in top_matches:
            matched_id = item.get("standard_id") or item.get("STANDARD_ID") or item.get("ID") or item.get("TITLE") or None
            matched_name = item.get("name") or item.get("TITLE") or None
            score = item.get("entropy_similarity", 0.0)

            # 只保留 score > 0 且 <= 1
            if score <= 0.0 or score > 1.0:
                continue

            writer.writerow([
                query_scan, query_rt, query_name,
                precursor_mz, ion_mode, charge,
                matched_id,
                matched_name,
                round(float(score), 6),
                "identity"
            ])

    fout.close()
    print(f"[完成] {output_path}")
    return str(output_path)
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
INPUT_FOLDER = "/data2/jiangsiyu/project/samples/massive-ftp.ucsd.edu/1600/pos_split/filtered/11_P_mgf_filtered"
LIBRARY_PATH = "/data2/jiangsiyu/standard_backup/2/5_P_all_clean.mgf"
OUTPUT_FOLDER = "/data2/jiangsiyu/project/1_sample_20251127/1600/POS/identity_search_results"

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
        # --- 提取前体质荷比（key 已经是小写） ---
        mz = None
        if "pepmass" in spec and spec["pepmass"]:
            mz_val = spec["pepmass"]
            if isinstance(mz_val, list):
                mz = mz_val[0]
            else:
                mz = mz_val
        elif "precursor_mz" in spec and spec["precursor_mz"]:
            mz_val = spec["precursor_mz"]
            if isinstance(mz_val, list):
                mz = mz_val[0]
            else:
                mz = mz_val

        if mz is None:
            skipped_count += 1
            print(f"[跳过库谱] TITLE={spec.get('title')} 没有 PEPMASS 或 PRECURSOR_MZ")
            continue

        # 转 float
        try:
            mz_float = float(mz)
        except (TypeError, ValueError):
            skipped_count += 1
            print(f"[跳过库谱] TITLE={spec.get('title')} PEPMASS/precursor_mz 无效: {mz}")
            continue

        # 写回 PEPMASS 和 PRECURSOR_MZ
        spec["pepmass"] = [mz_float]
        spec["precursor_mz"] = mz_float

        # --- 提取 TITLE ---
        title = spec.get("title") or spec.get("compound_name") or ""
        spec["TITLE"] = title  # 写回大写，兼容后续代码

        spectra.append(spec)
        std_ids.append(spec.get("standard_id"))
        std_names.append(title)
        precursor_list.append(mz_float)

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
    """并行处理一个 mgf 文件 — 在子进程中运行，使用全局 SEARCHER"""
    mgf_file, output_path = args

    fout = open(output_path, "w", newline='')
    writer = csv.writer(fout)
    writer.writerow([
        "query_scan", "query_rt", "query_name", "precursor_mz",
        "ion_mode", "charge", "matched_spectrum_id", "name",
        "score", "search_type"
    ])

    # 读取查询 mgf（read_one_spectrum 返回 key 已经是小写）
    spec_list = list(read_one_spectrum(mgf_file))

    print(f"[子进程] 搜索文件：{mgf_file}")
    for spec_query in tqdm(spec_list, desc=f"{Path(mgf_file).name}", ncols=80):
        # 取 metadata & peaks
        query_name = spec_query.get("title") or spec_query.get("compound_name") or ""
        query_scan = spec_query.get("scan") or ""
        query_rt = spec_query.get("rtinseconds") or ""

        # 提取 PEPMASS / PRECURSOR_MZ
        precursor_mz = None
        if "pepmass" in spec_query and spec_query["pepmass"]:
            mz_val = spec_query["pepmass"]
            if isinstance(mz_val, list):
                precursor_mz = float(mz_val[0])
            else:
                precursor_mz = float(mz_val)
        elif "precursor_mz" in spec_query and spec_query["precursor_mz"]:
            mz_val = spec_query["precursor_mz"]
            if isinstance(mz_val, list):
                precursor_mz = float(mz_val[0])
            else:
                precursor_mz = float(mz_val)

        if precursor_mz is None:
            print(f"[跳过查询谱] TITLE={query_name} 没有 PEPMASS")
            continue

        ion_mode = spec_query.get("ionmode") or ""
        charge = spec_query.get("charge") or ""

        # 使用 SEARCHER.search 进行 identity 搜索
        try:
            res_dict = SEARCHER.search(
                precursor_mz=precursor_mz,
                peaks=spec_query.get("peaks", []),
                ms1_tolerance_in_da=MS1_TOL,
                ms2_tolerance_in_da=MS2_TOL,
                method="identity",
                target="cpu",
            )
        except Exception as e:
            # 如果 SEARCHER 抛错，写一行空结果并继续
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

        # 取 top-K 匹配
        top_matches = SEARCHER.get_topn_matches(sim_array, topn=TOP_K, min_similarity=0.0)
        if len(top_matches) == 0:
            writer.writerow([
                query_scan, query_rt, query_name,
                precursor_mz, ion_mode, charge,
                None, None, 0.0, "identity"
            ])
            continue

        for item in top_matches:
            matched_id = item.get("standard_id") or item.get("STANDARD_ID") or item.get("ID") or item.get("TITLE") or None
            matched_name = item.get("name") or item.get("TITLE") or None
            score = item.get("entropy_similarity", 0.0)

            # 只保留 score > 0 且 <= 1
            if score <= 0.0 or score > 1.0:
                continue

            writer.writerow([
                query_scan, query_rt, query_name,
                precursor_mz, ion_mode, charge,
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
    searcher = FlashEntropySearch(max_ms2_tolerance_in_da=MS2_TOL)
    searcher.build_index(lib_spectra)

    try:
        searcher.save_memory_for_multiprocessing()
    except Exception as e:
        print("warning: save_memory_for_multiprocessing() failed:", e)

    mgf_files = list(Path(INPUT_FOLDER).glob("*.mgf"))
    print(f">>> 发现 {len(mgf_files)} 个 mgf 文件")

    tasks = [(str(mgf), str(Path(OUTPUT_FOLDER) / f"{mgf.stem}_identity_top10.csv")) for mgf in mgf_files]

    ctx = mp.get_context("fork")
    with ctx.Pool(processes=mp.cpu_count(), initializer=init_worker,
                  initargs=(searcher, lib_ids, lib_names, precursors)) as pool:
        list(tqdm(pool.imap_unordered(process_one_file, tasks), total=len(tasks), ncols=80))

    print(">>> 全部完成!")

if __name__ == "__main__":
    parallel_identity_search()


# ------------------------
# 并行搜索主程序
# ------------------------
def parallel_identity_search():
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)

    print(">>> 加载库谱图 ...")
    lib_spectra, lib_ids, lib_names, precursors = load_library(LIBRARY_PATH)

    print(">>> 构建库索引（一次性） ...")
    searcher = FlashEntropySearch(max_ms2_tolerance_in_da=MS2_TOL)
    searcher.build_index(lib_spectra)

    try:
        searcher.save_memory_for_multiprocessing()
    except Exception as e:
        print("warning: save_memory_for_multiprocessing() failed:", e)

    mgf_files = list(Path(INPUT_FOLDER).glob("*.mgf"))
    print(f">>> 发现 {len(mgf_files)} 个 mgf 文件")

    tasks = [(str(mgf), str(Path(OUTPUT_FOLDER) / f"{mgf.stem}_identity_top10.csv")) for mgf in mgf_files]

    ctx = mp.get_context("fork")
    with ctx.Pool(processes=mp.cpu_count(), initializer=init_worker,
                  initargs=(searcher, lib_ids, lib_names, precursors)) as pool:
        list(tqdm(pool.imap_unordered(process_one_file, tasks), total=len(tasks), ncols=80))

    print(">>> 全部完成!")

if __name__ == "__main__":
    parallel_identity_search()
