#!/usr/bin/env python
# -*- coding:utf-8 -*-
# @FileName  :ml_hac.py
# @Time      :2024/4/28 23:40
# @Author    :FanZhang

import matplotlib.pyplot as plt
from sklearn import datasets
from sklearn.cluster import AgglomerativeClustering
from sklearn.decomposition import PCA
from scipy.cluster.hierarchy import dendrogram, linkage  # 导入绘制树状图的方法
# 加载数据集
iris = datasets.load_iris()
X = iris.data
y = iris.target
# 为了更好的可视化，我们使用PCA降维到2维
pca = PCA(n_components=2)
X_reduced = pca.fit_transform(X)

# 使用层次聚类算法
model = AgglomerativeClustering(n_clusters=3)
# 训练模型
model.fit(X_reduced)
# 通过scipy的linkage方法构建链接矩阵，用于绘制树状图
Z = linkage(X_reduced, 'ward')

# 创建一个新的图形，包含两个子图
fig, axs = plt.subplots(1, 2, figsize=(16, 6))

# 在第一个子图中显示树状图
dendrogram(Z, labels=model.labels_, ax=axs[0])
axs[0].set_title('Hierarchical Clustering Dendrogram')
axs[0].set_xlabel('Sample index')
axs[0].set_ylabel('Distance')

# 在第二个子图中显示聚类结果
scatter = axs[1].scatter(X_reduced[:, 0], X_reduced[:, 1], c=model.labels_, cmap='viridis')
axs[1].set_title('Agglomerative Clustering on Iris Dataset (PCA-reduced data)')
axs[1].set_xlabel('PCA Feature 1')
axs[1].set_ylabel('PCA Feature 2')
axs[1].legend(*scatter.legend_elements(), title="Clusters")

plt.savefig('hac.png', dpi=300)
plt.show()
