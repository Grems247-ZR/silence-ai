"""
量化投资核心引擎
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta


class QuantEngine:
    """量化投资核心引擎"""
    
    def __init__(self):
        self.strategies = []
        self.portfolios = {}
        self.risk_models = {}
        self.backtest_results = {}
    
    def calculate_sharpe(self, returns, risk_free_rate=0.03):
        """计算夏普比率"""
        if len(returns) == 0:
            return 0
        excess_returns = returns - risk_free_rate / 252
        if np.std(returns) == 0:
            return 0
        return np.sqrt(252) * np.mean(excess_returns) / np.std(returns)
    
    def calculate_sortino(self, returns, risk_free_rate=0.03):
        """计算索提诺比率（只考虑下行风险）"""
        if len(returns) == 0:
            return 0
        excess_returns = returns - risk_free_rate / 252
        downside_returns = excess_returns[excess_returns < 0]
        if len(downside_returns) == 0 or np.std(downside_returns) == 0:
            return 0
        return np.sqrt(252) * np.mean(excess_returns) / np.std(downside_returns)
    
    def calculate_max_drawdown(self, equity_curve):
        """计算最大回撤"""
        if len(equity_curve) == 0:
            return 0
        peak = np.maximum.accumulate(equity_curve)
        drawdown = (peak - equity_curve) / peak
        return np.max(drawdown) * 100
    
    def calculate_win_rate(self, trades):
        """计算胜率"""
        if not trades:
            return 0
        winning_trades = [t for t in trades if t.get('profit', 0) > 0]
        return len(winning_trades) / len(trades) * 100
    
    def calculate_profit_factor(self, trades):
        """计算盈亏比"""
        gross_profit = sum(t.get('profit', 0) for t in trades if t.get('profit', 0) > 0)
        gross_loss = abs(sum(t.get('profit', 0) for t in trades if t.get('profit', 0) < 0))
        if gross_loss == 0:
            return 0
        return gross_profit / gross_loss
    
    def get_performance_report(self, returns, equity_curve, trades):
        """生成完整绩效报告"""
        if len(returns) == 0:
            return {
                'total_return': 0,
                'annual_return': 0,
                'sharpe_ratio': 0,
                'sortino_ratio': 0,
                'max_drawdown': 0,
                'win_rate': 0,
                'profit_factor': 0,
                'total_trades': 0
            }
        
        total_return = (equity_curve[-1] / equity_curve[0] - 1) * 100 if len(equity_curve) > 0 else 0
        annual_return = np.mean(returns) * 252 * 100 if len(returns) > 0 else 0
        
        return {
            'total_return': round(total_return, 2),
            'annual_return': round(annual_return, 2),
            'sharpe_ratio': round(self.calculate_sharpe(returns), 3),
            'sortino_ratio': round(self.calculate_sortino(returns), 3),
            'max_drawdown': round(self.calculate_max_drawdown(equity_curve), 2),
            'win_rate': round(self.calculate_win_rate(trades), 1),
            'profit_factor': round(self.calculate_profit_factor(trades), 2),
            'total_trades': len(trades)
        }


quant_engine = QuantEngine()
