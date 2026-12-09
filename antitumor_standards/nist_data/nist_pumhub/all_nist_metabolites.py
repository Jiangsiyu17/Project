import os
from matchms.importing import load_from_mgf

def get_antitumor_inchikeys(antitumor_mgf_files):
    """从抗肿瘤化合物 MGF 文件中提取所有 InChIKey"""
    antitumor_keys = set()
    for mgf_file in antitumor_mgf_files:
        if os.path.exists(mgf_file):
            spectra = load_from_mgf(mgf_file)
            for spec in spectra:
                inchikey = spec.get("inchikey")
                if inchikey:
                    antitumor_keys.add(inchikey)
        else:
            print(f"警告: 找不到抗肿瘤 MGF 文件 {mgf_file}")
    return antitumor_keys

def tag_nist_mgf(nist_input_file, nist_output_file, antitumor_keys):
    """
    遍历 NIST MGF 文件，为每条谱图增加 ANTITUMOR 字段
    并统计匹配到的抗肿瘤谱图数量
    """
    if not os.path.exists(nist_input_file):
        print(f"跳过: 找不到文件 {nist_input_file}")
        return 0
    
    matched_count = 0  # 匹配到抗肿瘤化合物的数量
    
    with open(nist_input_file, 'r', encoding='utf-8') as f_in, \
         open(nist_output_file, 'w', encoding='utf-8') as f_out:
        
        entry_buffer = []
        is_antitumor = False
        
        for line in f_in:
            entry_buffer.append(line)
            line_strip = line.strip()
            
            # 判断是否为抗肿瘤化合物
            if line_strip.startswith("INCHIKEY="):
                current_inchikey = line_strip.split("=")[1]
                if current_inchikey in antitumor_keys:
                    is_antitumor = True
            
            # 到达谱图结尾时写入
            if line_strip == "END IONS":
                new_entry = []
                for l in entry_buffer:
                    new_entry.append(l)
                    if l.startswith("COMPOUND_NAME="):
                        status = "TRUE" if is_antitumor else "FALSE"
                        new_entry.append(f"ANTITUMOR={status}\n")
                
                if is_antitumor:
                    matched_count += 1
                
                f_out.writelines(new_entry)
                entry_buffer = []
                is_antitumor = False
    
    print(f"处理完成: {nist_input_file} -> {nist_output_file}, 匹配到 {matched_count} 条抗肿瘤谱图")
    return matched_count

# =========================
# 配置部分
# =========================

# 1. 抗肿瘤化合物 MGF 文件
antitumor_mgf_files = [
    "/data2/jiangsiyu/project/antitumor_standards/nist_data/last_nist_acnpd_npact/P_antitumor_nist.mgf",
    "/data2/jiangsiyu/project/antitumor_standards/nist_data/last_nist_acnpd_npact/N_antitumor_nist.mgf"
]

# 2. NIST MGF 文件 (正负离子)
nist_mgf_files = [
    ("/data2/jiangsiyu/project/antitumor_standards/nist_data/nist_pumhub/nist_positive_deduplicated.mgf", "/data2/jiangsiyu/project/antitumor_standards/nist_data/nist_pumhub/nist_positive_deduplicated_tagged.mgf"),
    ("/data2/jiangsiyu/project/antitumor_standards/nist_data/nist_pumhub/nist_negative_deduplicated.mgf", "/data2/jiangsiyu/project/antitumor_standards/nist_data/nist_pumhub/nist_negative_deduplicated_tagged.mgf")
]

# =========================
# 执行
# =========================

# 提取抗肿瘤 InChIKey
antitumor_keys = get_antitumor_inchikeys(antitumor_mgf_files)
print(f"共提取 {len(antitumor_keys)} 个抗肿瘤化合物 InChIKey\n")

# 遍历 NIST 文件并统计匹配数量
total_matches = {}
for input_file, output_file in nist_mgf_files:
    count = tag_nist_mgf(input_file, output_file, antitumor_keys)
    total_matches[input_file] = count

print("\n=== 匹配统计结果 ===")
for f, c in total_matches.items():
    print(f"{f}: 匹配到 {c} 条抗肿瘤谱图")
print("====================")