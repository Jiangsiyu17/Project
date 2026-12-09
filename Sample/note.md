2025.12.23

处理完了245的数据，最后将其整合为了/data2/jiangsiyu/project/1_sample_20251127/ZY_245/all_245_score_0.7.mgf

已放进/data2/jiangsiyu/project/1_sample_20251127/all_sample_score_0.7.mgf

放进了数据库

最终版本为/data2/jiangsiyu/project/1_sample_20251127/all_sample_score_0.7.mgf

## 2026.1.6

处理完了169的数据

在华为云上部署的时候目前还没有加入169的数据

最终的/data2/jiangsiyu/project/1_sample_20251127/all_sample_score_0_1_clean.mgf；/data2/jiangsiyu/project/1_sample_20251127/all_sample_score_0.7_clean.mgf，包括了169 245 的所有的数据

## 2026.3.12

/data2/jiangsiyu/project/1_sample_20251127/20251127_all_nist    这里放的是所有的nist库以及其他标品库匹配的，包含了非抗肿瘤的化合物

/data2/jiangsiyu/project/1_sample_20251127/2026.3.12_kangzhongliu_nist    这里放后面只保留抗肿瘤天然产物的化合物匹配到的结果，目前那些植物文件夹里放得全是用抗肿瘤的跑的结果 （不包括56种瑞香科植物）

在2026.3.12_kangzhongliu_nist文件夹中 all_sample_score_0_1.mgf 是所有的结果文件合起来的，然后进行了rip_nan.py得到all_sample_score_0_1_clean.mgf
然后只保留得分大于0.7的，之后保留峰值强度大于5%的

### text

这个文件夹用于挑出来的那几个植物-化合物对，然后看他们的所有的同属植物中是否含有相应的化合物以及合成通路的中间产物



## 样品处理流程总览（2026-11 整理）

### 1. 数据组织

`Sample` 下按项目/批次保存样品，例如 `3`、`56_thymelaeaceae`、`337`、`1600`、`ZY_110`、`ZY_169`、`ZY_245` 等；部分项目再按 `POS`（正离子）和 `NEG`（负离子）拆分。每个项目通常包含：

- 原始 `mzML` 或仪器导出的 `MGF`；
- 样品元数据 Excel（文件名、物种、部位等）；
- 中间结果：去重后的 MGF、身份检索 CSV、匹配后的 CSV；
- 最终结果：带标准品和样品注释的 `4_P_output.mgf` / `4_N_output.mgf`。

### 2. 原始谱图转换与预筛选

对于只有 mzML 的项目，先运行 `56_thymelaeaceae/mzml_to_mgf.py`：

1. 读取 mzML；
2. 只保留 MS2（`ms level == 2`）；
3. 提取前体 m/z、碰撞谱峰、扫描号、保留时间和电荷；
4. 写成 MGF（`BEGIN IONS ... END IONS`）。

随后运行 `add_title.py`，在每个谱图块后补充 `TITLE=文件名`，使后续结果可以与元数据表按文件名关联。

如果项目需要按母离子预筛选，运行 `shaixuan.py`：从标准品 MGF 读取所有标准品母离子，以 MS1 误差 ±0.01 Da 匹配样品谱图，只把匹配到的谱图写入 `mgf_filter`，并输出 `matched_summary.csv`。

### 3. 标品库身份检索（核心步骤）

各项目的 `1_match.py`（`3`、`56_thymelaeaceae` 以及其他 POS/NEG 目录的同名脚本）流程基本一致：

1. 读取待检索 MGF 和抗肿瘤天然产物标准品库 `1_P_noisy_clean_deduplicated_filtered.mgf`；
2. 用 `ms_entropy.FlashEntropySearch` 建立库索引；
3. 对每条查询谱先清洗 MS2 峰：最小峰间距 0.02 Da、噪声阈值 1%、最多保留 100 个峰；
4. 以 MS1 容差 0.01 Da、MS2 容差 0.02 Da 做 identity search；
5. 每条查询保留 Top 10，输出 `identity_search_results/*_identity_top10.csv`。

结果 CSV 的关键字段包括：`query_name`、`precursor_mz`、`matched_spectrum_id`、标准品 `name`、`score`、离子模式和电荷。

### 4. 检索结果去重

