# `1000_NPs` 文件来源与处理流程

本文档根据目录内现存的 Python 脚本、Jupyter Notebook、文件修改时间、脚本输入输出路径和 MGF 实际统计整理。

## 最终用于全库合并的文件

- `NEG/3_1000_N_spectra_renamed_tagged_add_database.mgf`
- `POS/3_1000_P_spectra_renamed_tagged_add_database.mgf`

这两个文件后来作为 ATNP 来源之一合并进 `ALL_standard_clean`。

当前统计：

| 模式 | 总谱图数 | `ANTITUMOR=TRUE` | `DATABASE=ATNP` |
|---|---:|---:|---:|
| 负离子 | 1,220 | 1,213 | 1,213 |
| 正离子 | 2,157 | 2,157 | 2,157 |

负离子中有 7 条谱图缺少 `COMPOUND_NAME`/`SMILES` 等注释，因此没有被后续脚本添加 `ANTITUMOR=TRUE` 和 `DATABASE=ATNP`。

## 数据来源

数据主要来自深圳和武汉两批正、负离子质谱实验：

- `Shenzhen/mgf/NEG/NEG_mgf/`
- `Shenzhen/mgf/POS/POS_mgf/`
- `Wuhan/mgf/NEG/neg_mgf/`
- `Wuhan/mgf/POS/pos_mgf/`

目录中还保留了更早的 mzML、pickle、Excel 和旧版 notebook。最终根目录 MGF 的修改时间与 2025-11-12 的 `*_search_2.ipynb` 处理结果一致，因此以下说明以较新的 `search_2` 流程为主。

参考化合物表：

- `1000_母离子质量_2.xlsx`

相关原始/参考表还包括：

- `1000_母离子质量.xlsx`
- `ACNPD抗肿瘤天然产物.xlsx`
- `CompList.xlsx`

现存代码没有完整记录 `ACNPD抗肿瘤天然产物.xlsx` 到 `1000_母离子质量_2.xlsx` 的生成过程，因此是否已在 Excel 上游完成人工抗肿瘤筛选，需要结合表的来源进一步确认。

## 最新一轮 MGF 处理流程

### 1. 按 Group 和母离子质量初筛

使用的 notebook：

- `Shenzhen/mgf/NEG/1000_S_N_search_2.ipynb`
- `Wuhan/mgf/NEG/1000_W_N_search_2.ipynb`
- `Shenzhen/mgf/POS/1000_S_P_search_2.ipynb`
- `Wuhan/mgf/POS/1000_W_P_search_2.ipynb`

Notebook 从输入 MGF 文件名中提取 Group 编号，再与 `1000_母离子质量_2.xlsx` 中相同 Group 的理论质量匹配。

负离子匹配的加合物：

```text
[M-H]-
[M-Cl]-
```

正离子匹配的加合物：

```text
[M+H]+
[M+Na]+
```

初筛参数：

| 数据 | 初筛质量容差 |
|---|---:|
| 深圳负离子 | 10 ppm |
| 武汉负离子 | 30 ppm |
| 深圳正离子 | 30 ppm |
| 武汉正离子 | 30 ppm |

匹配后按 Group 分别生成 `group_*_spectra.mgf`，存入各站点的 `1_NEG`、`1_1_NEG` 或 `1_POS` 目录。

### 2. 每组选择代表谱图

Notebook 将母离子质量接近的谱图归组，并选择 metadata 中母离子强度最高的一条作为代表谱图。

使用的母离子质量容差：

- 负离子：5 ppm
- 正离子：30 ppm

代码中虽然定义了 `rt_tolerance_sec = 30`，但当前分组实现没有实际使用保留时间条件，因此并非严格的“质量加保留时间”联合筛选。

处理结果写入各站点的 `2_NEG`、`2_1_NEG` 或 `2_POS` 目录。

### 3. 二次匹配并添加化合物注释

再次使用 `1000_母离子质量_2.xlsx`，在相同 Group 内按理论质量匹配，并添加：

- `ProductName`
- `Formula`
- `Smiles`
- `Group`
- `ADDUCT`
- `IONMODE`

二次注释容差：

- 负离子：20 ppm
- 正离子：30 ppm

输出：

