"""
风险控制模块
提供风险监控、止损止盈、仓位管理等风控功能
"""

import numpy as np
from typing import Dict, List, Optional
from datetime import datetime, timedelta


class RiskController:
    """风险控制器"""
    
    def __init__(self):
        self.risk_config = {
            'max_position_pct': 0.3,      # 单只股票最大仓位
            'max_portfolio_pct': 1.0,     # 最大总仓位
            'max_daily_loss_pct': 0.05,   # 每日最大亏损
            'max_total_loss_pct': 0.2,    # 总资金最大亏损
            'stop_loss_pct': 0.1,         # 止损比例
            'take_profit_pct': 0.2,       # 止盈比例
            'max_correlation': 0.7        # 最大相关性
        }
        
        self.daily_pnl = 0
        self.daily_trades = []
        self.total_pnl = 0
        self.positions = {}
        self.risk_log = []
    
    def update_config(self, config: Dict):
        """更新风控配置"""
        self.risk_config.update(config)
    
    def get_config(self) -> Dict:
        """获取当前配置"""
        return self.risk_config.copy()
    
    def check_order(self, order: Dict, portfolio: Dict) -> Dict:
        """
        检查订单是否符合风控规则
        
        Args:
            order: 订单信息 {symbol, action, price, quantity}
            portfolio: 投资组合 {cash, total_value, positions}
        
        Returns:
            {'passed': bool, 'message': str, 'suggested_quantity': int}
        """
        symbol = order['symbol']
        action = order['action']
        quantity = order['quantity']
        price = order['price']
        
        total_value = portfolio.get('total_value', 0)
        cash = portfolio.get('cash', 0)
        positions = portfolio.get('positions', {})
        
        # 1. 检查总亏损限制
        if self.total_pnl < -total_value * self.risk_config['max_total_loss_pct']:
            return {
                'passed': False,
                'message': f"总亏损已达上限: {abs(self.total_pnl):.2f} / {total_value * self.risk_config['max_total_loss_pct']:.2f}",
                'suggested_quantity': 0
            }
        
        # 2. 检查每日亏损限制
        if self.daily_pnl < -total_value * self.risk_config['max_daily_loss_pct']:
            return {
                'passed': False,
                'message': f"今日亏损已达上限: {abs(self.daily_pnl):.2f}",
                'suggested_quantity': 0
            }
        
        if action == 'BUY':
            # 3. 检查资金是否充足
            cost = price * quantity
            if cost > cash:
                return {
                    'passed': False,
                    'message': f"资金不足: 需要 {cost:.2f}, 可用 {cash:.2f}",
                    'suggested_quantity': int(cash / price)
                }
            
            # 4. 检查单只股票仓位限制
            current_position_value = positions.get(symbol, 0) * price
            new_position_value = current_position_value + cost
            if new_position_value > total_value * self.risk_config['max_position_pct']:
                max_quantity = int(total_value * self.risk_config['max_position_pct'] / price - current_position_value / price)
                return {
                    'passed': False,
                    'message': f"单只股票仓位超限: 最大允许 {self.risk_config['max_position_pct']*100}%",
                    'suggested_quantity': max(max_quantity, 0)
                }
        
        elif action == 'SELL':
            # 5. 检查持仓是否足够
            current_position = positions.get(symbol, 0)
            if quantity > current_position:
                return {
                    'passed': False,
                    'message': f"持仓不足: 需要 {quantity}, 持有 {current_position}",
                    'suggested_quantity': current_position
                }
        
        return {
            'passed': True,
            'message': "通过",
            'suggested_quantity': quantity
        }
    
    def check_stop_loss(self, symbol: str, current_price: float, entry_price: float) -> Dict:
        """
        检查止损止盈
        
        Returns:
            {'action': str, 'reason': str}
        """
        if entry_price <= 0:
            return {'action': 'HOLD', 'reason': ''}
        
        pnl_pct = (current_price - entry_price) / entry_price
        
        # 止损
        if pnl_pct <= -self.risk_config['stop_loss_pct']:
            return {
                'action': 'SELL',
                'reason': f"触发止损: 亏损 {abs(pnl_pct)*100:.1f}%"
            }
        
        # 止盈
        if pnl_pct >= self.risk_config['take_profit_pct']:
            return {
                'action': 'SELL',
                'reason': f"触发止盈: 盈利 {pnl_pct*100:.1f}%"
            }
        
        return {'action': 'HOLD', 'reason': ''}
    
    def calculate_position_size(self, symbol: str, price: float, portfolio: Dict, confidence: float = 0.5) -> int:
        """
        计算建议仓位大小（凯利公式）
        
        Args:
            symbol: 股票代码
            price: 当前价格
            portfolio: 投资组合
            confidence: 胜率信心 (0-1)
        
        Returns:
            建议买入数量
        """
        total_value = portfolio.get('total_value', 0)
        cash = portfolio.get('cash', 0)
        positions = portfolio.get('positions', {})
        
        # 凯利公式: f = (p * b - q) / b
        # 假设盈亏比 b = 2, 胜率 p = confidence
        b = 2  # 假设盈亏比
        p = confidence
        q = 1 - p
        kelly_pct = max(0, (p * b - q) / b)
        
        # 限制最大仓位
        max_position_pct = min(kelly_pct, self.risk_config['max_position_pct'])
        
        current_position_value = positions.get(symbol, 0) * price
        max_position_value = total_value * max_position_pct
        available = max_position_value - current_position_value
        available = min(available, cash)
        
        if available <= 0:
            return 0
        
        quantity = int(available / price)
        return quantity
    
    def update_daily_pnl(self, pnl: float):
        """更新每日盈亏"""
        self.daily_pnl += pnl
        self.daily_trades.append({
            'time': datetime.now().isoformat(),
            'pnl': pnl,
            'cumulative': self.daily_pnl
        })
    
    def reset_daily(self):
        """重置每日数据"""
        self.daily_pnl = 0
        self.daily_trades = []
    
    def update_total_pnl(self, pnl: float):
        """更新总盈亏"""
        self.total_pnl += pnl
    
    def get_risk_status(self, portfolio: Dict) -> Dict:
        """获取风险状态"""
        total_value = portfolio.get('total_value', 0)
        
        return {
            'daily_pnl': round(self.daily_pnl, 2),
            'daily_loss_limit': round(total_value * self.risk_config['max_daily_loss_pct'], 2),
            'daily_loss_used': round(abs(self.daily_pnl) / (total_value * self.risk_config['max_daily_loss_pct']) * 100, 1) if self.daily_pnl < 0 else 0,
            'total_pnl': round(self.total_pnl, 2),
            'total_loss_limit': round(total_value * self.risk_config['max_total_loss_pct'], 2),
            'total_loss_used': round(abs(self.total_pnl) / (total_value * self.risk_config['max_total_loss_pct']) * 100, 1) if self.total_pnl < 0 else 0,
            'positions_count': len(portfolio.get('positions', {})),
            'total_position_value': total_value - portfolio.get('cash', 0),
            'position_ratio': round((total_value - portfolio.get('cash', 0)) / total_value * 100, 1) if total_value > 0 else 0
        }
    
    def get_stop_loss_price(self, entry_price: float) -> float:
        """获取止损价格"""
        return entry_price * (1 - self.risk_config['stop_loss_pct'])
    
    def get_take_profit_price(self, entry_price: float) -> float:
        """获取止盈价格"""
        return entry_price * (1 + self.risk_config['take_profit_pct'])


class PositionSizer:
    """仓位计算器"""
    
    @staticmethod
    def fixed_fraction(capital: float, fraction: float, price: float) -> int:
        """固定比例仓位"""
        return int(capital * fraction / price)
    
    @staticmethod
    def kelly(win_rate: float, win_loss_ratio: float, capital: float, price: float) -> int:
        """凯利公式"""
        if win_loss_ratio <= 0:
            return 0
        f = (win_rate * win_loss_ratio - (1 - win_rate)) / win_loss_ratio
        f = max(0, min(f, 0.25))  # 限制最大25%
        return int(capital * f / price)
    
    @staticmethod
    def volatility_based(capital: float, volatility: float, target_vol: float = 0.2, price: float = 1) -> int:
        """基于波动率的仓位"""
        if volatility <= 0:
            return 0
        position_pct = target_vol / volatility
        position_pct = min(position_pct, 0.3)  # 限制最大30%
        return int(capital * position_pct / price)


risk_controller = RiskController()
position_sizer = PositionSizer()
