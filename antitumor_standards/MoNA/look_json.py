import json

with open("/data2/jiangsiyu/project/antitumor_standards/MoNA/MoNA-export-LC-MS_Spectra.json", "r", encoding="utf-8") as f:
    data = json.load(f)

print(type(data))  # dict 还是 list

if isinstance(data, dict):
    print(data.keys())

elif isinstance(data, list):
    print(len(data))
    print(data[0])  # 看第一条结构