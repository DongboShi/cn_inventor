#!/usr/bin/env python
# -*- coding:utf-8 -*-
# @FileName  :08_features_0501.py
# @Time      :2024/5/1 22:43
# @Author    :FanZhang

import numpy as np
import pandas as pd
import os
import gc
import time
import Levenshtein
import jieba.analyse
from jieba.analyse import extract_tags
from ast import literal_eval

# 遍历指定路径，返回所有文件的完整路径列表
def show_files(path):
    all_files = []
    for home, dirs, files in os.walk(path):  # os.walk已经递归遍历了所有目录
        for file in files:
            all_files.append(os.path.join(home, file))
    return all_files

# 遍历指定路径，返回所有文件夹的完整路径列表
def show_folders(path):
    files_in_grandchild_folders = []
    for home, dirs, files in os.walk(path):  # os.walk已经递归遍历了所有目录
        # 过滤掉一级子目录，只保留孙文件夹
        if not dirs:  # 如果没有子目录，说明当前目录是最底层的目录
            files_in_grandchild_folders.append(home)
    print(files_in_grandchild_folders)
    return files_in_grandchild_folders

# list intersection
# 计算两个列表的交集个数
def lst_intersec(a, b):
    if a and b:  # 简化了None和长度检查
        return len(set(a) & set(b))  # 使用 & 操作符直接求交集
    return 0

# 计算百分比percentage
def lst_per(a,b):
    try:
        value = a/b
    except:
        value = 0
    return value

# values exist
# 检查是否为空值
def zeroifs(x,y):
    return int(bool(x and y and x != [] and y != []))  # 简化逻辑

# strings' similarity
# 计算字符串相似度，使用levenshtein方法
def match_name_lr(name1, name2):
    if name1 and name2 and name1 != '' and name2 != '':
        return Levenshtein.ratio(name1, name2) * 100
    return 0

# Checking each level of geographic similarity
# 计算地理相似度
def calculate_geo_score(i, j, country, province, city, district, road, latitude, longitude):
    if (country[i] != country[j]) or (not country[i] or not country[j]):
        return 0
    level = 1 if (province[i] != province[j]) or (not province[i] or not province[j]) else 2
    level = 3 if (city[i] == city[j]) and city[i] and city[j] else level
    level = 4 if (district[i] == district[j]) and district[i] and district[j] else level
    level = 5 if (road[i] == road[j]) and road[i] and road[j] else level
    level = 6 if (latitude[i] == latitude[j]) and latitude[i] and longitude[i] and latitude[j] and longitude[j] else level
    return level

# geo exists
# 检查地址信息是否存在
def geo_exist(i, j, geo, country, province, city, district, road, latitude, longitude):
    checks = [
        (country[i] != '', country[j] != ''),
        (province[i] != '', province[j] != ''),
        (city[i] != '', city[j] != ''),
        (district[i] != '', district[j] != ''),
        (road[i] != '', road[j] != ''),
        (latitude[i] != '' and longitude[i] != '', latitude[j] != '' and longitude[j] != '')
    ]
    return 1 if any(checks[geo:]) else 0

# citing/cited relationship
# 专利间引用关系
def citing_relationship(i, j, citing_lst, cited_lst, ida):
    if citing_lst[j] and (ida[i] in citing_lst[j]):
        return 1
    elif cited_lst[j] and (ida[i] in cited_lst[j]):
        return 1
    elif citing_lst[i] and (ida[j] in citing_lst[i]):
        return 1
    elif cited_lst[i] and (ida[j] in cited_lst[i]):
        return 1
    else:
        return 0

# citing/cited relationship exists
# 检测是否存在引用关系
def citing_rp_est(i, j, citing_lst, cited_lst):
    citing_lst_est = 1 if citing_lst[i] is not None or citing_lst[j] is not None else 0
    cited_lst_est = 1 if cited_lst[i] is not None or cited_lst[j] is not None else 0
    return [citing_lst_est, cited_lst_est]

# 读取文件
def process_file(file):
    try:
        with open(file, 'r', encoding="utf-8") as f:
            content = f.readlines()
        block_name = os.path.splitext(os.path.basename(file))[0]
        block_values = [p.strip() for p in content]
        return block_name, block_values
    except Exception as e:
        print(f"Error reading {file}: {e}")
        return block_name, []

# 输出文件
def output_file(file, features_data):
    with open(file, 'w', encoding="utf-8") as f:
        for i in features_data[os.path.basename(file).replace('.txt', '')]:
            f.write(f'{i}\n')

