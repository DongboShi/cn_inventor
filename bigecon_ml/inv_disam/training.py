#!/usr/bin/env python
# -*- coding:utf-8 -*-
# @FileName  :10_features_training_0416.py
# @Time      :2024/4/16 20:26
# @Author    :FanZhang

import gc
import os
import time

import numpy as np
import pandas as pd
import xgboost as xgb
from imblearn.under_sampling import RandomUnderSampler
from sklearn.metrics import confusion_matrix, f1_score, roc_auc_score
from sklearn.model_selection import GroupKFold

import seaborn as sns
import matplotlib.pyplot as plt
# print all columns
pd.set_option('display.max_columns', None)

# 计算文件夹大小的函数，超过大小的文件夹将跳过
def get_folder_size(path):
    total_size = 0
    for dirpath, dirnames, filenames in os.walk(path):
        for f in filenames:
            fp = os.path.join(dirpath, f)
            # 跳过链接文件和不存在的文件s
            if not os.path.islink(fp):
                total_size += os.path.getsize(fp)
    return total_size

# 返回只包含文件而不包含其他文件夹的路径列表
def show_folders(path):
    max_size = 1024 * 1024 * 1024  # 1GB
    files_in_grandchild_folders = []
    for home, dirs, files in os.walk(path):  # os.walk已经递归遍历了所有目录
        # 过滤掉一级子目录，只保留孙文件夹
        if not dirs:  # 如果没有子目录，说明当前目录是最底层的目录
            # 检查文件夹大小
            folder_size = get_folder_size(home)
            if folder_size > max_size:
                print(f"Skipping folder {home} as its size {folder_size} exceeds 1GB")
                continue
            files_in_grandchild_folders.append(home)
    print(files_in_grandchild_folders)
    return files_in_grandchild_folders

# 读取单个文件的内容，返回特征名和对应的特征值列表
def process_file(file):
    feature_name = os.path.splitext(os.path.basename(file))[0]
    try:
        with open(file, 'r', encoding="utf-8") as f:
            feature_values = f.read().splitlines()
        return feature_name, feature_values
    except Exception as e:
        print(f"Error reading {file}: {e}")
        return feature_name, []

# 对指定文件夹下的文件进行处理，合并为一个Pandas DataFrame，然后将处理后的DataFrame添加到结果列表中。
def features_merge(inventor_folder, key_lst):
    try:
        start = time.time()
        # 根据提供的key_lst构建文件路径列表
        sorted_files = [f'{inventor_folder}/{key}.txt' for key in key_lst]

        feature_data = {}
        for file in sorted_files:
            feature_name, feature_values = process_file(file)
            feature_data[feature_name] = feature_values

        # 合并为dataframe
        df = pd.DataFrame.from_dict(feature_data)
        df['inventor'] = os.path.basename(inventor_folder)
        end = time.time()
        df = df.apply(pd.to_numeric, errors='ignore')  # 转换为数值类型
        df['diff_days'] = df['diff_days'].abs()
        print(f'merge {inventor_folder} finished. Cost {end - start}s.')
        # print(df)
        return df
    except Exception as e:
        print(f"Error in {inventor_folder}: {e}")
        return pd.DataFrame()

# 处理指定路径下的所有文件夹，每个文件夹视为一个特征集，合并所有特征集为一个大的DataFrame。
def features_df(features_all_path, key_lst):
    try:
        features_files = show_folders(features_all_path)
        results = [features_merge(features_file, key_lst) for features_file in features_files]
        combined_df = pd.concat(results, ignore_index=True)  # 合并处理结果
        combined_df = combined_df[['inventor'] + key_lst]
        return combined_df
    except Exception as e:
        print(f"Error: {e}")
        return pd.DataFrame()

# 使用XGBoost训练模型。
def train_model(X, y, params):
    dtrain = xgb.DMatrix(X, label=y)  # 将特征数据X和标签数据y转换为DMatrix格式，方便模型训练
    model = xgb.train(params, dtrain, num_boost_round=100)
    # 传入参数 params 设置模型参数，dtrain 表示训练数据，num_boost_round=100 表示训练迭代次数为 100 轮。
    return model

