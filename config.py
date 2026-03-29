"""
Silence AI 配置文件
"""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

# 数据目录
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

# Web 配置
WEB_CONFIG = {
    "host": "0.0.0.0",
    "port": 5000,
    "debug": True
}

# 交易配置
TRADE_CONFIG = {
    "initial_cash": 100000,
    "commission": 0.0003,
    "slippage": 0.001,
    "max_position": 100000,
    "max_daily_loss": 5000
}

# 股票池
STOCK_POOL = {
    "600519": "贵州茅台",
    "000858": "五粮液",
    "002594": "比亚迪",
    "300750": "宁德时代",
    "000333": "美的集团",
    "600036": "招商银行",
    "601318": "中国平安",
    "000001": "平安银行"
}

# 数据源配置
DATA_SOURCE = {
    "akshare": True,
    "cache_seconds": 5  # 缓存5秒
}