# 对专利数据进行预处理，利用literal_eval()将特定字段从字符串转换为列表
def pre_process_data(patents_data):
    for key in ['applicants_lst', 'inventor_lst', 'ipc_class', 'ipc_group']:
        patents_data[key] = [literal_eval(item) if item else [] for item in patents_data[key]]
    # 如果ipc_class和ipc_group为空，则用字符串“none”填充
    patents_data['ipc_class'] = [item if item else ["none"] for item in patents_data['ipc_class']]
    patents_data['ipc_group'] = [item if item else ["none"] for item in patents_data['ipc_group']]
    patents_data['applicants_lst'] = [item if item else ["none"] for item in patents_data['applicants_lst']]
    # 生成关键词并确保每个列表长度为2
    patents_data['keywords'] = [(extract_tags(title, topK=2) + [None, None])[:2]
                                for title in patents_data['patent_title']]
    # print(patents_data['keywords'])

# 主函数，处理专利数据，提取特征，并输出结果
def process_patents(scientist_folder, cnp_pnr_ida_dict, cn_i_cite_g_final_dict, key_lst):
    block_files = show_files(scientist_folder)
    start_input = time.time()
    patents_data = {}
    for file in block_files:
        block_name, block_values = process_file(file)
        patents_data[block_name] = block_values
    pre_process_data(patents_data)  # 预处理专利数据
    print(f'{scientist_folder} input costs {time.time() - start_input}s')

    start = time.time()
    features_data = {k: [] for k in key_lst}  # 初始化用于存储提取的特征的字典
    # check patents data
    # print(patents_data)
    # 遍历专利标题，对每对专利进行特征提取
    if patents_data['patent_title'] and any(patents_data['patent_title']):
        for i in range(len(patents_data['patent_title'])):
            for j in range(i + 1, len(patents_data['patent_title'])):
                if i != j:
                    features_data['patents_cp'].append(f'{patents_data["ida"][i]}_{patents_data["ida"][j]}')
                    # app_i 共同申请人数量
                    app_i_value = lst_intersec(patents_data['applicants_lst'][i],patents_data['applicants_lst'][j])
                    features_data['app_i'].append(app_i_value)
                    features_data['app_i_est'].append(zeroifs(patents_data['applicants_lst'][i],patents_data['applicants_lst'][j]))
                    features_data['app_i_per'].append(max(lst_per(app_i_value, len(patents_data['applicants_lst'][i])),
                                                          lst_per(app_i_value, len(patents_data['applicants_lst'][j]))))
                    # app_s 首位申请人字符串相似度
                    features_data['app_s'].append(match_name_lr(patents_data['app_first'][i], patents_data['app_first'][j]))
                    features_data['app_s_est'].append(zeroifs(patents_data['app_first'][i], patents_data['app_first'][j]))
                    # inventor_i 共同发明人数量
                    inventor_i_value = lst_intersec(patents_data['inventor_lst'][i], patents_data['inventor_lst'][j])
                    features_data['inventor_i'].append(inventor_i_value)
                    features_data['inventor_i_est'].append(zeroifs(patents_data['inventor_lst'][i], patents_data['inventor_lst'][j]))
                    features_data['inventor_i_per'].append(max(lst_per(inventor_i_value, len(patents_data['inventor_lst'][i])),
                                                               lst_per(inventor_i_value, len(patents_data['inventor_lst'][j]))))
                    # ipc_c 共同IPC类别数量
                    ipc_c_value = lst_intersec(patents_data['ipc_class'][i], patents_data['ipc_class'][j])
                    features_data['ipc_c'].append(ipc_c_value)
                    features_data['ipc_c_est'].append(zeroifs(patents_data['ipc_class'][i], patents_data['ipc_class'][j]))
                    features_data['ipc_c_per'].append(max(lst_per(ipc_c_value, len(patents_data['ipc_class'][i])),
                                                          lst_per(ipc_c_value, len(patents_data['ipc_class'][j]))))
                    # ipc_g 共同IPC组别数量
                    ipc_g_value = lst_intersec(patents_data['ipc_group'][i], patents_data['ipc_group'][j])
                    features_data['ipc_g'].append(ipc_g_value)
                    features_data['ipc_g_est'].append(zeroifs(patents_data['ipc_group'][i], patents_data['ipc_group'][j]))
                    features_data['ipc_g_per'].append(max(lst_per(ipc_g_value, len(patents_data['ipc_group'][i])),
                                                          lst_per(ipc_g_value, len(patents_data['ipc_group'][j]))))
                    # title 标题字符串相似度
                    features_data['title'].append(match_name_lr(patents_data['patent_title'][i], patents_data['patent_title'][j]))
                    features_data['title_est'].append(zeroifs(patents_data['patent_title'][i], patents_data['patent_title'][j]))
                    # keywords 分别计算前两个关键词的字符串相似度
                    keywords_i = patents_data['keywords'][i]
                    keywords_j = patents_data['keywords'][j]
                    features_data['keyword1'].append(match_name_lr(keywords_i[0], keywords_j[0]))
                    features_data['keyword2'].append(match_name_lr(keywords_i[1], keywords_j[1]))
                    features_data['keyword1_est'].append(zeroifs(keywords_i[0], keywords_j[0]))
                    features_data['keyword2_est'].append(zeroifs(keywords_i[1], keywords_j[1]))
                    # geo 地理相似度
                    geo_value = calculate_geo_score(i, j, patents_data['country'], patents_data['province'], patents_data['city'],
                                                    patents_data['district'], patents_data['road'], patents_data['latitude'], patents_data['longitude'])
                    features_data['geo'].append(geo_value)
                    features_data['geo_est'].append(geo_exist(i, j, geo_value, patents_data['country'], patents_data['province'], patents_data['city'],
                                                              patents_data['district'], patents_data['road'], patents_data['latitude'], patents_data['longitude']))
                    # citing 引用相似度
                    features_data['citing_rp'].append(citing_relationship(i, j, patents_data['citing_lst'], patents_data['cited_lst'], patents_data['ida']))
                    features_data['citing_lst_est'].append(citing_rp_est(i, j, patents_data['citing_lst'], patents_data['cited_lst'])[0])
                    features_data['cited_lst_est'].append(citing_rp_est(i, j, patents_data['citing_lst'], patents_data['cited_lst'])[1])
                    # citing 引用相似度
                    ida_i = patents_data['ida'][i]
                    ida_j = patents_data['ida'][j]
                    citing_rp_i = 1 if ida_i in cn_i_cite_g_final_dict and ida_j in cn_i_cite_g_final_dict[ida_i] else 0
                    features_data['citing_rp_i'].append(citing_rp_i)
                    # diff_days 申请时间差
                    adate_i = np.datetime64(cnp_pnr_ida_dict.get(patents_data['ida'][i], '9999-12-31'))
                    adate_j = np.datetime64(cnp_pnr_ida_dict.get(patents_data['ida'][j], '9999-12-31'))
                    features_data['diff_days'].append(np.abs(adate_i - adate_j).astype('timedelta64[D]').astype(int))
                    # address_s 地址字符串相似度
                    features_data['address_s'].append(match_name_lr(patents_data['detailed_address'][i], patents_data['detailed_address'][j]))
                    features_data['address_s_est'].append(zeroifs(patents_data['detailed_address'][i], patents_data['detailed_address'][j]))
    print(f'{scientist_folder} calculation costs {time.time()-start}s')
    # check features data
    # print(features_data)
    start_output = time.time()
    file_path = scientist_folder.replace('blocks', 'missing')
    os.makedirs(file_path, exist_ok=True)
    # 直接调用输出文件函数而无需线程池
    for key in key_lst:
        output_file(os.path.join(file_path, f'{key}.txt'), features_data)
    print(f'{file_path} output costs {time.time()-start_output}s')


