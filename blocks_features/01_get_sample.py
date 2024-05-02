# -*- coding: utf-8 -*-
"""
Created on Wed Nov 15 13:38:18 2023

@author: Killlua
"""

import pandas as pd
import re
import csv
import gc
from tqdm import tqdm

# read cn_ipc.txt
# define columns
column_names = ['ida', 'ipc']  # 根据实际列数更改

df = pd.read_csv('../cn_ipc.txt', sep='|', header=None, names=column_names)
df['ida'] = df['ida'].apply(lambda x: ''.join([x.split('-')[0], x.split('-')[1]]))
df['ipc_group'] = df['ipc'].apply(lambda x: re.search(r'(\w\d*)/', x).group(1) if re.search(r'(\w\d*)/', x) else None)
df['ipc_class'] = df['ipc'].apply(lambda x: re.search(r'(\w\d+)', x).group(1) if re.search(r'(\w\d+)', x) else None)

# ouput
df.to_csv('raw_data/cn_ipc_new.csv', sep=',', index = False)
print('======================cn_ipc_new.csv finished.======================')

# read cn_title.txt
with open('../cn_title.txt',mode = 'r',encoding = 'utf-8') as f:
    reader = csv.reader(f, delimiter='|')
    data = []
    for row in reader:
        if len(row) > 2:
            # Handle the problematic row
            new_row = row[0], ''.join(row[1:]).replace(',', '_')
        else:
            new_row = row[0], row[1].replace(',', '_')
        data.append(new_row)

df = pd.DataFrame(data,columns=['ida', 'patent_title'])
df['ida'] = df['ida'].apply(lambda x: ''.join([x.split('-')[0], x.split('-')[1]]))
# ouput
df.to_csv('raw_data/cn_title_new.csv', sep=',', index = False)
print('======================cn_title_new.csv finished.======================')


# read app_pub_number.txt
column_names = ['pnr','ida','country','kind','pct','fmlyid']
with open('../app_pub_number.txt',mode = 'r',encoding = 'utf-8') as f:
    reader = csv.reader(f, delimiter='|')
    data = []
    for row in reader:
        data.append(row)

df = pd.DataFrame(data,columns=column_names)
df_n = df[(df['ida'].notnull()) | (df['ida']!= '')]
print(f'app_pub_number_notnull.txt is not empty, {df_n.shape[0]} rows.')
df_n['ida'] = df_n['ida'].apply(lambda x: ''.join(x.split('-')[0:2]))
df_n = df_n[(df_n['kind'] == 'A')|(df_n['kind'] == 'B')|(df_n['kind'] == 'C')]
assert(df_n.empty == False)
print(f'app_pub_number_filter.txt is not empty, {df_n.shape[0]} rows.')
df_n.drop_duplicates(keep = 'first',inplace = True)
df_n.to_csv('raw_data/app_pub_number_new.csv', sep=',', index = False)

df_cn = df_n[df_n['ida'].str.startswith('CN')]
invent_patents = df_n['ida'].unique()
del df
del df_n
del df_cn
del column_names
gc.collect()

names = locals()
df_lst = ['inventor', 'cn_ipc', 'cn_title', 'applicant', 'formatted_address_1110', 'cnp_pnr_ida']
check_list = ['cn_ipc', 'cn_title']
for i in tqdm(df_lst, desc='data processing', total=len(df_lst)):
    if i in check_list:
        names[i] = pd.read_csv(f'raw_data/{i}_new.csv', sep=',')
    else:
        names[i] = pd.read_csv(f'../{i}.csv', sep=',')
        
    names[i] = names[i][names[i]['ida'].isin(invent_patents)].copy()
    assert(names[i].empty == False)
    print(f'{i} is not empty, {names[i].shape[0]} rows.')
    names[i].to_csv(f'raw_data/{i}_new.csv', sep=',', index = False)
    del names[i]
    gc.collect()

# citation
citing = pd.read_csv('../cn_e_cite_all.csv', sep=',', encoding='utf-8')
citing['citing_ida'] = citing['citing_ida'].apply(lambda x: re.search(r'(\w*\d+)', x).group(0) if (isinstance(x,str)) and (re.search(r'(\w*\d+)', x)) else None)
citing['cited_ida'] = citing['cited_ida'].apply(lambda x: re.search(r'(\w*\d+)', x).group(0) if (isinstance(x,str)) and (re.search(r'(\w*\d+)', x)) else None)
print(f'citing is not empty, {citing.shape[0]} rows.')
citing.to_csv(f'raw_data/cn_e_cite_all_new.csv', sep=',', index = False)

citing_inventor = pd.read_csv('../cn_i_cite_g_final.csv', sep=',', encoding='utf-8')
citing_inventor['citing_ida'] = citing_inventor['citing_ida'].apply(lambda x: re.search(r'(\w*\d+)', x).group(0) if (isinstance(x,str)) and (re.search(r'(\w*\d+)', x)) else None)
citing_inventor['cited_ida'] = citing_inventor['cited_ida'].apply(lambda x: re.search(r'(\w*\d+)', x).group(0) if (isinstance(x,str)) and (re.search(r'(\w*\d+)', x)) else None)
print(f'citing_inventor {citing_inventor.shape[0]} rows.')
citing_inventor.to_csv(f'raw_data/cn_i_cite_g_final_new.csv', sep=',', index = False)
print('======================citation.csv finished.======================')
