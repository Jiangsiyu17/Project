# `ALL_standard_clean/2` 文件来源与处理流程

本文档根据 `ALL_standard_clean` 目录中现存脚本、脚本内写明的输入/输出路径、文件修改时间和 MGF 字段统计整理。

## 当前主要文件

- `1_N_noisy_clean_deduplicated_filtered.mgf`：负离子最终全库版本，2026-06-04 更新。
- `1_P_noisy_clean_deduplicated_filtered.mgf`：正离子最终全库版本，2026-06-04 更新。
- `N.xlsx`、`P.xlsx`、`all_compounds.xlsx`：由上述两个 MGF 导出的元数据表。
- `1_N_noisy_clean_deduplicated_filtered_ATNP.mgf`：2026-09-02 从负离子最终全库中按 `DATABASE=ATNP` 提取。
- `1_P_noisy_clean_deduplicated_filtered_ATNP.mgf`：2026-09-02 从正离子最终全库中按 `DATABASE=ATNP` 提取。

## 已确认的处理流程

### 1. 合并原始数据库

脚本：`../hebing.py`

输出：

- `../N.mgf`
- `../P.mgf`

现版 `hebing.py` 中可以确认负离子合并了以下来源：

1. `611_matabolites/2_611_all_N_output_tagged_add_fields.mgf`
2. `1000_NPs/NEG/3_1000_N_spectra_renamed_tagged_add_database.mgf`
3. NIST 负离子数据
4. MoNA 负离子数据

`P.mgf` 的生成时间早于当前 `hebing.py`，但现版脚本只保留了负离子配置，因此正离子的完整合并输入列表无法仅靠当前脚本完全复原。根据目录结构和后续流程，正离子使用了对应的正离子来源。

重要：该脚本会把所有输入中的 `DATABASE=In-House` 改成 `DATABASE=ATNP`。由于 NIST 等文件中也存在 `DATABASE=In-House`，因此最终文件中的 `DATABASE=ATNP` 不严格等于 `611_matabolites + 1000_NPs`。

### 2. 去除高熵噪声谱图

脚本：`../1_noisy_clean.py`

输入：

- `../N.mgf`
- `../P.mgf`

输出：

- `../N_noisy_clean.mgf`
- `../P_noisy_clean.mgf`

判定为噪声并删除的条件：

```text
normalized entropy >= 0.8
且 spectral entropy >= 3.0
```

### 3. 规范母离子质量并去重

脚本：`../2_dedup.py`

输入：`N/P_noisy_clean.mgf`

输出：`N/P_noisy_clean_deduplicated.mgf`

处理内容：

1. 优先使用 `PEPMASS`，无效时使用 `PRECURSOR_MZ`。
2. 两种母离子质量都无效的谱图被删除。
3. 缺少有效 InChIKey 且无法由 SMILES 生成 InChIKey 的谱图被删除。
4. 使用 `InChIKey` 前 14 位和母离子质量组成去重键。
5. 重复谱图仅保留总峰强度最高的一条。

### 4. 峰过滤及元数据清理

脚本：`../3_clean_0.05.py`

输入：`N/P_noisy_clean_deduplicated.mgf`

输出：

- `../3_N_noisy_clean_deduplicated.mgf`
- `../3_P_noisy_clean_deduplicated.mgf`

处理内容：

1. 只保留强度不低于该谱图最大峰强度 5% 的峰。
2. 清理 `STANDARD`、`TITLE`、`COMPOUND_NAME`、`NAME` 中的引号和中文尾部。
3. 删除没有 `COMPOUND_NAME` 的谱图。
4. 将 `TITLE` 统一为 `COMPOUND_NAME`。

### 5. 形成两个不同分支

#### 全库分支

文件：

- `../4_N_noisy_clean_deduplicated.mgf`
- `../4_P_noisy_clean_deduplicated.mgf`
- `../5_N_noisy_clean_deduplicated_filtered.mgf`
- `../5_P_noisy_clean_deduplicated_filtered.mgf`

该分支仍然同时包含 `ANTITUMOR=TRUE` 和 `ANTITUMOR=FALSE`。

#### 只保留抗肿瘤标记的分支

脚本：`../antitumor.py`

该脚本从 `4_N/P_noisy_clean_deduplicated.mgf` 中只保留 `ANTITUMOR=TRUE`，生成：

- `../4_N_noisy_clean_deduplicated_antitumor_true.mgf`
- `../4_P_noisy_clean_deduplicated_antitumor_true.mgf`
- 后续对应的 `../5_N/P_noisy_clean_deduplicated_antitumor_true_filtered.mgf`

`2/` 目录中的最终文件不是从这个纯 `ANTITUMOR=TRUE` 分支生成的。

### 6. 删除名单中的疑似非天然产物

脚本：`../5_rip.py`

参考表：`../抗肿瘤天然产物筛选结果.xlsx`

脚本读取表中的 `Product Name`，并把表中列出的“疑似非天然产物”从 MGF 中删除，生成带 `_filtered.mgf` 后缀的文件。

注意：这里的 `filtered` 表示按疑似非天然产物名单进行过滤，不表示最终文件只含 `ANTITUMOR=TRUE`。

### 7. 生成 `2/` 中的最终文件

中间文件：

- `N_noisy_clean_deduplicated_filtered.mgf`
- `P_noisy_clean_deduplicated_filtered.mgf`

脚本：`4_add_id.py`

作用：给每条谱图添加连续的 `STANDARD_ID`，生成 `1_N/P_noisy_clean_deduplicated_filtered.mgf`。现版脚本中的执行入口只写了正离子文件，负离子文件应由相同函数或当时修改过输入路径后生成。

脚本：`change_title.py`

作用：再次把 `TITLE` 修正为 `COMPOUND_NAME`；该脚本会直接覆盖两个 `1_*.mgf` 文件。

脚本：`change_table.py`

作用：读取两个 `1_*.mgf` 的元数据并导出：

- `N.xlsx`
- `P.xlsx`
- `all_compounds.xlsx`

## 当前文件统计与注意事项

`1_N_noisy_clean_deduplicated_filtered.mgf`：

- 总谱图数：16,970
- `DATABASE=ATNP`：3,105
- `ANTITUMOR=TRUE`：3,333
- `ANTITUMOR=FALSE`：13,632
- ATNP 中 `ANTITUMOR=TRUE`：2,730
- ATNP 中 `ANTITUMOR=FALSE`：375

`1_P_noisy_clean_deduplicated_filtered.mgf`：

- 总谱图数：22,552
- `DATABASE=ATNP`：4,430
- `ANTITUMOR=TRUE`：4,811
- `ANTITUMOR=FALSE`：17,622
- ATNP 中 `ANTITUMOR=TRUE`：4,229
- ATNP 中 `ANTITUMOR=FALSE`：201

因此，2026-09-02 生成的两个 `*_ATNP.mgf` 只是按 `DATABASE=ATNP` 提取，并不是严格的抗肿瘤天然产物文件。如果目标是得到 ATNP 中标记为抗肿瘤的谱图，需要同时满足：

```text
DATABASE=ATNP
ANTITUMOR=TRUE
```

另外，611 数据在早期处理中是由脚本统一写入 `ANTITUMOR=TRUE`，并未在 611 目录内逐个依据抗肿瘤活性进行判断。只有当 `纪老师所需标准品列表.xlsx` 本身已经人工筛选时，才能把它视为上游已经完成的抗肿瘤筛选。
