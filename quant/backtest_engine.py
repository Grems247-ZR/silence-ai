"""
回测引擎 - 使用真实历史数据
"""

import pandas as pd
import numpy as np
from data.history_manager import history_manager


class BacktestEngine:
    """专业回测引擎"""
    
    def __init__(self, initial_capital=100000, commission=0.0003):
        self.initial_capital = initial_capital
        self.commission = commission
    
    def run_backtest(self, symbol: str, strategy, start_date: str, end_date: str):
        """
        运行回测
        
        Args:
            symbol: 股票代码
            strategy: 策略对象
            start_date: 开始日期 "2023-01-01"
            end_date: 结束日期 "2024-12-31"
        """
        # 从历史数据管理器获取真实K线
        df = history_manager.get_kline(symbol, start_date, end_date)
        
        if df is None or df.empty:
            return {'error': '获取历史数据失败'}
        
        # 模拟交易
        capital = self.initial_capital
        position = 0
        trades = []
        equity_curve = []
        daily_returns = []
        
        for i, row in df.iterrows():
            price = row['close']
            date = row['date'].strftime('%Y-%m-%d') if hasattr(row['date'], 'strftime') else str(row['date'])
            
            # 生成信号
            signal = self._generate_signal(strategy, df.iloc[:i+1])
            
            if signal and signal.get('action') == 'BUY' and capital > 0:
                quantity = min(int(capital * 0.9 / price), 1000)
                if quantity > 0:
                    cost = price * quantity * (1 + self.commission)
                    capital -= cost
                    position += quantity
                    trades.append({
                        'date': date,
                        'type': 'BUY',
                        'price': price,
                        'quantity': quantity,
                        'cost': cost,
                        'profit': 0
                    })
            
            elif signal and signal.get('action') == 'SELL' and position > 0:
                revenue = price * position * (1 - self.commission)
                capital += revenue
                profit = revenue - (trades[-1]['cost'] if trades else 0)
                trades.append({
                    'date': date,
                    'type': 'SELL',
                    'price': price,
                    'quantity': position,
                    'revenue': revenue,
                    'profit': profit
                })
                position = 0
            
            total_value = capital + position * price
            equity_curve.append(total_value)
            
            if len(equity_curve) > 1:
                daily_return = (equity_curve[-1] - equity_curve[-2]) / equity_curve[-2]
                daily_returns.append(daily_return)
        
        # 计算绩效
        returns_series = pd.Series(daily_returns)
        performance = self._calculate_performance(returns_series, equity_curve, trades)
        performance['trades'] = trades[-50:]
        
        return performance
    
    def _generate_signal(self, strategy, data):
        """生成交易信号"""
        try:
            return strategy.generate_signal(data)
        except:
            return None
    
    def _calculate_performance(self, returns, equity, trades):
        """计算绩效指标"""
        if len(returns) == 0:
            return {
                'total_return': 0,
                'annual_return': 0,
                'sharpe_ratio': 0,
                'max_drawdown': 0,
                'win_rate': 0,
                'profit_factor': 0,
                'total_trades': 0,
                'initial_cash': self.initial_capital,
                'final_value': self.initial_capital
            }
        
        total_return = (equity[-1] / equity[0] - 1) * 100 if equity else 0
        annual_return = returns.mean() * 252 * 100 if len(returns) > 0 else 0
        sharpe = (returns.mean() / returns.std() * np.sqrt(252)) if returns.std() > 0 else 0
        
        # 最大回撤
        peak = np.maximum.accumulate(equity)
        drawdown = (peak - equity) / peak
        max_drawdown = drawdown.max() * 100
        
        # 胜率
        if trades:
            winning = [t for t in trades if t.get('profit', 0) > 0]
            win_rate = len(winning) / len(trades) * 100
            gross_profit = sum(t['profit'] for t in trades if t.get('profit', 0) > 0)
            gross_loss = abs(sum(t['profit'] for t in trades if t.get('profit', 0) < 0))
            profit_factor = gross_profit / gross_loss if gross_loss > 0 else 0
        else:
            win_rate = 0
            profit_factor = 0
        
        return {
            'total_return': round(total_return, 2),
            'annual_return': round(annual_return, 2),
            'sharpe_ratio': round(sharpe, 3),
            'max_drawdown': round(max_drawdown, 2),
            'win_rate': round(win_rate, 1),
            'profit_factor': round(profit_factor, 2),
            'total_trades': len(trades),
            'initial_cash': self.initial_capital,
            'final_value': round(equity[-1], 2) if equity else self.initial_capital
        }


backtest_engine = BacktestEngine()
