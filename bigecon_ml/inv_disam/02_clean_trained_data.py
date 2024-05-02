import pandas as pd
import os
import gc


# 清洗专利申请号
def applicant_num_clean(s):
    if 'PCT/' in s:
        applicant_num = s.replace('PCT/', '')
    elif (s.startswith('ZL')) and ('.' in s):
        applicant_num = ''.join(s.replace('ZL', 'CN').split('.')[0:-1])
    elif (s.startswith(':')) and (s.replace(':', '')[0].isdigit()):
        applicant_num = f'CN{"".join(s.replace(":", "").split(".")[0:-1])}'
    elif (s.startswith(':') == False) and (':' in s):
        applicant_num = ''.join(s.replace(':', '.').replace(' ', '').split('.')[0:-1])
    elif '-' in s:
        applicant_num = s.replace('-', '')
    elif (s[0].isdigit()) and ('.' in s):
        applicant_num = f'CN{"".join(s.split(".")[0:-1])}'
    elif (s.startswith('ZL')) and ('.' not in s):
        applicant_num = s.replace('ZL', 'CN')[0:-1]
    elif (s.startswith('CN')) and ('.' in s):
        applicant_num = ''.join(s.split('.')[0:-1])
    else:
        applicant_num = s
    return applicant_num


if __name__ == '__main__':

    # clean hand‑labeled data
    scientist0 = pd.read_csv('../scientist.csv')
    scientist1 = pd.read_csv('raw_data/scientists2.csv', encoding='utf-8')
    app_pub_number = pd.read_csv('raw_data/app_pub_number_new.csv', sep=',', encoding='utf-8')
    # 清洗app_pub_number中的专利公开号
    app_pub_number['专利公开号'] = app_pub_number['pnr'].apply(lambda x: x.replace('-', '') if '-' in x else x)
    # scientist0专利申请号申请
    scientist0['ida'] = scientist0['patent'].apply(lambda x: applicant_num_clean(x))
    scientist0 = scientist0[['ida', 'ID', 'Name']]
    # 提取处理后的申请号能够和app_pub_number中的专利申请号匹配的部分
    scientist0_match = scientist0[scientist0['ida'].isin(app_pub_number['ida'])]
    # 提取无法和app_pub_number中的专利申请号匹配的部分
    scientist0_notmatch = scientist0[~scientist0['ida'].isin(app_pub_number['ida'])]
    # 发现部分申请号实际上是公开号，和app_pub_number中的专利公开号匹配获取申请号
    scientist0_notmatch = pd.merge(scientist0_notmatch,app_pub_number[['ida','专利公开号']],
                                   left_on='ida', right_on='专利公开号', how = 'left', suffixes=('','_0'))
    # 可能有部分公开号未被处理，与app_pub_number中的未处理过的公开号匹配获取申请号
    scientist0_notmatch = pd.merge(scientist0_notmatch, app_pub_number[['ida', 'pnr']],
                                   left_on='ida', right_on='pnr', how='left', suffixes=('', '_1'))
    scientist0_notmatch['ida_0'].fillna(scientist0_notmatch['ida_1'], inplace=True)
    # 提取成功用公开号匹配到申请号的部分
    scientist0_notmatch_pnr = scientist0_notmatch[scientist0_notmatch['ida_0'].notnull()].copy()
    # 提取仍然无法匹配到申请号的部分
    scientist0_notmatch_pnr_n = scientist0_notmatch[scientist0_notmatch['ida_0'].isnull()].copy()
    # 清洗因merge产生的重复值
    scientist0_notmatch_pnr.drop_duplicates(subset=['ida_0', 'ID', 'Name'],keep='first',inplace=True, ignore_index=True)
    scientist0_notmatch_pnr_n.drop_duplicates(subset=['ida', 'ID', 'Name'], keep='first', inplace=True, ignore_index=True)
    scientist0_notmatch_pnr = scientist0_notmatch_pnr[['ida_0', 'ID', 'Name']].copy()
    # 更改已有申请号的部分的列名，用于和第一次直接用申请号匹配到的部分合并
    scientist0_notmatch_pnr.columns = ['ida', 'ID', 'Name']
    scientist0 = pd.concat([scientist0_match,scientist0_notmatch_pnr], ignore_index=True)
    scientist0.drop_duplicates(subset=['ida', 'ID', 'Name'], keep='first', inplace=True, ignore_index=True)
    # 导出申请号无法匹配的部分（多为国外专利或U型专利）
    scientist0_notmatch_pnr_n.to_csv('raw_data/scientist0_notmatch_pnr_n.csv',index = False, encoding = 'utf-8_sig')

    # 清洗scientist1
    scientist1.loc[scientist1['专利公开号'] == 'CN105584990', '专利公开号'] = 'CN105584990B'
    scientist1 = pd.merge(scientist1, app_pub_number[['专利公开号', 'ida', 'kind']], on = '专利公开号', how = 'left')
    # 部分专利公开号的类型和app_pub_number的专利类型不符，但实际上是共用申请号
    scientist1['专利公开号_fz'] = scientist1['专利公开号'].apply(lambda x: x.replace(' ','')[0:-1])
    app_pub_number['专利公开号_fz'] = app_pub_number['专利公开号'].apply(lambda x: x[0:-1])
    scientist1 = pd.merge(scientist1, app_pub_number[['专利公开号_fz', 'ida']], on='专利公开号_fz', how='left', suffixes=('','_0'))
    scientist1['ida'].fillna(scientist1['ida_0'], inplace=True)
    scientist1 = scientist1[scientist1['ida'].notnull()].copy()
    scientist1 = scientist1[['ida', 'uniqueID', '姓名']]
    scientist1.columns = ['ida', 'ID', 'Name']
    scientist1.drop_duplicates(keep='first', inplace=True, ignore_index=True)

    # 合并清洗后的scientist0,scientist1得到scientists
    scientists = pd.concat([scientist0,scientist1], ignore_index=True)
    scientists.drop_duplicates(keep='first', inplace=True, ignore_index=True)
    scientists.reset_index(inplace = True, drop = True)
    scientists.to_csv('raw_data/scientists_nmclean.csv', index = False,encoding = 'utf-8')
    # 删除不再需要的变量，释放内存
    del app_pub_number
    del scientist0
    del scientist0_notmatch
    del scientist0_match
    del scientist0_notmatch_pnr
    del scientist0_notmatch_pnr_n
    del scientist1
    gc.collect()

    # 提取所有block文件路径，把需要的发明家对应的文件复制到blocks_sample中
    block_files_path = show_folders('blocks_total_split')
    block_files = {os.path.splitext(os.path.basename(path))[0]: path for path in block_files_path}

    with ProcessPoolExecutor(18) as t:
        for inventor in scientists['Name'].unique():
            if replace_special_chars(inventor) in block_files:
                source_path = block_files[replace_special_chars(inventor)]
                t.submit(move_directory, source_path, source_path.replace('blocks_total', 'blocks_scientists'))
    print('blocks_scientists finished.')

    with ProcessPoolExecutor(18) as t:
        for inventor in rarename_lst0:
            if replace_special_chars(inventor) in block_files:
                source_path = block_files[replace_special_chars(inventor)]
                t.submit(move_directory, source_path, source_path.replace('blocks_total', 'blocks_rarename_name'))
    print('blocks_rarename_name finished.')

    del block_files_path
    del block_files
    gc.collect()



