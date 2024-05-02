#!/usr/bin/env python
# -*- coding:utf-8 -*-
# @FileName  :ml_nb.py
# @Time      :2024/4/29 11:39
# @Author    :FanZhang

import time
import numpy as np
import matplotlib.pyplot as plt
from sklearn import datasets
from sklearn.naive_bayes import GaussianNB
from sklearn.model_selection import train_test_split
from sklearn.metrics import f1_score
from sklearn.decomposition import PCA
# 加载数据集
iris = datasets.load_iris()
X = iris.data
y = iris.target
# 为了更好的可视化，我们使用PCA降维到2维
pca = PCA(n_components=2)
X_reduced = pca.fit_transform(X)

# 分割数据集为训练集和测试集
X_train, X_test, y_train, y_test = train_test_split(X_reduced, y, test_size=0.2, random_state=0)
# 记录开始时间
start_time = time.time()
# 创建朴素贝叶斯分类器并训练模型
model = GaussianNB().fit(X_train, y_train)
# 计算并报告训练时间
train_time = time.time() - start_time
print(f'Training time: {train_time:.2f}s')
# 可视化结果
def plot_decision_boundaries(X, y, model):
    x_min, x_max = X[:, 0].min() - 1, X[:, 0].max() + 1
    y_min, y_max = X[:, 1].min() - 1, X[:, 1].max() + 1
    xx, yy = np.meshgrid(np.arange(x_min, x_max, 0.1), np.arange(y_min, y_max, 0.1))
    Z = model.predict(np.c_[xx.ravel(), yy.ravel()]).reshape(xx.shape)
    plt.contourf(xx, yy, Z, alpha=0.4)
    plt.scatter(X[:, 0], X[:, 1], c=y, s=20, edgecolor='k')
    plt.title('Naive Bayes Decision Boundaries')
    plt.xlabel('PCA Feature 1'); plt.ylabel('PCA Feature 2')
    plt.savefig('nb_decision_boundaries.png', dpi=300); plt.show()
plot_decision_boundaries(X_reduced, y, model)
print(f'F1 Score: {f1_score(y_test, model.predict(X_test), average="weighted"):.2f}')

