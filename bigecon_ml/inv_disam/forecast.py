#!/usr/bin/env python
# -*- coding:utf-8 -*-
# @FileName  :12_gen_distance_matrix_0430.py
# @Author    :FanZhang


import os
import time
import numpy as np
import pandas as pd
import xgboost as xgb

# 设置Pandas显示所有列
pd.set_option('display.max_columns', None)

def load_model():
    model = xgb.Booster()
    model.load_model(model_path)
    return model

def load_patent_pairs(file_path):
    # 从文件中加载专利号对
    with open(file_path, 'r') as file:
        pairs = file.readlines()
    # 分割每行的专利号对
    return [pair.strip().split('_') for pair in pairs]

def load_and_prepare_features(file_path):
    start_time = time.time()
    data_features = default_features.copy()
    for name in os.listdir(file_path):
        feature_name = name.replace(".txt", "")
        if feature_name in data_features:
            feature_values = []
            with open(os.path.join(file_path, name), 'r') as file:
                feature_values = [float(word) for word in file.read().split()]
            data_features[feature_name] = feature_values
    # print(data_features)
    print(f"Loading and preparing features for {file_path} took {time.time() - start_time} seconds.")
    return data_features

def predict(model, data_features):
    start_time = time.time()
    values = [list(value) for value in zip(*data_features.values())]
    if len(np.array(values).shape) < 2:  # 如果values是一维的
        values = np.expand_dims(values, axis=0)  # 增加一个维度
    dtest = xgb.DMatrix(values, feature_names=list(data_features.keys()))
    print(f"Predicting took {time.time() - start_time} seconds.")
    return model.predict(dtest)

def create_upper_triangular_matrix(predicted_values, patent_pairs):
    start_time = time.time()
    # 从patent_pairs生成一个有序列表，保持原始的输入顺序
    patent_list = []
    seen = set()
    for pair in patent_pairs:
        for patent in pair:
            if patent not in seen:
                seen.add(patent)
                patent_list.append(patent)
    n = len(patent_list)
    patent_index = {patent: i for i, patent in enumerate(patent_list)}
    matrix = np.zeros((n, n))
    for idx, value in enumerate(predicted_values):
        i = patent_index[patent_pairs[idx][0]]
        j = patent_index[patent_pairs[idx][1]]
        matrix[i][j] = np.round(1 - value, 6)  # 用不相似的概率来表示距离，并保留到小数点后六位
        matrix[j][i] = matrix[i][j]  # 生成对称阵
    print(f"Creating upper triangular matrix took {time.time() - start_time} seconds.")
    return pd.DataFrame(matrix, index=patent_list, columns=patent_list)

def save_results(output_dir, filename, dataframe):
    start_time = time.time()
    os.makedirs(output_dir, exist_ok=True)  # 确保目录存在
    csv_filename = os.path.join(output_dir, f"{filename}_matrix.csv")
    # 保存为CSV文件
    dataframe.to_csv(csv_filename, header=True, index=True, encoding='utf-8')
    print(f"Saving results to {output_dir} took {time.time() - start_time} seconds.")

def process_directory(base_path, output_dir):
    for root, dirs, files in os.walk(base_path, topdown=False):
        if not dirs:  # 如果当前目录不包含子目录
            start_time = time.time()
            data_features = load_and_prepare_features(root)
            predicted_values = predict(model, data_features)
            patent_pairs = load_patent_pairs(os.path.join(root, "patents_cp.txt"))
            matrix_df = create_upper_triangular_matrix(predicted_values, patent_pairs)
            output_path = os.path.join(output_dir, os.path.relpath(root, base_path))
            save_results(output_path, os.path.basename(root), matrix_df)
            print(f"Processing directory {root} took {time.time() - start_time} seconds.")

if __name__ == "__main__":
    default_features = {
        'app_i': [], 'app_s': [], 'inventor_i': [],
        'ipc_c': [], 'ipc_g': [],
        'title': [], 'keyword1': [], 'keyword2': [],
        'address_s': [], 'geo': [],
        'citing_rp': [], 'citing_rp_i': [], 'diff_days': []
    }
    # 数据和模型的存储路径
    # folder_path = r'features_ml'
    folder_path = r'features_scientists_total'
    model_path = r"model_sci_0423.model"
    output_dir = r'distance_matrix_scientist'

    # 加载模型
    model = load_model()

    # 开始预测和处理
    forecast_start = time.time()
    process_directory(folder_path, output_dir)
    forecast_end = time.time()

    print(f"Forecast completed in {forecast_end - forecast_start}s.")
    print("Forecast finished!!!")