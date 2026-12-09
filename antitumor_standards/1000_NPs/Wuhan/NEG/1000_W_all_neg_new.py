import os
from pyteomics import mzml
import pickle

def extract_spectra_with_metadata_from_folder(folder_path):
    """
    从文件夹中的所有 .mzML 文件提取二级谱图信息（包括保留时间、母离子质量、母离子强度、碎片信息等）。

    Parameters:
        folder_path (str): 存放 .mzML 文件的文件夹路径。

    Returns:
        list: 包含每个谱图信息的字典列表。
    """
    spectra_data = []

    # 遍历文件夹中的所有 .mzML 文件
    for file_name in os.listdir(folder_path):
        file_path = os.path.join(folder_path, file_name)
        if os.path.isfile(file_path) and file_name.endswith(".mzML"):
            print(f"Processing file: {file_path}")

            # 打开 mzML 文件提取信息
            with mzml.MzML(file_path) as reader:
                for spectrum in reader:
                    # 获取 MS 级别
                    ms_level = spectrum.get("ms level", None)
                    
                    # 仅处理二级谱图 (MS2)
                    if ms_level != 2:
                        continue

                    # 获取保留时间 (Retention Time)
                    retention_time = None
                    if "scanList" in spectrum:
                        scans = spectrum["scanList"].get("scan", [])
                        if len(scans) > 0:
                            retention_time = scans[0].get("scan start time", None)

                    # 获取母离子质量 (Precursor m/z) 和母离子强度
                    precursor_mz = None
                    precursor_intensity = None
                    if "precursorList" in spectrum:
                        precursors = spectrum["precursorList"].get("precursor", [])
                        if len(precursors) > 0:
                            selected_ions = precursors[0].get("selectedIonList", {}).get("selectedIon", [])
                            if len(selected_ions) > 0:
                                precursor_mz = selected_ions[0].get("selected ion m/z", None)
                                precursor_intensity = selected_ions[0].get("peak intensity", None)

                    # 获取碎片的 m/z 和强度数据
                    mz_array = spectrum.get("m/z array", [])
                    intensity_array = spectrum.get("intensity array", [])
                    number_of_fragments = len(mz_array)  # 碎片粒子数量

                    # 将提取的信息存储为字典
                    spectrum_data = {
                        "file_name": file_name,  # 文件名
                        "ms_level": ms_level,  # 质谱级别
                        "retention_time": retention_time,  # 保留时间
                        "precursor_mz": precursor_mz,  # 母离子质量
                        "precursor_intensity": precursor_intensity,  # 母离子强度
                        "number_of_fragments": number_of_fragments,  # 碎片粒子数量
                        "mz_array": mz_array,  # 碎片的 m/z 数组
                        "intensity_array": intensity_array,  # 碎片的强度数组
                    }
                    spectra_data.append(spectrum_data)

    return spectra_data


def save_to_pickle(data, output_file):
    """
    将数据保存为 pickle 文件。

    Parameters:
        data (object): 要保存的数据。
        output_file (str): 输出 pickle 文件路径。
    """
    with open(output_file, "wb") as f:
        pickle.dump(data, f)
    print(f"Data saved to {output_file}")


# 主程序
if __name__ == "__main__":
    # 设置文件夹路径和输出路径
    folder_path = "/home/jiangsiyu/project/antineoplastic/1000_NPs/Wuhan/negative/mzML"  # 替换为你的 .mzML 文件夹路径
    output_pickle = "/home/jiangsiyu/project/antineoplastic/1000_NPs/Wuhan/1000_W_neg_spectra.pkl"  # 替换为输出文件路径

    # 提取谱图及相关信息
    print("Extracting spectra from mzML files in the folder...")
    spectra_with_metadata = extract_spectra_with_metadata_from_folder(folder_path)

    # 打印提取结果的概览
    print(f"Extracted {len(spectra_with_metadata)} spectra from the folder.")

    # 将提取的数据保存到 .pkl 文件
    save_to_pickle(spectra_with_metadata, output_pickle)