- `Shenzhen/mgf/NEG/3_NEG/merged_filtered_annotated.mgf`：636 条
- `Wuhan/mgf/NEG/3_1_NEG/merged_filtered_annotated.mgf`：584 条
- `Shenzhen/mgf/POS/3_POS/merged_filtered_annotated.mgf`：1,268 条
- `Wuhan/mgf/POS/3_POS/merged_filtered_annotated.mgf`：889 条

重要：Notebook 中 `all_spectra.append(spec)` 位于“是否匹配成功”的判断之外，所以二次注释失败的谱图也会进入 `merged_filtered_annotated.mgf`。负离子最终出现的 7 条未注释谱图与此逻辑一致。

### 4. 合并深圳和武汉数据

负离子：

```text
深圳 636 + 武汉 584 = 1,220 条
```

输出：

- `NEG/1_1000_N_spectra.mgf`

正离子：

```text
深圳 1,268 + 武汉 889 = 2,157 条
```

输出：

- `POS/1000_P_spectra.mgf`

`hebing.ipynb` 中可以看到深圳、武汉文件直接拼接合并的旧版代码，但其中仍保留 `/home/jiangsiyu/project/antineoplastic/` 旧路径。当前最终文件的数量与新一轮四个 `merged_filtered_annotated.mgf` 完全相加一致。

注意：`NEG/1000_N_spectra.mgf` 是 2025-06 的较早版本；较新的负离子合并底稿是 2025-11 的 `NEG/1_1000_N_spectra.mgf`。

### 5. 统一化合物名称字段

脚本：`xiugaiziduan.py`

脚本前半部分虽然目前被注释，但记录了当时的字段修改逻辑：

```text
PRODUCTNAME=...  →  COMPOUND_NAME=...
```

输出：

- `NEG/2_1000_N_spectra_renamed.mgf`
- `POS/2_1000_P_spectra_renamed.mgf`

谱图数在该步骤中不变：负离子 1,220 条，正离子 2,157 条。

### 6. 添加抗肿瘤标签

脚本：`xiugaiziduan.py`

该脚本在每个 `COMPOUND_NAME` 字段后直接添加：

```text
ANTITUMOR=TRUE
```

输出：

- `NEG/3_1000_N_spectra_renamed_tagged.mgf`
- `POS/3_1000_P_spectra_renamed_tagged.mgf`

这里不是根据抗肿瘤活性逐条判断，而是对所有具有 `COMPOUND_NAME` 的谱图统一添加 `TRUE`。因此该标签是否可靠，取决于上游 `1000_母离子质量_2.xlsx` 是否已经是经过确认的抗肿瘤天然产物名单。

负离子有 7 条谱图没有 `COMPOUND_NAME`，所以只有 1,213/1,220 条被添加 `ANTITUMOR=TRUE`。正离子 2,157 条全部添加成功。

### 7. 添加 ATNP 数据库标签

脚本：`add_database.py`

该脚本在每个 `SMILES` 字段后添加：

```text
DATABASE=ATNP
```

输出：

- `NEG/3_1000_N_spectra_renamed_tagged_add_database.mgf`
- `POS/3_1000_P_spectra_renamed_tagged_add_database.mgf`

脚本只在存在 `SMILES` 时添加数据库标签。因此负离子 7 条未注释谱图也没有 `DATABASE=ATNP`，最终带 ATNP 标签的负离子谱图为 1,213 条；正离子为 2,157 条。

## 文件版本判断

主要版本关系如下：

```text
站点原始 MGF
  → search_2 notebook 按 Group/质量筛选
  → 选择代表谱图
  → 二次匹配并注释
  → 深圳和武汉合并
  → 1_1000_N_spectra.mgf / 1000_P_spectra.mgf
  → 2_*_renamed.mgf
  → 3_*_renamed_tagged.mgf
  → 3_*_renamed_tagged_add_database.mgf
```

目录中 2025 年 2 月生成的 pickle、summary Excel、`*_search_new.ipynb` 和早期输出属于旧一轮处理过程。2025 年 11 月的 `*_search_2.ipynb` 及其结果是生成当前最终 MGF 的较新处理链；2026 年 3 月和 5 月又完成了字段统一、标签添加及数据库字段添加。
