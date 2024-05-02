# -*- coding: utf-8 -*-
"""
Created on Sun Dec  3 20:45:36 2023

@author: Killlua
"""

from collections import defaultdict
from tqdm import tqdm
import pandas as pd
import csv
import os
import time
import re
import gc
from concurrent.futures import ProcessPoolExecutor
import logging


logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')


def replace_special_chars(string):
    pattern = r'[\\/:*?"<>|,]'
    return re.sub(pattern, '_', string)


# create multi-layer folders
def create_files(dict, root_path, block_paths, per_folder=100):
    def make_path(path, idx, is_file=False):
        return os.path.join(path, f"{idx // per_folder}" if is_file else f"{idx // per_folder}")

    os.makedirs(root_path, exist_ok=True)
    folder_paths = {}
    for i, key in enumerate(dict):
        folder_index = i // (per_folder ** 2)
        if folder_index not in folder_paths:
            folder_path = os.path.join(root_path, f"{folder_index}")
            os.makedirs(folder_path, exist_ok=True)
            folder_paths[folder_index] = folder_path

        file_folder_path = make_path(folder_paths[folder_index], i, is_file=True)
        if not os.path.exists(file_folder_path):
            os.makedirs(file_folder_path, exist_ok=True)

        file_path = os.path.join(file_folder_path, f"{key}")
        block_paths[key] = file_path


# save every block in json file
def save_blocks_files(block_path, blocks_inventor, blocks_lst):
    try:
        start = time.time()
        # Create the file path
        os.makedirs(block_path, exist_ok=True)
        # Create file
        block_data = {feature: [] for feature in blocks_lst}
        for block_value in blocks_inventor:
            for block_feature in blocks_lst:
                block_data[block_feature].append(f'{block_value[block_feature]}\n')
        for block_feature in blocks_lst:
            with open(os.path.join(block_path, f'{block_feature}.txt'), mode='w', encoding='utf-8') as fl:
                fl.write(''.join(block_data[block_feature]))
        print(f'{block_path} cost {time.time() - start}s.')
    except:
        error_log_path = 'raw_data/fault/fault_block.txt'
        with open(error_log_path, 'a', encoding='utf-8') as f:
            f.write(f'{block_path}\n')
            logging.error(f"Error processing {block_path}: {e}")


blocks_lst = {'ida', 'applicants_lst', 'app_first', 'inventor_lst', 'ipc_class', 'ipc_group',
              'patent_title', 'citing_lst', 'cited_lst', 'citing_i_lst', 'cited_i_lst',
              'country', 'province', 'city', 'district', 'road', 'housenumber',
              'longitude', 'latitude', 'detailed_address', 'application_date'}
