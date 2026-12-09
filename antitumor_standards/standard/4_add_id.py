def add_standard_id(input_file, output_file):
    count = 1

    with open(input_file, "r") as infile, open(output_file, "w") as outfile:
        for line in infile:
            if line.strip() == "BEGIN IONS":
                outfile.write(line)
                outfile.write(f"STANDARD_ID={count}\n")
                count += 1
            else:
                outfile.write(line)

    print(f"{input_file} 处理完成，共添加 {count-1} 个 STANDARD_ID")


# 输入mgf文件
mgf1 = "/data2/jiangsiyu/project/antitumor_standards/standard/3_N_with_inchikey_drop_unknown_deduplicated_add_title.mgf"
mgf2 = "/data2/jiangsiyu/project/antitumor_standards/standard/3_P_with_inchikey_drop_unknown_deduplicated_add_title.mgf"

# 输出文件
out1 = "/data2/jiangsiyu/project/antitumor_standards/standard/4_N_with_inchikey_title_id.mgf"
out2 = "/data2/jiangsiyu/project/antitumor_standards/standard/4_P_with_inchikey_title_id.mgf"

add_standard_id(mgf1, out1)
add_standard_id(mgf2, out2)