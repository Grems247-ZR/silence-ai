import os

# 更新 web/app.py 添加机器学习策略支持
with open('web/app.py', 'r', encoding='utf-8') as f:
    content = f.read()

# 添加机器学习策略导入
ml_import = '''
from strategies import MAStrategy, RSIStrategy, MACDStrategy, BollingerStrategy
try:
    from strategies import LSTMStrategy, RandomForestStrategy, ReinforcementStrategy, EnsembleStrategy
    ML_AVAILABLE = True
except ImportError:
    ML_AVAILABLE = False
    print("⚠ 机器学习策略未加载")'''

content = content.replace(
    'from strategies import MAStrategy, RSIStrategy, MACDStrategy, BollingerStrategy',
    ml_import
)

# 更新策略映射
old_mapping = '''    strategies = {
        'MA': MAStrategy(),
        'RSI': RSIStrategy(),
        'MACD': MACDStrategy(),
        'BOLL': BollingerStrategy()
    }'''

new_mapping = '''    strategies = {
        'MA': MAStrategy(),
        'RSI': RSIStrategy(),
        'MACD': MACDStrategy(),
        'BOLL': BollingerStrategy(),
        'LSTM': LSTMStrategy() if ML_AVAILABLE else MAStrategy(),
        'RF': RandomForestStrategy() if ML_AVAILABLE else MAStrategy(),
        'RL': ReinforcementStrategy() if ML_AVAILABLE else MAStrategy(),
        'ENSEMBLE': EnsembleStrategy() if ML_AVAILABLE else MAStrategy()
    }'''

content = content.replace(old_mapping, new_mapping)

# 保存
with open('web/app.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("✓ 已更新 API 支持机器学习策略")
