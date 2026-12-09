# 2026.0316

## nist_pmhub文件

/data2/jiangsiyu/project/antitumor_standards/nist_data/nist_pumhub/nist_pmhub.py

用nist和pmhub上的代谢物对比，筛出nist中都是代谢物的谱图，得到

project/antitumor_standards/nist_data/nist_pumhub/nist_negative_filtered.mgf（总谱图数: 161758
匹配保留: 102404）；

project/antitumor_standards/nist_data/nist_pumhub/nist_positive_filtered.mgf（总谱图数: 609248
匹配保留: 366036）

对这两个文件自身进行去重，按inchikey的前14位进行去重

得：/data2/jiangsiyu/project/antitumor_standards/nist_data/nist_pumhub/nist_negative_deduplicated.mgf；/data2/jiangsiyu/project/antitumor_standards/nist_data/nist_pumhub/nist_positive_deduplicated.mgf


## nist_pmhub_npact

/data2/jiangsiyu/project/antitumor_standards/nist_data/nist_pmhub_npact/nist_pmhub_npact.py

用npact的与清理过只保留代谢物的nist的匹配，然后得到npact中与这个的匹配mgf

P:/data2/jiangsiyu/project/antitumor_standards/nist_data/nist_pmhub_npact/P_npact_nist_pmhub.mgf

N：/data2/jiangsiyu/project/antitumor_standards/nist_data/nist_pmhub_npact/N_npact_nist_pmhub.mgf

## nist_pmhub_acnpd

/data2/jiangsiyu/project/antitumor_standards/nist_data/nist_pmhub_acnpd/nist_pmhub_acnpd.py

用acnpd的与只含代谢物的nist库匹配得到的mgf

P：/data2/jiangsiyu/project/antitumor_standards/nist_data/nist_pmhub_acnpd/P_acnpd_nist_pmhub.mgf

N：/data2/jiangsiyu/project/antitumor_standards/nist_data/nist_pmhub_acnpd/N_acnpd_nist_pmhub.mgf

## nist_acnpd_napct

/data2/jiangsiyu/project/antitumor_standards/nist_data/nist_acnpd_npact/hebingquchong.py 这个是对npact以及ncapd这两个对比下来的抗肿瘤的化合物进行合并去重得到的在nist库中有抗肿瘤性质的化合物