运行 `2_dedup.py`：遍历 `identity_search_results` 下的 CSV，按标准品 `name` 分组并保留得分最高的一条，再合并为 `2_identity_output.csv`。

注意：当前脚本默认是在“每个 CSV 内”按 `name` 去重；跨所有文件再次按 `name` 去重的代码被注释掉了。如需全项目只保留每个标准品一条结果，需要显式打开该段逻辑。

### 5. 补充植物/样品元数据

运行 `3_add_plants_name.py`，把检索结果与 Excel 元数据表合并，生成 `3_finally_match.csv`。

- 普通项目 `3`：从 `query_name` 提取原始文件名前缀，与 metadata 的 `filename` 匹配；
- 瑞香科项目：从查询名提取样品编号和植物部位，与 `Sample Number` 匹配；
- 统一输出字段：`Chinese_name`、`Latin_name`、`Tissue`。

如果合并后出现大量空值，优先检查 query 的 TITLE 格式、Excel 文件名列是否包含 `.mzML` 后缀，以及正负离子项目使用的元数据表是否对应。

### 6. 把匹配结果写回 MGF

运行 `4_convert_mgf.py`，按 `query_name/TITLE` 找回原始谱图，并在谱图中插入：

`STANDARD`、`Chinese_name`、`Latin_name`、`Tissue`、`PRECURSOR_MZ`、`SCORE`、`matched_spectrum_id`。

输出为 `4_P_output.mgf` 或 `4_N_output.mgf`。这是后续合并和入库使用的带注释谱图。

### 7. 补充 SMILES、数据库和离子模式

运行 `5_add_smiles.py`：以 `matched_spectrum_id` 对照标准品 MGF 中的 `STANDARD_ID`，回填 `SMILES` 和 `DATABASE`，并写入 `IONMODE`。当前 `3` 和 `56_thymelaeaceae` 脚本写入的是 `IONMODE=positive`；负离子目录应确认脚本是否已改为 `negative`，不要直接沿用正离子版本。

### 8. 多批次合并与质量筛选

1. 用 `N+P.py` 合并各项目的 POS/NEG `4_*_output.mgf`，得到总文件（当前示例为 `20260529_sample_new/all_sample_score_0_1_new.mgf`）；
2. 用 `score_0.7.py` 保留 `SCORE > 0.7` 的谱图，输出 `all_sample_score_0.7_new.mgf`；
3. 用 `rip_nan.py` 删除 `Chinese_name`、`Latin_name`、`Tissue` 同时为 `nan` 的谱图，得到 clean 文件；
4. 用 `change_float.py` 把 `matched_spectrum_id=123.0` 规范成整数形式 `matched_spectrum_id=123`；
5. 用 `0.05intensity.py` 按每个谱图最大峰强度的 5% 过滤低强度峰，得到最终 clean MGF。

建议实际执行顺序为：

`合并 → score>0.7 → 删除无元数据谱图 → 规范 ID → 5% 峰强过滤`。

### 9. 最终产物与用途

- `4_P_output.mgf` / `4_N_output.mgf`：单个项目的带注释匹配结果；
- `*_identity_top10.csv`：逐文件身份检索明细；
- `3_finally_match.csv`：加入植物名称和部位后的表格结果；
- `all_sample_score_0_1_new.mgf`：各项目合并的初始结果；
- `all_sample_score_0.7_new_clean.mgf` 或同类文件：经过得分、元数据和峰强度筛选的最终结果；
- `text/`：针对特定植物—化合物对的同属植物检索和通路中间体分析，不属于常规样品主流程。

### 10. 复现时的检查清单

- 输入 MGF 是否有 `TITLE`、`PEPMASS` 和峰列表；
- 正负离子是否使用了正确的标准品库和 `IONMODE`；
- `MS1_TOL=0.01 Da`、`MS2_TOL=0.02 Da` 是否符合本批次要求；
- 元数据 Excel 的文件名/样品编号能否与 query TITLE 一一对应；
- 去重是按文件内还是跨项目全局执行；
- 运行前确认脚本中的绝对路径仍指向当前目录（部分旧脚本仍引用 `/data2/jiangsiyu/project/1_sample_20251127`）；
- 最终合并前检查各 `4_*_output.mgf` 是否存在，避免 `N+P.py` 因缺文件中断。