if __name__ == "__main__":
    # 加载jieba分词器词典
    jieba.load_userdict('raw_data/lexicon.txt')
    # 待提取的特征列表
    key_lst = ['patents_cp', 'app_i', 'app_i_est', 'app_i_per', 'app_s', 'app_s_est',
               'inventor_i', 'inventor_i_est', 'inventor_i_per', 'ipc_c', 'ipc_c_est', 'ipc_c_per',
               'ipc_g', 'ipc_g_est', 'ipc_g_per', 'title', 'title_est',
               'keyword1', 'keyword1_est', 'keyword2', 'keyword2_est',
               'address_s', 'address_s_est', 'geo', 'geo_est',
               'citing_rp', 'citing_lst_est', 'cited_lst_est', 'diff_days']
    preparation_start_time = time.time()
    # 读取引用数据集
    cn_i_cite_g_final = pd.read_csv('../cn_i_cite_g_final.csv')
    cn_i_cite_g_final_dict = {}
    for _, row in cn_i_cite_g_final.iterrows():
        citing_ida = row['citing_ida']  # cn_i_cite_g_final中的citing_ida不需要处理
        cited_ida = row['cited_ida']  # cn_i_cite_g_final中的cited_ida不需要处理
        if citing_ida not in cn_i_cite_g_final_dict:
            cn_i_cite_g_final_dict[citing_ida] = {cited_ida}
        else:
            cn_i_cite_g_final_dict[citing_ida].add(cited_ida)
    del cn_i_cite_g_final
    gc.collect()

    blocks_lst = show_folders('blocks_total_split')
    print(f'get folder time {time.time() - preparation_start_time}')
    # blocks_lst = show_folders('blocks')
    # 读取包含专利申请号的CSV文件，并将其转换为字典
    cnp_pnr_ida = pd.read_csv('../cnp_pnr_ida.csv')
    cnp_pnr_ida_dict = dict(zip(cnp_pnr_ida['ida'], cnp_pnr_ida['adate']))
    del cnp_pnr_ida
    gc.collect()
    print(f'preparation time: {time.time()-preparation_start_time}')
    totaltime_start = time.time()
    # 直接循环调用处理专利的函数，不使用线程池
    for scientist_folder in blocks_lst:
        process_patents(scientist_folder, cnp_pnr_ida_dict, cn_i_cite_g_final_dict, key_lst)
    print(f'total time cost {time.time() - totaltime_start}')
    print('features_total_split finished.')
