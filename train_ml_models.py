"""
机器学习模型训练脚本
"""

import sys
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

from strategies.ml_strategies.lstm_strategy import LSTMStrategy
from strategies.ml_strategies.random_forest_strategy import RandomForestStrategy

print("=" * 60)
print("训练机器学习模型")
print("=" * 60)

# 模拟历史数据
print("生成训练数据...")
dates = pd.date_range(start='2023-01-01', end='2024-12-31', freq='D')
prices = []
base_price = 100

for i in range(len(dates)):
    # 模拟价格走势
    change = np.random.randn() * 0.02
    if i == 0:
        price = base_price
    else:
        price = prices[-1] * (1 + change)
    prices.append(price)

price_series = np.array(prices)

# 训练 LSTM
print("\n训练 LSTM 模型...")
lstm = LSTMStrategy(lookback=30, epochs=5)
lstm.train(price_series[:800])
print("✓ LSTM 模型训练完成")

# 训练随机森林
print("\n训练随机森林模型...")
rf = RandomForestStrategy(n_estimators=50)
rf.train(price_series[:800])
print("✓ 随机森林模型训练完成")

print("\n" + "=" * 60)
print("模型训练完成！")
print("=" * 60)