# 使用模型进行预测，并计算F1分数和AUC分数。
def predict_and_evaluate(model, X, y_true):
    dtest = xgb.DMatrix(X)  # 将特征数据 X 转换为 XGBoost 库中的 DMatrix 格式
    y_pred = model.predict(dtest)  # 使用训练好的模型对特征数据进行预测
    y_pred_binary = np.where(y_pred > 0.5, 1, 0)
    # 将概率预测值转换为二分类预测值，大于0.5的置为1，小于等于0.5的置为0。
    f1_weighted = f1_score(y_true, y_pred_binary, average='weighted')  # 计算加权F1分数
    auc = roc_auc_score(y_true, y_pred)  # 计算ROC曲线下面积AUC

    cm = confusion_matrix(y_true, y_pred_binary)
    # 绘制混淆矩阵图
    plt.figure(figsize=(8, 6))
    sns.heatmap(cm, annot=True, cmap='Blues', fmt='g',
                xticklabels=['Predicted Negative', 'Predicted Positive'],
                yticklabels=['True Negative', 'True Positive'])
    plt.xlabel('Predicted label')
    plt.ylabel('True label')
    plt.title('Confusion Matrix')
    plt.savefig(f'model_temp/confusion_matrix_{f1_weighted}_{auc}.png')
    # plt.show()
    return f1_weighted, auc, y_pred

# 计算并保存Splitting Error和Lumping Error
def calculate_errors(y_true, y_pred):
    # 计算总数
    total_positive = np.sum(y_true == 1)
    total_negative = np.sum(y_true == 0)
    # 避免除以零
    if total_positive == 0:
        splitting_error_ratio = 0
    else:
        splitting_error_ratio = np.sum((y_true == 1) & (y_pred == 0)) / total_positive
    if total_negative == 0:
        lumping_error_ratio = 0
    else:
        lumping_error_ratio = np.sum((y_true == 0) & (y_pred == 1)) / total_negative
    return splitting_error_ratio, lumping_error_ratio

# 科学家训练集
def xgb_train_sci(train_index, test_index, X, y):
    X_train, X_test = X.iloc[train_index], X.iloc[test_index]
    y_train, y_test = y.iloc[train_index], y.iloc[test_index]
    model = train_model(X_train, y_train, params)
    # 使用提取的训练集数据进行模型训练，得到训练好的模型。
    f1_weighted, auc, y_pred = predict_and_evaluate(model, X_test, y_test)
    # 使用训练好的模型对测试集数据进行预测和评估，得到加权F1分数和AUC值。
    score = (f1_weighted, auc)
    # 计算错误
    splitting_error_ratio, lumping_error_ratio = calculate_errors(y_test, y_pred > 0.5)
    errors = pd.DataFrame({'splitting_error': [splitting_error_ratio], 'lumping_error': [lumping_error_ratio]})
    errors.to_csv(f'model_temp/errors_sci_{score}.csv', index=False)
    # joblib.dump(model, f'model_temp/model_sci_{score}.pkl')  # 保存模型
    model.save_model(f'model_temp/model_sci_{score}.model')
    print(score)
    # 新增 获取并导出特征重要性
    feature_importance = model.get_score(importance_type='gain')  # 获取特征重要性
    importance_df = pd.DataFrame(list(feature_importance.items()),
                                 columns=['Feature', 'Importance']).sort_values(by='Importance', ascending=False)
    importance_df.to_csv(f'model_temp/feature_importance_sci_{score}.csv', index=False)
    # 将训练好的模型保存到文件中，文件名包含了评估分数
    with open(f'model_temp/model_sci_score.txt', mode='a', encoding='utf-8') as f:
        f.write(f'{f1_weighted, auc}\n')
    # 清空内存，除了变量 score
    del X_train, X_test, y_train, y_test, model
    gc.collect()
    return score

