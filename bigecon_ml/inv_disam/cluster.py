#!/usr/bin/env python
# -*- coding:utf-8 -*-
# @FileName  :13_clustering_rslcd.py
# @Author    :FanZhang
# 距离矩阵的值为不匹配的概率

import os
import numpy as np
import pandas as pd

# RSL聚类算法过程
class RSLCluster:
    def __init__(self, distance_matrix, min_samples, threshold):
        self.distance_matrix = distance_matrix
        self.min_samples = min_samples
        self.threshold = threshold
        self.labels = np.zeros(len(distance_matrix), dtype=int)
        self.cluster_id = 0
        self.cluster_distances = {}

    def fit_predict(self):
        for i in range(len(self.distance_matrix)):
            if self.labels[i] != 0:
                continue

            neighbors = np.where(self.distance_matrix[i] < self.threshold)[0]

            if len(neighbors) < self.min_samples:
                self.labels[i] = self.cluster_id + 1  # Assign a unique label to each sample
                self.cluster_distances[self.cluster_id + 1] = []
                self.cluster_id += 1
                continue

            self.cluster_id += 1
            cluster_distances = []
            cluster_samples = [i]
            self.expand_cluster(i, neighbors, cluster_samples, cluster_distances)
            self.cluster_distances[self.cluster_id] = cluster_distances

        clusters = []
        for cluster in range(1, self.cluster_id + 1):
            cluster_indices = np.where(self.labels == cluster)[0]
            cluster_samples = cluster_indices.tolist()
            clusters.append(cluster_samples)

        return clusters, self.cluster_distances, self.labels

    def expand_cluster(self, core_point, neighbors, cluster_samples, cluster_distances):
        self.labels[core_point] = self.cluster_id

        for neighbor in neighbors:
            if self.labels[neighbor] == -1:
                self.labels[neighbor] = self.cluster_id
                continue
            if self.labels[neighbor] != 0:
                continue

            self.labels[neighbor] = self.cluster_id
            new_neighbors = np.where(self.distance_matrix[neighbor] < self.threshold)[0]

            if len(new_neighbors) >= self.min_samples:
                neighbors = np.union1d(neighbors, new_neighbors)
                cluster_samples.append(neighbor)

                # 计算目前k近邻居点的核心距离
                cluster_distances.append(self.distance_matrix[core_point, neighbor])

def initialize_RSLcd(distance_matrix, u, r, Z,min_samples):
    # 初始化 RSLcd 的参数
    t = np.max(distance_matrix)  # 初始 mutual reachability distance 阈值
    t = 0.3
    return t, u, r, Z,min_samples

def pre_clustering_with_RSL(distance_matrix, t, Z,min_samples):
    # 使用 RSL 进行预聚类
    if len(distance_matrix) > Z:
        # 初始化 RSLCluster 对象并进行聚类
        hddbscan_rsl = RSLCluster(distance_matrix, min_samples, t)
        clusters, cluster_distances, labels = hddbscan_rsl.fit_predict()
    else:
        # 如果数据点数量小于等于 Z，不进行预聚类，直接返回每个数据点本身作为一个簇
        clusters = [[i] for i in range(len(distance_matrix))]

    return clusters

def re_clustering_with_RSL(distance_matrix, t,min_samples):
    # 初始化聚类结果
    hddbscan_rsl = RSLCluster(distance_matrix, min_samples, t)
    clusters, cluster_distances, labels = hddbscan_rsl.fit_predict()
    return clusters

# 计算一个簇内部的最大距离
def compute_max_intracluster_distance(cluster, distances):
    max_distance = 0
    for i, point1 in enumerate(cluster):
        for j, point2 in enumerate(cluster):
            if i != j:
                distance = distances[point1][point2]
                if distance > max_distance:
                    max_distance = distance
    return max_distance

# 计算所有簇内部的最大距离
def compute_max_intracluster_distances(clusters, distances):
    max_distances = []
    for cluster in clusters:
        max_distance = compute_max_intracluster_distance(cluster, distances)
        max_distances.append(max_distance)
    return max_distances

def dynamic_threshold_adjustment(distance_matrix, t, max_cluster_distance, u, r,min_samples):
    # # 当任何簇的最大距离大于等于 u 时，执行循环
    while np.any(np.array(max_cluster_distance) >= u):
        t *= r  # 动态调整阈值 t
        clusters = re_clustering_with_RSL(distance_matrix, t,min_samples)  # 使用新的 t 进行重新聚类
        max_cluster_distance = compute_max_intracluster_distances(clusters, distance_matrix)  # 重新计算最大簇内距离

        print('t:', t)
    return t

def assign_labels(clusters, row_index, scientist):
    labels = pd.DataFrame(columns=['Patent', 'Inventor', 'Cluster'])
    for i, cluster in enumerate(clusters):
        for point in cluster:
            patent = row_index[point]
            new_row = pd.DataFrame({'Patent': [patent], 'Inventor': [scientist], 'Cluster': [i]})
            labels = pd.concat([labels, new_row], ignore_index=True)
    return labels

# 读取距离矩阵
def read_distance_matrix(file_path):
    # 使用 pandas 读取 CSV 文件，并将第一列作为行索引
    distance_matrix_df = pd.read_csv(file_path, index_col=0)
    # 将 DataFrame 转换为 numpy 数组
    distance_matrix = distance_matrix_df.values
    return distance_matrix, distance_matrix_df.index, distance_matrix_df.columns


if __name__ == "__main__":
    # 距离矩阵文件夹路径
    scientist_folder = 'distance_matrix_ml'  # 测试代码时先用这个，正式代码时用下面那个
    # scientist_folder = 'distance_matrix_scientist'  # 正式代码时用这个
    scientists = os.listdir(scientist_folder)
    for scientist in scientists:
        file_path = os.path.join(scientist_folder, scientist, scientist + '_matrix.csv')
        if os.path.isfile(file_path):
            distance_matrix, row_index, col_index = read_distance_matrix(file_path)
            print(distance_matrix)
            # 初始化 RSLcd 参数
            t, u, r, Z, min_samples = initialize_RSLcd(distance_matrix, u=0.6, r=0.9, Z=3, min_samples=2)

            # 进行预聚类
            clusters = pre_clustering_with_RSL(distance_matrix, t, Z, min_samples)

            # 进行动态调整阈值
            max_cluster_distance = compute_max_intracluster_distances(clusters, distance_matrix)  # 计算最大簇内距离
            t = dynamic_threshold_adjustment(distance_matrix, t, max_cluster_distance, u, r, min_samples)

            # 重新聚类
            new_clusters = re_clustering_with_RSL(distance_matrix, t, min_samples)

            # 分配标签
            labels = assign_labels(new_clusters, row_index, scientist)
            print(labels)

            print(new_clusters)
            print(type(new_clusters))
            print(max_cluster_distance)

            # 保存聚类结果到文件夹
            save_folder = os.path.join('cluster_result', scientist)
            if not os.path.exists(save_folder):
                os.makedirs(save_folder)
            # 保存聚类结果为 CSV 文件
            labels.to_csv(os.path.join(save_folder, scientist + '_cluster.csv'), index=False)

