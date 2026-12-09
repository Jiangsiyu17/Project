import pandas as pd
import pubchempy as pcp
from tqdm import tqdm  # 引入进度条模块

# 读取表格
df = pd.read_excel("/data2/jiangsiyu/project/antitumor_standards/611_matabolites/纪老师所需标准品列表.xlsx")
df.columns = df.columns.str.strip()
cas_col = "CAS Number"
cas_list = df[cas_col].dropna().astype(str).unique()

# 查询 SMILES
results = []
for cas in tqdm(cas_list, desc="查询SMILES中", unit="个"):
    try:
        compounds = pcp.get_compounds(cas, 'name')
        if compounds:
            smiles = compounds[0].canonical_smiles
        else:
            smiles = None
    except Exception:
        smiles = None
    results.append({'CAS Number': cas, 'SMILES': smiles})

# 合并并导出
df_smiles = pd.DataFrame(results)
df[cas_col] = df[cas_col].astype(str)
df_result = pd.merge(df, df_smiles, on="CAS Number", how="left")
df_result.to_excel("/data2/jiangsiyu/project/antitumor_standards/611_matabolites/标准品_带SMILES_CAS匹配.xlsx", index=False)
print("已保存文件：标准品_带SMILES_CAS匹配.xlsx")
