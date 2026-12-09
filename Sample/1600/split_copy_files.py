#!/usr/bin/env python3
import os
import shutil

# ========= 参数设置 =========
src_dir = "/data2/jiangsiyu/project/samples/massive-ftp.ucsd.edu/1600/mgf/pos_withfile"        # ✅ 原始文件夹路径（修改）
dest_dir = "/data2/jiangsiyu/project/samples/massive-ftp.ucsd.edu/1600/pos_split"  # ✅ 目标文件夹路径（修改）
group_size = 160                   # ✅ 每组文件数量

# ========= 创建目标目录 =========
os.makedirs(dest_dir, exist_ok=True)

# ========= 获取所有文件 =========
files = [f for f in os.listdir(src_dir) if os.path.isfile(os.path.join(src_dir, f))]
files.sort()  # 可选：按文件名排序

total = len(files)
group_num = 1

print(f"📁 共检测到 {total} 个文件，准备每组 {group_size} 个。")

# ========= 按组复制文件 =========
for i in range(0, total, group_size):
    group_folder = os.path.join(dest_dir, f"group_{group_num}")
    os.makedirs(group_folder, exist_ok=True)

    group_files = files[i:i + group_size]
    print(f"👉 正在复制第 {group_num} 组 ({len(group_files)} 个文件)...")

    for f in group_files:
        src_path = os.path.join(src_dir, f)
        dest_path = os.path.join(group_folder, f)
        shutil.copy2(src_path, dest_path)  # ✅ 保留元数据复制

    group_num += 1

print(f"✅ 完成！共分为 {group_num - 1} 组。输出路径：{dest_dir}")
