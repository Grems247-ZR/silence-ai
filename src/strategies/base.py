"""
策略基类
"""

from abc import ABC, abstractmethod


class Strategy(ABC):
    """策略基类"""
    
    def __init__(self, name):
        self.name = name
        self.positions = {}
        self.orders = []
    
    @abstractmethod
    def on_data(self, data):
        """处理新数据（多个股票）"""
        pass
    
    @abstractmethod
    def on_bar(self, symbol, bar):
        """处理单根K线"""
        pass
    
    def buy(self, symbol, quantity, price=None):
        """买入信号"""
        return {
            "action": "BUY",
            "symbol": symbol,
            "quantity": quantity,
            "price": price,
            "strategy": self.name
        }
    
    def sell(self, symbol, quantity, price=None):
        """卖出信号"""
        return {
            "action": "SELL",
            "symbol": symbol,
            "quantity": quantity,
            "price": price,
            "strategy": self.name
        }


class SimpleMAStrategy(Strategy):
    """简单均线策略"""
    
    def __init__(self, name="MA_Strategy", fast=5, slow=20):
        super().__init__(name)
        self.fast = fast
        self.slow = slow
        self.prices = {}
        self.last_signal = {}
    
    def on_data(self, data):
        """处理多个股票的数据"""
        signals = []
        if isinstance(data, dict):
            for symbol, bar in data.items():
                signal = self.on_bar(symbol, bar)
                if signal:
                    signals.append(signal)
        return signals
    
    def on_bar(self, symbol, bar):
        """当新K线到来时"""
        if symbol not in self.prices:
            self.prices[symbol] = []
        
        # 获取价格
        if isinstance(bar, dict):
            close = bar.get('close', bar.get('price', 0))
        else:
            close = bar
        
        if close == 0:
            return None
            
        self.prices[symbol].append(close)
        
        if len(self.prices[symbol]) < self.slow:
            return None
        
        # 计算均线
        fast_ma = sum(self.prices[symbol][-self.fast:]) / self.fast
        slow_ma = sum(self.prices[symbol][-self.slow:]) / self.slow
        
        current_signal = None
        
        if fast_ma > slow_ma and self.last_signal.get(symbol) != "BUY":
            current_signal = "BUY"
        elif fast_ma < slow_ma and self.last_signal.get(symbol) != "SELL":
            current_signal = "SELL"
        
        if current_signal:
            self.last_signal[symbol] = current_signal
            
            if current_signal == "BUY":
                return self.buy(symbol, 100)
            else:
                return self.sell(symbol, 100)
        
        return None


class MeanReversionStrategy(Strategy):
    """均值回归策略"""
    
    def __init__(self, name="MeanReversion", lookback=20, threshold=2):
        super().__init__(name)
        self.lookback = lookback
        self.threshold = threshold
        self.prices = {}
    
    def on_data(self, data):
        """处理多个股票的数据"""
        signals = []
        if isinstance(data, dict):
            for symbol, bar in data.items():
                signal = self.on_bar(symbol, bar)
                if signal:
                    signals.append(signal)
        return signals
    
    def on_bar(self, symbol, bar):
        """当新K线到来时"""
        if symbol not in self.prices:
            self.prices[symbol] = []
        
        # 获取价格
        if isinstance(bar, dict):
            close = bar.get('close', bar.get('price', 0))
        else:
            close = bar
        
        if close == 0:
            return None
            
        self.prices[symbol].append(close)
        
        if len(self.prices[symbol]) < self.lookback:
            return None
        
        # 计算均值和标准差
        recent = self.prices[symbol][-self.lookback:]
        mean = sum(recent) / len(recent)
        variance = sum((x - mean) ** 2 for x in recent) / len(recent)
        std = variance ** 0.5
        
        if std == 0:
            return None
        
        z_score = (close - mean) / std
        
        if z_score < -self.threshold:
            return self.buy(symbol, 100)
        elif z_score > self.threshold:
            return self.sell(symbol, 100)
        
        return None
