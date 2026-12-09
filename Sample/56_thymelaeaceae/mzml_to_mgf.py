import os
from pyteomics import mzml

def mzml_to_mgf(input_file, output_file):
    with mzml.read(input_file) as reader, open(output_file, 'w') as writer:
        for spectrum in reader:

            # 只保留MS2
            if spectrum.get("ms level") != 2:
                continue

            mz = spectrum['m/z array']
            intensity = spectrum['intensity array']

            precursor_mz = None
            charge = 1
            rt = spectrum.get("scanList", {}).get("scan", [{}])[0].get("scan start time", None)

            if "precursorList" in spectrum:
                precursor = spectrum["precursorList"]["precursor"][0]
                selected = precursor["selectedIonList"]["selectedIon"][0]
                precursor_mz = selected.get("selected ion m/z")
                charge = selected.get("charge state", 1)

            if precursor_mz is None:
                continue

            scan_num = spectrum.get("id", "0")

            writer.write("BEGIN IONS\n")
            writer.write(f"SCANS={scan_num}\n")
            writer.write(f"PEPMASS={precursor_mz}\n")
            writer.write(f"CHARGE={charge}+\n")

            if rt:
                writer.write(f"RTINSECONDS={rt}\n")

            writer.write("MSLEVEL=2\n")

            for m, i in zip(mz, intensity):
                writer.write(f"{m} {i}\n")

            writer.write("END IONS\n\n")


def batch_convert_mzml_to_mgf(input_folder, output_folder):
    os.makedirs(output_folder, exist_ok=True)

    files = [f for f in os.listdir(input_folder) if f.lower().endswith(".mzml")]

    for f in files:
        input_path = os.path.join(input_folder, f)
        output_name = os.path.splitext(f)[0] + ".mgf"
        output_path = os.path.join(output_folder, output_name)

        print(f"🚀 正在转换: {f}")
        mzml_to_mgf(input_path, output_path)
        print(f"✅ 完成: {output_name}")


# 路径
input_folder = "/data2/jiangsiyu/project/1_sample_20251127/56_thymelaeaceae/mzML"
output_folder = "/data2/jiangsiyu/project/1_sample_20251127/56_thymelaeaceae/mgf"

batch_convert_mzml_to_mgf(input_folder, output_folder)