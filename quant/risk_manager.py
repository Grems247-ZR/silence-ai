"""
风险管理系统
"""

import numpy as np
from typing import Dict, List


class RiskManager:
    """风险管理器"""
    
    def __init__(self, max_position_pct=0.3, max_daily_loss_pct=0.05, stop_loss_pct=0.1):
        self.max_position_pct = max_position_pct  # 单只股票最大仓位
        self.max_daily_loss_pct = max_daily_loss_pct  # 每日最大亏损
        self.stop_loss_pct = stop_loss_pct  # 止损比例
        self.today_pnl = 0
        self.today = None
    
    def check_order(self, order: Dict, portfolio: Dict) -> Tuple[bool, str]:
        """检查订单是否符合风控规则"""
        total_value = portfolio.get('total_value', 0)
        cash = portfolio.get('cash', 0)
        
        # 检查每日亏损
        if self.today_pnl < -total_value * self.max_daily_loss_pct:
            return False, "今日亏损已达上限，暂停交易"
        
        if order['action'] == 'BUY':
            cost = order['price'] * order['quantity']
            if cost > cash:
                return False, "现金不足"
            
            # 检查单只股票仓位
            current_position_value = portfolio.get('positions', {}).get(order['symbol'], 0) * order['price']
            new_position_value = current_position_value + cost
            if new_position_value > total_value * self.max_position_pct:
                return False, f"单只股票仓位超过{self.max_position_pct*100}%"
        
        return True, "通过"
    
    def calculate_position_size(self, symbol: str, price: float, portfolio: Dict) -> int:
        """计算建议仓位大小"""
        total_value = portfolio.get('total_value', 0)
        max_position_value = total_value * self.max_position_pct
        current_position = portfolio.get('positions', {}).get(symbol, 0) * price
        available = max_position_value - current_position
        if available <= 0:
            return 0
        quantity = int(available / price)
        return quantity


class PerformanceAnalyzer:
    """绩效分析器"""
    
    @staticmethod
    def calculate_metrics(returns: pd.Series, trades: List[Dict]) -> Dict:
        """计算绩效指标"""
        if len(returns) == 0:
            return {}
        
        # 收益率
        total_return = (returns + 1).prod() - 1
        
        # 年化收益
        annual_return = (1 + total_return) ** (252 / len(returns)) - 1 if len(returns) > 0 else 0
        
        # 波动率
        volatility = returns.std() * np.sqrt(252)
        
        # 夏普比率
        sharpe = (annual_return - 0.03) / volatility if volatility > 0 else 0
        
        # 最大回撤
        cum_returns = (1 + returns).cumprod()
        peak = cum_returns.expanding().max()
        drawdown = (cum_returns - peak) / peak
        max_drawdown = drawdown.min()
        
        # 胜率
        if trades:
            winning_trades = [t for t in trades if t.get('profit', 0) > 0]
            win_rate = len(winning_trades) / len(trades)
        else:
            win_rate = 0
        
        # 盈亏比
        if trades:
            avg_win = np.mean([t['profit'] for t in trades if t.get('profit', 0) > 0]) if winning_trades else 0
            avg_loss = abs(np.mean([t['profit'] for t in trades if t.get('profit', 0) < 0])) if len(trades) - len(winning_trades) > 0 else 0
            profit_factor = avg_win / avg_loss if avg_loss > 0 else 0
        else:
            profit_factor = 0
        
        return {
            'total_return': total_return * 100,
            'annual_return': annual_return * 100,
            'volatility': volatility * 100,
            'sharpe_ratio': sharpe,
            'max_drawdown': max_drawdown * 100,
            'win_rate': win_rate * 100,
            'profit_factor': profit_factor,
            'total_trades': len(trades)
        }
