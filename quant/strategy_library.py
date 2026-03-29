"""
策略库 - 整合所有策略
"""

from quant.ml_strategies import (
    RandomForestStrategy, LSTMStrategy, 
    SentimentStrategy, EnsembleStrategy
)


# 传统策略
class MACrossoverStrategy:
    def __init__(self, fast=5, slow=20):
        self.name = "双均线交叉"
        self.params = {'fast': fast, 'slow': slow}
        self.fast = fast
        self.slow = slow
    
    def generate_signal(self, data):
        if len(data) < self.slow:
            return {'action': 'HOLD'}
        
        close = data['close'] if 'close' in data.columns else data.iloc[:, 0]
        ma_fast = close.rolling(self.fast).mean()
        ma_slow = close.rolling(self.slow).mean()
        
        if ma_fast.iloc[-1] > ma_slow.iloc[-1] and ma_fast.iloc[-2] <= ma_slow.iloc[-2]:
            return {'action': 'BUY', 'reason': f'金叉: MA{self.fast}上穿MA{self.slow}'}
        elif ma_fast.iloc[-1] < ma_slow.iloc[-1] and ma_fast.iloc[-2] >= ma_slow.iloc[-2]:
            return {'action': 'SELL', 'reason': f'死叉: MA{self.fast}下穿MA{self.slow}'}
        return {'action': 'HOLD'}


class RSIStrategy:
    def __init__(self, period=14, oversold=30, overbought=70):
        self.name = "RSI策略"
        self.params = {'period': period, 'oversold': oversold, 'overbought': overbought}
        self.period = period
        self.oversold = oversold
        self.overbought = overbought
    
    def generate_signal(self, data):
        if len(data) < self.period + 1:
            return {'action': 'HOLD'}
        
        close = data['close'] if 'close' in data.columns else data.iloc[:, 0]
        delta = close.diff()
        gain = (delta.where(delta > 0, 0)).rolling(self.period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(self.period).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        
        if rsi.iloc[-1] < self.oversold:
            return {'action': 'BUY', 'reason': f'RSI超卖 {rsi.iloc[-1]:.1f}'}
        elif rsi.iloc[-1] > self.overbought:
            return {'action': 'SELL', 'reason': f'RSI超买 {rsi.iloc[-1]:.1f}'}
        return {'action': 'HOLD'}


# 策略注册表
STRATEGIES = {
    'MA': MACrossoverStrategy,
    'RSI': RSIStrategy,
    'RF': RandomForestStrategy,
    'LSTM': LSTMStrategy,
    'SENTIMENT': SentimentStrategy,
    'ENSEMBLE': EnsembleStrategy
}


def get_strategy(name: str, **params) -> object:
    """获取策略实例"""
    if name in STRATEGIES:
        return STRATEGIES[name](**params)
    return None


def list_strategies() -> list:
    """列出所有可用策略"""
    return [
        {'name': 'MA', 'display': '双均线交叉', 'type': 'traditional', 'description': '快线上穿慢线买入，下穿卖出'},
        {'name': 'RSI', 'display': 'RSI策略', 'type': 'traditional', 'description': 'RSI低于超卖线买入，高于超买线卖出'},
        {'name': 'RF', 'display': '随机森林策略', 'type': 'ml', 'description': '机器学习分类预测涨跌'},
        {'name': 'LSTM', 'display': 'LSTM深度学习', 'type': 'deep', 'description': '神经网络预测价格走势'},
        {'name': 'SENTIMENT', 'display': '情绪分析策略', 'type': 'sentiment', 'description': '基于市场情绪判断'},
        {'name': 'ENSEMBLE', 'display': '集成学习策略', 'type': 'ml', 'description': '多模型投票决策'}
    ]