# 混合训练集
# 在函数体内对rarename进行欠采样处理
def xgb_train_mix(train_index, test_index, X, y):
    X_train, X_test = X.iloc[train_index], X.iloc[test_index]
    y_train, y_test = y.iloc[train_index], y.iloc[test_index]

    # 实例化 RandomUnderSampler
    rus = RandomUnderSampler(sampling_strategy=0.7, random_state=42)
    # 对稀有名训练集进行欠采样
    X_rare_resampled, y_rare_resampled = rus.fit_resample(df_rarename[features], df_rarename['label'])
    # 将稀有名训练集添加到训练数据中
    X_train_resampled = pd.concat([X_train, X_rare_resampled], ignore_index=True)
    y_train_resampled = pd.concat([y_train, y_rare_resampled], ignore_index=True)

    model = train_model(X_train_resampled, y_train_resampled, params)
    f1_weighted, auc, y_pred = predict_and_evaluate(model, X_test, y_test)
    score = (f1_weighted, auc)
    # 计算错误
    splitting_error_ratio, lumping_error_ratio = calculate_errors(y_test, y_pred > 0.5)
    errors = pd.DataFrame({'splitting_error': [splitting_error_ratio], 'lumping_error': [lumping_error_ratio]})
    errors.to_csv(f'model_temp/errors_mix_{score}.csv', index=False)
    # joblib.dump(model, f'model_temp/model_mix_{score}.pkl')
    model.save_model(f'model_temp/model_mix_{score}.model')
    print(score)
    # 新增 获取并导出特征重要性
    feature_importance = model.get_score(importance_type='gain')  # 获取特征重要性
    importance_df = pd.DataFrame(list(feature_importance.items()),
                                 columns=['Feature', 'Importance']).sort_values(by='Importance', ascending=False)
    importance_df.to_csv(f'model_temp/feature_importance_mix_{score}.csv', index=False)
    # 将训练好的模型保存到文件中，文件名包含了评估分数
    with open(f'model_temp/model_mix_score.txt', mode='a', encoding='utf-8') as f:
        f.write(f'{f1_weighted, auc}\n')
    # 清空内存，除了变量 score
    del X_train, X_test, y_train, y_test, model
    gc.collect()
    return score

# 稀有名训练集，仅用作训练集
# 在函数体内加入欠采样处理
def xgb_train_rare(train_index, test_index, X, y):
    X_test = X.iloc[test_index]
    X_train = df_rarename[features]
    y_test = y.iloc[test_index]
    y_train = df_rarename['label']

    # 实例化 RandomUnderSampler
    rus = RandomUnderSampler(sampling_strategy=0.7, random_state=42)
    # 输出并保存欠采样前的样本个数
    majority_samples_before_rare = sum(y_train == 0)
    minority_samples_before_rare = sum(y_train == 1)
    print(f"Number of majority samples before undersampling: {majority_samples_before_rare}")
    print(f"Number of minority samples before undersampling: {minority_samples_before_rare}")
    with open(f'model_temp/num_sampling.txt', mode='a', encoding='utf-8') as f:
        f.write(f'Number of rarename majority samples before undersampling: {majority_samples_before_rare}\n')
        f.write(f'Number of rarename minority samples before undersampling: {minority_samples_before_rare}\n')
    # 对训练数据进行欠采样
    X_train_resampled, y_train_resampled = rus.fit_resample(X_train, y_train)
    # 输出并保存欠采样后的样本个数
    majority_samples_after_rare = sum(y_train_resampled == 0)
    minority_samples_after_rare = sum(y_train_resampled == 1)
    print(f"Number of majority samples after undersampling: {majority_samples_after_rare}")
    print(f"Number of minority samples after undersampling: {minority_samples_after_rare}")
    with open(f'model_temp/num_sampling.txt', mode='a', encoding='utf-8') as f:
        f.write(f'Number of rarename majority samples after undersampling: {majority_samples_after_rare}\n')
        f.write(f'Number of rarename minority samples after undersampling: {minority_samples_after_rare}\n')

    model = train_model(X_train_resampled, y_train_resampled, params)
    f1_weighted, auc, y_pred = predict_and_evaluate(model, X_test, y_test)
    score = (f1_weighted, auc)
    # 计算错误
    splitting_error_ratio, lumping_error_ratio = calculate_errors(y_test, y_pred > 0.5)
    errors = pd.DataFrame({'splitting_error': [splitting_error_ratio], 'lumping_error': [lumping_error_ratio]})
    errors.to_csv(f'model_temp/errors_rare_{score}.csv', index=False)
    # joblib.dump(model, f'model_temp/model_rare_{score}.pkl')
    model.save_model(f'model_temp/model_rare_{score}.model')
    print(score)
    # 新增 获取并导出特征重要性
    feature_importance = model.get_score(importance_type='gain')  # 获取特征重要性
    importance_df = pd.DataFrame(list(feature_importance.items()),
                                 columns=['Feature', 'Importance']).sort_values(by='Importance', ascending=False)
    importance_df.to_csv(f'model_temp/feature_importance_rare_{score}.csv', index=False)
    # 将训练好的模型保存到文件中，文件名包含了评估分数
    with open(f'model_temp/model_rare_score.txt', mode='a', encoding='utf-8') as f:
        f.write(f'{f1_weighted, auc}\n')
    # 清空内存，除了变量 score
    del X_train, X_test, y_train, y_test, model
    gc.collect()
    return score

key_lst = ['patents_cp', 'app_i', 'app_s', 'inventor_i', 'ipc_c', 'ipc_g', 'title',
           'keyword1', 'keyword2', 'address_s', 'geo', 'citing_rp', 'citing_rp_i', 'diff_days', 'label']

