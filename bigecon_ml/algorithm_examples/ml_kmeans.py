#!/usr/bin/env python
# -*- coding:utf-8 -*-
# @FileName  :ml_kmeans.py
# @Time      :2024/4/28 23:32
# @Author    :FanZhang

import matplotlib.pyplot as plt
from sklearn import datasets
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
# 加载数据集
iris = datasets.load_iris()
X = iris.data
y = iris.target
# 为了更好的可视化，我们使用PCA降维到2维
pca = PCA(n_components=2)
X_reduced = pca.fit_transform(X)

# 创建KMeans实例，设置聚类数为3
kmeans = KMeans(n_clusters=3, n_init=10, random_state=0)
# 训练模型
kmeans.fit(X_reduced)
# 预测数据点的簇标签
y_kmeans = kmeans.predict(X_reduced)
# 创建一个新的图形，包含两个子图
fig, ax = plt.subplots(1, 2, figsize=(16, 6))
# 在第一个子图中显示 KMeans 的聚类结果
ax[0].scatter(X_reduced[:, 0], X_reduced[:, 1], c=y_kmeans, s=50, cmap='viridis')
centers = kmeans.cluster_centers_
ax[0].scatter(centers[:, 0], centers[:, 1], c='red', s=200, alpha=0.75, marker='o')
ax[0].set_title('K-means Clustering'); ax[0].set_xlabel('PCA Feature 1'); ax[0].set_ylabel('PCA Feature 2')
# 在第二个子图中显示真实的标签
ax[1].scatter(X_reduced[:, 0], X_reduced[:, 1], c=y, s=50, cmap='viridis')
ax[1].set_title('True Labels'); ax[1].set_xlabel('PCA Feature 1'); ax[1].set_ylabel('PCA Feature 2')
# 显示图形
plt.savefig('kmeans.png', dpi=300)
plt.show()