if __name__ == "__main__":

    inventor = []
    with open(r'raw_data/inventor_new.csv', mode='r', encoding='utf-8') as file:
        reader = csv.DictReader(file, delimiter=',')
        for row in reader:
            inventor.append(row)

    # take inventors
    inventor_lst = defaultdict(list)
    for i in inventor:
        inventor_lst[i['ida']].append(replace_special_chars(i['inventor']))

    # construct blocks
    blocks = defaultdict(list)
    for inv in tqdm(inventor, desc='inventor processing', total=len(inventor)):
        if (inv['inventor'] != '要求不公布姓名') and (inv['inventor'] != '不公告发明人'):
            blocks[replace_special_chars(inv['inventor'])].append({'ida': inv['ida'], 'inventor_lst': inventor_lst[inv['ida']]})

    # blocks finished, clean inventor
    del inventor
    gc.collect()
    print('pre_blocks finished.')

    # applicants
    applicants = []
    with open(r'raw_data/applicant_new.csv', mode='r', encoding='utf-8') as file:
        reader = csv.DictReader(file, delimiter=',')
        for row in reader:
            applicants.append(row)
    # app_i & take 1st applicant
    applicants_lst = defaultdict(list)
    dict_app_st = {}
    for i in tqdm(applicants, desc='applicants processing', total=len(applicants)):
        applicants_lst[i['ida']].append(i['applicant'])
        app_sq = int(i['applicant_seq'])
        if app_sq == 1:
            dict_app_st[i['ida']] = i['applicant']

    del applicants
    gc.collect()
    print('features about applicants finished.')

    # import cn_ipc
    cn_ipc = []
    with open(r'raw_data/cn_ipc_new.csv', mode='r', encoding='utf-8') as file:
        reader = csv.DictReader(file, delimiter=',')
        for row in reader:
            cn_ipc.append(row)

    # ipc_group & ipc_class
    dict_cn_ipc = {ipc['ida']: {'ipc_class': [], 'ipc_group': []} for ipc in cn_ipc}

    for ipc in tqdm(cn_ipc, desc='cn_ipc processing', total=len(cn_ipc)):
        dict_cn_ipc[ipc['ida']]['ipc_class'].append(ipc['ipc_class'])
        dict_cn_ipc[ipc['ida']]['ipc_group'].append(ipc['ipc_group'])

    del cn_ipc
    gc.collect()
    print('features about ipc finished.')

    # import cn_title
    cn_title = []
    with open(r'raw_data/cn_title_new.csv', mode='r', encoding='utf-8') as file:
        reader = csv.DictReader(file, delimiter=',')
        for row in reader:
            cn_title.append(row)

    # title features
    dict_cn_title = {title['ida']: title['patent_title'] for title in cn_title}

    del cn_title
    gc.collect()
    print('features about title finished.')

    # import address
    address = []
    with open(r'raw_data/formatted_address_1110_new.csv', mode='r', encoding='utf-8') as file:
        reader = csv.DictReader(file, delimiter=',')
        for row in reader:
            address.append(row)

    dict_address = {a['ida']: {'detailed_address': a['详细地址'],
                               'country': a['国家'],
                               'province': a['省份'],
                               'city': a['城市'],
                               'district': a['地址所在的区'],
                               'road': a['街道'],
                               'housenumber': a['门牌'],
                               'latitude': a['纬度'],
                               'longitude': a['经度']} for a in address}

    del address
    gc.collect()
    print('features about address finished.')
    a = 0
    b = 0
    for i in dict_address:
        if (dict_address[i]['country'] == '') and (dict_address[i]['province'] != ''):
            a += 1
        if (dict_address[i]['country'] == '') and (dict_address[i]['province'] == '') and (
                dict_address[i]['city'] != ''):
            b += 1
    print(
        f'{a} data countries are empty and provinces are not; {b} data countries and provinces are empty and cities are not.')

    # citing
    citing = []
    with open(r'raw_data/cn_e_cite_all_new.csv', mode='r', encoding='utf-8') as file:
        reader = csv.DictReader(file, delimiter=',')
        for row in reader:
            citing.append(row)

    # citing_lst
    citing_lst = defaultdict(list)
    for i in citing:
        citing_lst[i['citing_ida']].append(i['cited_ida'])

    cited_lst = defaultdict(list)
    for i in citing:
        cited_lst[i['cited_ida']].append(i['citing_ida'])

    del citing
    gc.collect()
    print('features about citing_examiner finished.')

    # citing_i
    citing_i = []
    with open(r'raw_data/cn_i_cite_g_final_new.csv', mode='r', encoding='utf-8') as file:
        reader = csv.DictReader(file, delimiter=',')
        for row in reader:
            citing_i.append(row)
    # citing_lst
    citing_i_lst = defaultdict(list)
    for i in citing_i_lst:
        citing_i_lst[i['citing_ida']].append(i['cited_ida'])

    cited_i_lst = defaultdict(list)
    for i in citing_i_lst:
        cited_i_lst[i['cited_ida']].append(i['citing_ida'])

    del citing_i
    gc.collect()
    print('features about citing_inventor finished.')

    # application_date
    patent_date = []
    with open(r'raw_data/cnp_pnr_ida_new.csv', mode='r', encoding='utf-8') as file:
        reader = csv.DictReader(file, delimiter=',')
        for row in reader:
            patent_date.append(row)

    dict_date = {adate['ida']: adate['adate'] for adate in patent_date}

    del patent_date
    gc.collect()
    print('features about application_date finished.')

    # complete blocks
    for block in tqdm(blocks, desc='blocks processing', total=len(blocks)):
        for item in blocks[block]:
            item['applicants_lst'] = applicants_lst.get(item['ida'])
            item['app_first'] = dict_app_st.get(item['ida'])
            item['patent_title'] = dict_cn_title.get(item['ida'])
            item['citing_lst'] = citing_lst.get(item['ida'])
            item['cited_lst'] = cited_lst.get(item['ida'])
            item['citing_i_lst'] = citing_i_lst.get(item['ida'])
            item['cited_i_lst'] = cited_i_lst.get(item['ida'])
            item['application_date'] = dict_date.get(item['ida'])
            if dict_cn_ipc.get(item['ida']):
                item['ipc_class'] = dict_cn_ipc.get(item['ida']).get('ipc_class')
                item['ipc_group'] = dict_cn_ipc.get(item['ida']).get('ipc_group')
            else:
                item['ipc_class'] = None
                item['ipc_group'] = None
            if dict_address.get(item['ida']):
                item['detailed_address'] = dict_address.get(item['ida'])['detailed_address']
                item['country'] = dict_address.get(item['ida'])['country']
                item['province'] = dict_address.get(item['ida'])['province']
                item['city'] = dict_address.get(item['ida'])['city']
                item['district'] = dict_address.get(item['ida'])['district']
                item['road'] = dict_address.get(item['ida'])['road']
                item['housenumber'] = dict_address.get(item['ida'])['housenumber']
                item['latitude'] = dict_address.get(item['ida'])['latitude']
                item['longitude'] = dict_address.get(item['ida'])['longitude']
            else:
                item['detailed_address'] = ''
                item['country'] = ''
                item['province'] = ''
                item['city'] = ''
                item['district'] = ''
                item['road'] = ''
                item['housenumber'] = ''
                item['latitude'] = ''
                item['longitude'] = ''
    print('blocks finished.')
    del applicants_lst
    del dict_app_st
    del dict_cn_ipc
    del dict_cn_title
    del citing_lst
    del cited_lst
    del citing_i_lst
    del cited_i_lst
    del dict_address
    gc.collect()

    # delete inventors who only have one patent
    del_inventors = []
    for inventor, patents in tqdm(blocks.items(), desc='block_del_sole_patent', total=len(blocks.items())):
        if len(patents) <= 1:
            del_inventors.append(inventor)

    for i in del_inventors:
        blocks.pop(i, 'pop失败')

    del del_inventors
    gc.collect()

    # 稀有姓名集
    rarename_lst0 = []
    with open('../rarename_list_xmzj_1123.csv', mode='r', encoding='utf-8') as f:
        for line in f.readlines():
            rarename_lst0.append(replace_special_chars(line.split(',')[1]).replace('\n', ''))

    blocks_rarename = {k: blocks[k] for k in rarename_lst0 if k in blocks}

    # Hand-labeled data
    scientists = pd.read_csv('raw_data/scientists_nmclean.csv', encoding = 'utf-8')
    scientists['Name'] = scientists['Name'].apply(lambda x: replace_special_chars(x))
    blocks_sample = {k: blocks[k] for k in scientists['Name'].unique() if k in blocks}

    trained_inventor = rarename_lst0.copy()
    trained_inventor.extend(list(scientists['Name'].unique()))
    trained_inventor = set(trained_inventor)
    for i in trained_inventor:
        blocks.pop(i, 'pop失败')
    # create folders
    block_paths = {}
    create_files(list(blocks.keys()), 'blocks', block_paths, per_folder=100)

    block_rarename_paths = {}
    create_files(list(blocks_rarename.keys()), 'blocks_rarename', block_rarename_paths, per_folder=100)

    block_sample_paths = {}
    create_files(list(blocks_sample.keys()), 'blocks_sample', block_sample_paths, per_folder=100)

    # process pool_all
    start_process = time.time()
    with ProcessPoolExecutor(18) as t:
        for path in block_paths.values():
            inventor = os.path.basename(path)
            blocks_inventor = blocks[inventor]
            t.submit(save_blocks_files, path, blocks_inventor, blocks_lst)
    print(f'ProcessPoolExecutor_all costs {time.time() - start_process}s')

    # process pool_rarename
    start_rarename_process = time.time()
    with ProcessPoolExecutor(18) as t:
        for path in block_rarename_paths.values():
            inventor = os.path.basename(path)
            blocks_inventor = blocks_rarename[inventor]
            t.submit(save_blocks_files, path, blocks_inventor, blocks_lst)
    print(f'ProcessPoolExecutor_rarename costs {time.time() - start_rarename_process}s')

    # process pool_sample
    start_sample_process = time.time()
    with ProcessPoolExecutor(18) as t:
        for path in block_sample_paths.values():
            inventor = os.path.basename(path)
            blocks_inventor = blocks_sample[inventor]
            t.submit(save_blocks_files, path, blocks_inventor, blocks_lst)
    print(f'ProcessPoolExecutor_sample costs {time.time() - start_sample_process}s')

