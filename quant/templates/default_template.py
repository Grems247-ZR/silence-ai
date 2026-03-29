"""
自定义量化策略
请实现 on_data 方法，返回交易信号列表
"""

import pandas as pd
import numpy as np


class CustomStrategy:
    """自定义策略类"""
    
    def __init__(self, name="自定义策略", params=None):
        self.name = name
        self.params = params or {}
        self.signals = []
    
    def on_data(self, data):
        """
        策略核心逻辑
        
        参数:
            data: DataFrame，包含 'close', 'open', 'high', 'low', 'volume' 等列
        
        返回:
            List[Dict]: 信号列表，每个信号格式:
                {
                    'date': index,  # 日期索引
                    'action': 'BUY' or 'SELL',  # 买卖方向
                    'price': price,  # 触发价格
                    'strategy': self.name,
                    'reason': '信号原因'  # 可选
                }
        """
        signals = []
        
        # 确保有足够数据
        if len(data) < 20:
            return signals
        
        # 获取收盘价
        close = data['close'] if 'close' in data.columns else data.iloc[:, 0]
        
        # ========== 在这里编写你的策略逻辑 ==========
        # 示例：简单的均线策略
        ma5 = close.rolling(5).mean()
        ma20 = close.rolling(20).mean()
        
        for i in range(1, len(data)):
            # 金叉买入
            if ma5.iloc[i] > ma20.iloc[i] and ma5.iloc[i-1] <= ma20.iloc[i-1]:
                signals.append({
                    'date': data.index[i] if hasattr(data, 'index') else i,
                    'action': 'BUY',
                    'price': close.iloc[i],
                    'strategy': self.name,
                    'reason': f'金叉: MA5({ma5.iloc[i]:.2f}) > MA20({ma20.iloc[i]:.2f})'
                })
            # 死叉卖出
            elif ma5.iloc[i] < ma20.iloc[i] and ma5.iloc[i-1] >= ma20.iloc[i-1]:
                signals.append({
                    'date': data.index[i] if hasattr(data, 'index') else i,
                    'action': 'SELL',
                    'price': close.iloc[i],
                    'strategy': self.name,
                    'reason': f'死叉: MA5({ma5.iloc[i]:.2f}) < MA20({ma20.iloc[i]:.2f})'
                })
        # ========================================
        
        return signals
    
    def set_params(self, **kwargs):
        """设置参数"""
        self.params.update(kwargs)
    
    def get_params(self):
        """获取参数"""
        return self.params
