"""
自定义量化策略
"""

import pandas as pd
import numpy as np

class CustomStrategy:
    def __init__(self, name="我的策略"):
        self.name = name
    
    def on_data(self, data):
        signals = []
        if len(data) < 20:
            return signals
        
        close = data['close'] if 'close' in data.columns else data.iloc[:, 0]
        ma5 = close.rolling(5).mean()
        ma20 = close.rolling(20).mean()
        
        for i in range(1, len(data)):
            if ma5.iloc[i] > ma20.iloc[i] and ma5.iloc[i-1] <= ma20.iloc[i-1]:
                signals.append({'date': i, 'action': 'BUY', 'price': close.iloc[i], 'reason': '金叉'})
            elif ma5.iloc[i] < ma20.iloc[i] and ma5.iloc[i-1] >= ma20.iloc[i-1]:
                signals.append({'date': i, 'action': 'SELL', 'price': close.iloc[i], 'reason': '死叉'})
        return signals