#!/usr/bin/env python
# -*- coding:utf-8 -*-
# @FileName  :ml_gbdt_class.py
# @Time      :2024/4/29 18:53
# @Author    :FanZhang

import time
import numpy as np
import matplotlib.pyplot as plt
from sklearn.datasets import load_iris
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.decomposition import PCA
from sklearn.model_selection import train_test_split
from sklearn.metrics import f1_score
# 加载数据集
iris = load_iris()
X = iris.data
y = iris.target
# 为了更好的可视化，我们使用PCA降维到2维
pca = PCA(n_components=2)
X_reduced = pca.fit_transform(X)

# 划分训练集和测试集
X_train, X_test, y_train, y_test = train_test_split(X_reduced, y, test_size=0.2, random_state=42)
# 创建GBDT模型
gbdt = GradientBoostingClassifier(n_estimators=100, learning_rate=1.0, max_depth=1, random_state=0)
# 记录开始时间
start_time = time.time()
# 训练模型
gbdt.fit(X_train, y_train)
# 计算并报告训练时间
train_time = time.time() - start_time
print(f'Training time: {train_time:.2f}s')
# 可视化决策边界
def plot_decision_boundary(clf, X, y, title):
    x_min, x_max = X[:, 0].min() - 1, X[:, 0].max() + 1
    y_min, y_max = X[:, 1].min() - 1, X[:, 1].max() + 1
    xx, yy = np.meshgrid(np.arange(x_min, x_max, 0.1), np.arange(y_min, y_max, 0.1))
    Z = clf.predict(np.c_[xx.ravel(), yy.ravel()]).reshape(xx.shape)
    plt.figure(figsize=(8, 6)); plt.contourf(xx, yy, Z, alpha=0.8)
    plt.scatter(X[:, 0], X[:, 1], c=y, s=20, edgecolor='k')
    plt.title(title); plt.xlabel('PCA Feature 1'); plt.ylabel('PCA Feature 2')
    plt.savefig('gbdt_class.png', dpi=300)
    plt.show()
plot_decision_boundary(gbdt, X_reduced, y, 'Decision Boundary of GBDT on Iris dataset')
print(f'F1 Score: {f1_score(y_test, gbdt.predict(X_test), average="weighted"):.2f}')
