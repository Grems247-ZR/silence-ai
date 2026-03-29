"""
集成学习策略 - 组合多个模型投票
"""

import numpy as np
import pandas as pd
import sys
from pathlib import Path

# 添加父目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))
from base import BaseStrategy


class EnsembleStrategy(BaseStrategy):
    """集成策略 - 投票机制"""
    
    def __init__(self, name="Ensemble"):
        super().__init__(name)
        self.strategies = {}
        self.vote_threshold = 0.6
        
        # 延迟导入，避免循环依赖
        try:
            from .lstm_strategy import LSTMStrategy
            from .random_forest_strategy import RandomForestStrategy
            self.strategies['lstm'] = LSTMStrategy(lookback=30)
            self.strategies['rf'] = RandomForestStrategy(n_estimators=50)
        except Exception as e:
            print(f"加载机器学习策略失败: {e}")
    
    def generate_signal(self, data):
        """通过投票决定信号"""
        if not self.strategies:
            return self.hold()
        
        votes = {'BUY': 0, 'SELL': 0, 'HOLD': 0}
        
        for name, strategy in self.strategies.items():
            try:
                signal = strategy.generate_signal(data)
                votes[signal['action']] += 1
            except Exception as e:
                print(f"{name} 策略失败: {e}")
        
        # 投票决策
        total_votes = sum(votes.values())
        if total_votes == 0:
            return self.hold()
        
        buy_ratio = votes['BUY'] / total_votes
        sell_ratio = votes['SELL'] / total_votes
        
        # 获取价格
        if isinstance(data, pd.DataFrame):
            if 'close' in data.columns:
                price = data['close'].iloc[-1]
            else:
                price = data.iloc[-1, 0]
        elif isinstance(data, (list, np.ndarray)):
            price = data[-1]
        else:
            price = float(data)
        
        symbol = data.get('symbol', 'UNKNOWN') if hasattr(data, 'get') else 'UNKNOWN'
        
        if buy_ratio >= self.vote_threshold:
            return self.buy(symbol, price, 100)
        elif sell_ratio >= self.vote_threshold:
            return self.sell(symbol, price, 100)
        else:
            return self.hold()
