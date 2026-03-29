"""
回测引擎
"""

import pandas as pd
import numpy as np
from datetime import datetime


class BacktestEngine:
    """回测引擎"""
    
    def __init__(self, initial_cash=100000, commission=0.0003):
        self.initial_cash = initial_cash
        self.cash = initial_cash
        self.commission = commission
        self.positions = {}
        self.trades = []
        self.equity_curve = []
    
    def run(self, data, strategy):
        """运行回测"""
        self.cash = self.initial_cash
        self.positions = {}
        self.trades = []
        self.equity_curve = []
        
        for i in range(len(data)):
            current_data = data.iloc[:i+1]
            current_price = data.iloc[i]['close']
            timestamp = data.index[i] if hasattr(data, 'index') else i
            
            # 生成信号
            signal = strategy.generate_signal(current_data)
            
            # 执行交易
            if signal['action'] == 'BUY':
                self._buy(signal['symbol'], current_price)
            elif signal['action'] == 'SELL':
                self._sell(signal['symbol'], current_price)
            
            # 记录权益曲线
            total_value = self.cash
            for symbol, qty in self.positions.items():
                total_value += qty * current_price
            self.equity_curve.append({
                'timestamp': timestamp,
                'value': total_value,
                'cash': self.cash
            })
        
        return self.get_results()
    
    def _buy(self, symbol, price):
        """买入"""
        quantity = int(self.cash * 0.2 / price)  # 每次用20%资金
        if quantity <= 0:
            return
        
        cost = price * quantity * (1 + self.commission)
        if cost <= self.cash:
            self.cash -= cost
            self.positions[symbol] = self.positions.get(symbol, 0) + quantity
            self.trades.append({
                'timestamp': datetime.now(),
                'action': 'BUY',
                'symbol': symbol,
                'price': price,
                'quantity': quantity,
                'cost': cost
            })
    
    def _sell(self, symbol, price):
        """卖出"""
        if symbol not in self.positions:
            return
        
        quantity = self.positions[symbol]
        revenue = price * quantity * (1 - self.commission)
        self.cash += revenue
        del self.positions[symbol]
        
        self.trades.append({
            'timestamp': datetime.now(),
            'action': 'SELL',
            'symbol': symbol,
            'price': price,
            'quantity': quantity,
            'revenue': revenue
        })
    
    def get_results(self):
        """获取回测结果"""
        if not self.equity_curve:
            return None
        
        df_equity = pd.DataFrame(self.equity_curve)
        final_value = df_equity.iloc[-1]['value']
        total_return = (final_value - self.initial_cash) / self.initial_cash * 100
        
        # 计算最大回撤
        peak = df_equity['value'].expanding().max()
        drawdown = (df_equity['value'] - peak) / peak * 100
        max_drawdown = drawdown.min()
        
        # 计算夏普比率
        returns = df_equity['value'].pct_change().dropna()
        sharpe = returns.mean() / returns.std() * (252 ** 0.5) if returns.std() > 0 else 0
        
        return {
            'initial_cash': self.initial_cash,
            'final_value': round(final_value, 2),
            'total_return': round(total_return, 2),
            'max_drawdown': round(max_drawdown, 2),
            'sharpe_ratio': round(sharpe, 2),
            'total_trades': len(self.trades),
            'equity_curve': df_equity.to_dict('records'),
            'trades': self.trades[-50:]  # 最近50笔
        }
