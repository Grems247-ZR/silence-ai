"""
策略基类和所有策略实现
"""

from abc import ABC, abstractmethod
import pandas as pd
import numpy as np


class BaseStrategy(ABC):
    """策略基类"""
    
    def __init__(self, name, params=None):
        self.name = name
        self.params = params or {}
        self.signals = []
    
    @abstractmethod
    def generate_signal(self, data):
        """生成交易信号"""
        pass
    
    def buy(self, symbol, price, quantity=100):
        return {'action': 'BUY', 'symbol': symbol, 'price': price, 'quantity': quantity}
    
    def sell(self, symbol, price, quantity=100):
        return {'action': 'SELL', 'symbol': symbol, 'price': price, 'quantity': quantity}
    
    def hold(self):
        return {'action': 'HOLD'}


class MAStrategy(BaseStrategy):
    """均线交叉策略"""
    
    def __init__(self, fast=5, slow=20):
        super().__init__(f"MA_{fast}_{slow}", {'fast': fast, 'slow': slow})
        self.fast = fast
        self.slow = slow
    
    def generate_signal(self, data):
        try:
            # 获取价格数据
            if isinstance(data, pd.DataFrame):
                if 'close' in data.columns:
                    prices = data['close'].values
                else:
                    prices = data.iloc[:, 0].values
            elif isinstance(data, pd.Series):
                prices = data.values
            elif isinstance(data, list) or isinstance(data, np.ndarray):
                prices = np.array(data)
            else:
                prices = np.array(data)
            
            if len(prices) < self.slow:
                return self.hold()
            
            fast_ma = np.mean(prices[-self.fast:])
            slow_ma = np.mean(prices[-self.slow:])
            
            if fast_ma > slow_ma:
                symbol = data.get('symbol', 'UNKNOWN') if hasattr(data, 'get') else 'UNKNOWN'
                return self.buy(symbol, prices[-1])
            elif fast_ma < slow_ma:
                symbol = data.get('symbol', 'UNKNOWN') if hasattr(data, 'get') else 'UNKNOWN'
                return self.sell(symbol, prices[-1])
        except Exception as e:
            print(f"MA Strategy error: {e}")
        
        return self.hold()


class RSIStrategy(BaseStrategy):
    """RSI 超买超卖策略"""
    
    def __init__(self, period=14, oversold=30, overbought=70):
        super().__init__(f"RSI_{period}", {'period': period, 'oversold': oversold, 'overbought': overbought})
        self.period = period
        self.oversold = oversold
        self.overbought = overbought
    
    def calculate_rsi(self, prices):
        """计算 RSI"""
        if len(prices) < self.period + 1:
            return 50
        
        deltas = np.diff(prices)
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)
        
        avg_gain = np.mean(gains[:self.period])
        avg_loss = np.mean(losses[:self.period])
        
        if avg_loss == 0:
            return 100
        
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        
        return rsi
    
    def generate_signal(self, data):
        try:
            # 获取价格数据
            if isinstance(data, pd.DataFrame):
                if 'close' in data.columns:
                    prices = data['close'].values
                else:
                    prices = data.iloc[:, 0].values
            elif isinstance(data, pd.Series):
                prices = data.values
            elif isinstance(data, list) or isinstance(data, np.ndarray):
                prices = np.array(data)
            else:
                prices = np.array(data)
            
            if len(prices) < self.period + 1:
                return self.hold()
            
            rsi = self.calculate_rsi(prices)
            
            if rsi < self.oversold:
                symbol = data.get('symbol', 'UNKNOWN') if hasattr(data, 'get') else 'UNKNOWN'
                return self.buy(symbol, prices[-1])
            elif rsi > self.overbought:
                symbol = data.get('symbol', 'UNKNOWN') if hasattr(data, 'get') else 'UNKNOWN'
                return self.sell(symbol, prices[-1])
        except Exception as e:
            print(f"RSI Strategy error: {e}")
        
        return self.hold()


