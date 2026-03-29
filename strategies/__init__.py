"""
策略模块
"""

from .base import MAStrategy, RSIStrategy, MACDStrategy, BollingerStrategy, BaseStrategy

# 尝试导入机器学习策略
try:
    from .ml_strategies import LSTMStrategy, RandomForestStrategy, ReinforcementStrategy, EnsembleStrategy
    ML_AVAILABLE = True
except ImportError as e:
    ML_AVAILABLE = False
    print(f"⚠ 机器学习策略导入失败: {e}")

__all__ = [
    'BaseStrategy',
    'MAStrategy', 
    'RSIStrategy', 
    'MACDStrategy', 
    'BollingerStrategy',
]

if ML_AVAILABLE:
    __all__.extend(['LSTMStrategy', 'RandomForestStrategy', 'ReinforcementStrategy', 'EnsembleStrategy'])