if __name__ == '__main__':
    df_rarename = features_df('rarename_temp/0', key_lst)
    print('input features of rarename finished.')
    # 读取阴性样本
    df_sci_neg = pd.read_csv('clean_data/features_scientists_neg_0409_no_duplicates.csv')
    df_sci_neg['label'] = 0  # 将阴性样本的label设为0
    # 读取阳性样本
    df_sci_pos = pd.read_csv('clean_data/features_scientists_pos_new_0409_no_duplicates.csv')
    data = pd.concat([df_sci_neg, df_sci_pos], ignore_index=True)
    del df_sci_neg
    del df_sci_pos
    gc.collect()
    data['diff_days'] = data['diff_days'].abs()  # diff_days取绝对值
    data = data.sample(frac=1, random_state=42).reset_index(drop=True)
    grouped = data.groupby('inventor').ngroup()  # 对inventor进行分组，并为每个组分配一个唯一的整数标识符
    features = ['app_i', 'app_s', 'inventor_i', 'ipc_c', 'ipc_g', 'title',
                'keyword1', 'keyword2', 'address_s', 'geo', 'citing_rp', 'citing_rp_i', 'diff_days']
    X = data[features]
    y = data['label']
    del data
    gc.collect()

    # 实例化 RandomUnderSampler
    rus = RandomUnderSampler(sampling_strategy=0.7, random_state=42)
    # rus = RandomUnderSampler(random_state=42)
    # 输出并保存欠采样前的样本个数
    majority_samples_before_sci = sum(y == 0)
    minority_samples_before_sci = sum(y == 1)
    print(f"Number of majority samples before undersampling: {majority_samples_before_sci}")
    print(f"Number of minority samples before undersampling: {minority_samples_before_sci}")
    with open(f'model_temp/num_sampling.txt', mode='a', encoding='utf-8') as f:
        f.write(f'Number of scientist majority samples before undersampling: {majority_samples_before_sci}\n')
        f.write(f'Number of scientist minority samples before undersampling: {minority_samples_before_sci}\n')
    # 对训练数据进行欠采样
    X_resampled, y_resampled = rus.fit_resample(X, y)
    # 输出并保存欠采样后的样本个数
    majority_samples_after_sci = sum(y_resampled == 0)
    minority_samples_after_sci = sum(y_resampled == 1)
    print(f"Number of majority samples after undersampling: {majority_samples_after_sci}")
    print(f"Number of minority samples after undersampling: {minority_samples_after_sci}")
    with open(f'model_temp/num_sampling.txt', mode='a', encoding='utf-8') as f:
        f.write(f'Number of scientist majority samples after undersampling: {majority_samples_after_sci}\n')
        f.write(f'Number of scientist minority samples after undersampling: {minority_samples_after_sci}\n')

    # 创建新的分组信息
    grouped_resampled = pd.Series(grouped, index=X.index)  # 将grouped转换为Series，以便于后续的索引操作
    grouped_resampled = grouped_resampled.loc[X_resampled.index]  # 使用X_resampled的索引来索引grouped_resampled

    start_training_time = time.time()
    gkf = GroupKFold(n_splits=5)  # 使用 GroupKFold 进行五重交叉验证
    # 初始化 XGBoost 模型的参数 params
    params = {'max_depth': 3, 'eta': 0.3, 'objective': 'binary:logistic', 'eval_metric': 'auc'}
    scores = []

    # # 欠采样前的数据
    # for train_index, test_index in gkf.split(X, y, groups=grouped):
    #     score = xgb_train_sci(train_index, test_index, X, y)
    #     scores.append(score)
    #     gc.collect()
    # 欠采样后的数据
    for train_index, test_index in gkf.split(X_resampled, y_resampled, groups=grouped_resampled):
        score = xgb_train_sci(train_index, test_index, X_resampled, y_resampled)
        scores.append(score)
        gc.collect()
    for train_index, test_index in gkf.split(X_resampled, y_resampled, groups=grouped_resampled):
        score = xgb_train_rare(train_index, test_index, X_resampled, y_resampled)
        scores.append(score)
        gc.collect()
    for train_index, test_index in gkf.split(X_resampled, y_resampled, groups=grouped_resampled):
        score = xgb_train_mix(train_index, test_index, X_resampled, y_resampled)
        scores.append(score)
        gc.collect()

    print(f'Total training time costs {time.time() - start_training_time}s')
    print("Training finished!!!")

