#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import re

# 输入输出文件
input_mgf = "/data2/jiangsiyu/project/Sample/20260529_sample_new/all_sample_score_0.7_new_clean.mgf"
output_mgf = "/data2/jiangsiyu/project/Sample/20260529_sample_new/1_all_sample_score_0.7_new_clean.mgf"

# 匹配：
# matched_spectrum_id=17027.0
pattern = re.compile(
    r'^(matched_spectrum_id=)(\d+)\.0\s*$',
    re.IGNORECASE
)

with open(input_mgf, "r", encoding="utf-8", errors="ignore") as fin, \
     open(output_mgf, "w", encoding="utf-8") as fout:

    modified = 0

    for line in fin:
        line_strip = line.rstrip("\n")

        m = pattern.match(line_strip)

        if m:
            newline = f"{m.group(1)}{m.group(2)}\n"
            fout.write(newline)
            modified += 1
        else:
            fout.write(line)

print("完成")
print("修改数量:", modified)
print("输出文件:", output_mgf)