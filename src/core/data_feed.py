"""
行情数据获取模块
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random


class DataFeed:
    """行情数据提供者"""
    
    def __init__(self, mode="mock"):
        self.mode = mode
        self.cache = {}
        
        # 模拟股票数据
        self.mock_prices = {
            "600519": {"base": 1450.0, "volatility": 0.02, "current": 1450.0},
            "002594": {"base": 280.0, "volatility": 0.03, "current": 280.0},
            "300750": {"base": 240.0, "volatility": 0.025, "current": 240.0},
            "00700": {"base": 350.0, "volatility": 0.02, "current": 350.0},
            "09988": {"base": 85.0, "volatility": 0.03, "current": 85.0},
        }
        
        # 初始化当前价格
        for symbol in self.mock_prices:
            base = self.mock_prices[symbol]["base"]
            change = np.random.randn() * 0.01
            self.mock_prices[symbol]["current"] = round(base * (1 + change), 2)
    
    def get_current_price(self, symbol):
        """获取当前价格"""
        if self.mode == "mock":
            if symbol in self.mock_prices:
                # 价格随机波动
                base = self.mock_prices[symbol]["current"]
                change = np.random.randn() * 0.005  # 0.5% 波动
                new_price = base * (1 + change)
                # 限制波动范围在 ±2% 内
                new_price = max(new_price, base * 0.98)
                new_price = min(new_price, base * 1.02)
                self.mock_prices[symbol]["current"] = round(new_price, 2)
                return round(new_price, 2)
            else:
                return round(random.uniform(50, 500), 2)
        return None
    
    def get_history(self, symbol, days=30):
        """获取历史数据"""
        if self.mode == "mock":
            dates = [datetime.now() - timedelta(days=i) for i in range(days, 0, -1)]
            base = self.mock_prices.get(symbol, {}).get("base", 100)
            prices = []
            for i in range(days):
                change = np.random.randn() * 0.02
                price = base * (1 + change * (i / days))
                prices.append(round(price, 2))
            
            df = pd.DataFrame({
                'date': dates,
                'close': prices,
                'volume': np.random.randint(100000, 1000000, days)
            })
            return df
        return None
    
    def get_realtime_quote(self, symbol):
        """获取实时报价"""
        price = self.get_current_price(symbol)
        if price:
            return {
                "symbol": symbol,
                "price": price,
                "timestamp": datetime.now().isoformat(),
                "bid": round(price * 0.999, 2),
                "ask": round(price * 1.001, 2),
            }
        return None


# 全局实例
data_feed = DataFeed(mode="mock")
