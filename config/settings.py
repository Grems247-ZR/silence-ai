"""
Silence AI 配置文件
"""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

# 端口配置（Render 会设置 PORT 环境变量）
PORT = int(os.environ.get("PORT", 3000))
HOST = os.environ.get("HOST", "0.0.0.0")

WEB_CONFIG = {
    "host": HOST,
    "port": PORT,
    "debug": False  # 生产环境关闭 debug
}

TRADE_CONFIG = {
    "initial_cash": 100000,
    "commission": 0.0003,
    "slippage": 0.001,
    "max_position": 100000,
    "max_daily_loss": 5000
}

# 股票池 - 热门股
STOCK_POOL = {
    "600519": "贵州茅台", "000858": "五粮液", "002594": "比亚迪",
    "300750": "宁德时代", "000333": "美的集团", "600036": "招商银行",
    "601318": "中国平安", "600276": "恒瑞医药", "000568": "泸州老窖"
}

DATA_SOURCE = {"akshare": True, "cache_seconds": 5}

LOG_CONFIG = {
    "level": "INFO",
    "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
}
