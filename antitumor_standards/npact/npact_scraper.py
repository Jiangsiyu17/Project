import requests
import pandas as pd
from bs4 import BeautifulSoup
import time
import random
import os

# 基础 URL
base_url = "https://webs.iiitd.edu.in/raghava/npact/cmpnd4.php?a=NPACT"

# 数据和失败 URL 存储路径
data_file = "/data2/jiangsiyu/project/Anti-tumor_natural_products/3_npact_data.csv"
failed_urls_file = "/data2/jiangsiyu/project/Anti-tumor_natural_products/failed_urls.txt"

# 失败 URL 列表
failed_urls = []

# 请求函数（带重试）
def fetch_page(url, retries=5, timeout=30):
    for attempt in range(retries):
        try:
            response = requests.get(url, timeout=timeout)
            response.raise_for_status()
            return response
        except Exception as e:
            print(f"尝试 {attempt + 1}/{retries} 失败: {e}")
            time.sleep(5)  # 失败后等待5秒
    return None

# 精确提取目标字段的函数
def extract_info(soup, key):
    tag = soup.find('td', string=lambda text: text and key in text)
    if tag:
        value = tag.find_next_sibling('td')
        return value.get_text(strip=True) if value else "N/A"
    return "N/A"

# 爬取范围
start_id = 1
end_id = 1574

# 检查文件是否存在，决定是否写入表头
write_header = not os.path.exists(data_file)

for i in range(start_id, end_id + 1):
    compound_id = f"{i:05d}"
    url = f"{base_url}{compound_id}"

    # 发送请求并解析
    response = fetch_page(url)
    if response is None:
        print(f"爬取失败: {url}")
        failed_urls.append(url)
        continue

    soup = BeautifulSoup(response.text, 'html.parser')
    compound_info = {"NPACT_ID": compound_id}

    # 提取目标字段
    target_keys = ["Compound", "InChi Key", "SMILES", "SMART"]
    for key in target_keys:
        compound_info[key] = extract_info(soup, key)

    # 输出爬取内容
    print(f"成功爬取: {url}")
    print(compound_info)

    # 追加保存数据
    df = pd.DataFrame([compound_info])
    df.to_csv(data_file, mode='a', header=write_header, index=False)

    # 只在第一次写入时包含表头
    write_header = False

    # 随机延迟防止被封
    time.sleep(random.uniform(2, 5))

# 记录失败的 URL
if failed_urls:
    with open(failed_urls_file, "w") as f:
        for url in failed_urls:
            f.write(url + "\n")
    print("失败的 URL 已保存至 failed_urls.txt")

print("爬取任务完成！")