class MACDStrategy(BaseStrategy):
    """MACD 策略"""
    
    def __init__(self, fast=12, slow=26, signal=9):
        super().__init__(f"MACD_{fast}_{slow}", {'fast': fast, 'slow': slow, 'signal': signal})
        self.fast = fast
        self.slow = slow
        self.signal = signal
        self.prev_macd = None
        self.prev_signal = None
    
    def generate_signal(self, data):
        try:
            # 获取价格数据
            if isinstance(data, pd.DataFrame):
                if 'close' in data.columns:
                    prices = data['close'].values
                else:
                    prices = data.iloc[:, 0].values
            elif isinstance(data, pd.Series):
                prices = data.values
            elif isinstance(data, list) or isinstance(data, np.ndarray):
                prices = np.array(data)
            else:
                prices = np.array(data)
            
            if len(prices) < self.slow + self.signal:
                return self.hold()
            
            # 计算EMA
            ema_fast = self._ema(prices, self.fast)
            ema_slow = self._ema(prices, self.slow)
            macd_line = ema_fast - ema_slow
            signal_line = self._ema(macd_line, self.signal)
            
            current_macd = macd_line[-1]
            current_signal = signal_line[-1]
            prev_macd = macd_line[-2]
            prev_signal = signal_line[-2]
            
            # 金叉买入
            if prev_macd <= prev_signal and current_macd > current_signal:
                symbol = data.get('symbol', 'UNKNOWN') if hasattr(data, 'get') else 'UNKNOWN'
                return self.buy(symbol, prices[-1])
            # 死叉卖出
            elif prev_macd >= prev_signal and current_macd < current_signal:
                symbol = data.get('symbol', 'UNKNOWN') if hasattr(data, 'get') else 'UNKNOWN'
                return self.sell(symbol, prices[-1])
        except Exception as e:
            print(f"MACD Strategy error: {e}")
        
        return self.hold()
    
    def _ema(self, data, period):
        """计算EMA"""
        alpha = 2 / (period + 1)
        ema = np.zeros_like(data)
        ema[0] = data[0]
        for i in range(1, len(data)):
            ema[i] = alpha * data[i] + (1 - alpha) * ema[i-1]
        return ema


class BollingerStrategy(BaseStrategy):
    """布林带策略"""
    
    def __init__(self, period=20, std_dev=2):
        super().__init__(f"Bollinger_{period}", {'period': period, 'std_dev': std_dev})
        self.period = period
        self.std_dev = std_dev
    
    def generate_signal(self, data):
        try:
            # 获取价格数据
            if isinstance(data, pd.DataFrame):
                if 'close' in data.columns:
                    prices = data['close'].values
                else:
                    prices = data.iloc[:, 0].values
            elif isinstance(data, pd.Series):
                prices = data.values
            elif isinstance(data, list) or isinstance(data, np.ndarray):
                prices = np.array(data)
            else:
                prices = np.array(data)
            
            if len(prices) < self.period:
                return self.hold()
            
            # 计算布林带
            ma = np.mean(prices[-self.period:])
            std = np.std(prices[-self.period:])
            upper = ma + self.std_dev * std
            lower = ma - self.std_dev * std
            
            current_price = prices[-1]
            
            # 价格触及下轨买入
            if current_price <= lower:
                symbol = data.get('symbol', 'UNKNOWN') if hasattr(data, 'get') else 'UNKNOWN'
                return self.buy(symbol, current_price)
            # 价格触及上轨卖出
            elif current_price >= upper:
                symbol = data.get('symbol', 'UNKNOWN') if hasattr(data, 'get') else 'UNKNOWN'
                return self.sell(symbol, current_price)
        except Exception as e:
            print(f"Bollinger Strategy error: {e}")
        
        return self.hold()


# 导出策略类
__all__ = ['MAStrategy', 'RSIStrategy', 'MACDStrategy', 'BollingerStrategy']
