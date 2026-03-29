"""
方案 A: 内部模拟盘 (完全免费)
逻辑：纯本地数据计算，从全局快照获取真实价格进行模拟撮合
"""

import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List

from .base_broker import BaseBroker


class MockBroker(BaseBroker):
    """
    内部模拟盘
    - 完全免费
    - 使用真实行情价格撮合
    - 数据本地存储
    """
    
    def __init__(self, initial_cash: float = 100000):
        super().__init__("内部模拟盘")
        self.initial_cash = initial_cash
        self.cash = initial_cash
        self.positions: Dict[str, int] = {}
        self.orders: List[Dict] = []
        self.trades: List[Dict] = []
        self.data_file = Path("data/mock_broker.json")
        self._load_data()
    
    def _load_data(self):
        """加载历史数据"""
        if self.data_file.exists():
            try:
                with open(self.data_file, 'r') as f:
                    data = json.load(f)
                    self.cash = data.get('cash', self.initial_cash)
                    self.positions = data.get('positions', {})
                    self.trades = data.get('trades', [])
            except:
                pass
    
    def _save_data(self):
        """保存数据"""
        with open(self.data_file, 'w') as f:
            json.dump({
                'cash': self.cash,
                'positions': self.positions,
                'trades': self.trades[-100:],
                'updated_at': datetime.now().isoformat()
            }, f, indent=2)
    
    def connect(self, **kwargs) -> Dict:
        """连接模拟盘"""
        self.connected = True
        self.last_update = datetime.now()
        return {
            'success': True,
            'message': f'已连接到{self.name}',
            'balance': {
                'total': self.cash + self._get_positions_value(),
                'cash': self.cash,
                'available': self.cash
            }
        }
    
    def _get_positions_value(self) -> float:
        """计算持仓市值"""
        total = 0
        for symbol, qty in self.positions.items():
            price = self._get_current_price(symbol)
            if price:
                total += price * qty
        return total
    
    def get_balance(self) -> Dict:
        """获取账户余额"""
        positions_value = self._get_positions_value()
        return {
            'total': round(self.cash + positions_value, 2),
            'cash': round(self.cash, 2),
            'positions_value': round(positions_value, 2),
            'available': round(self.cash, 2),
            'frozen': 0
        }
    
    def get_positions(self) -> List[Dict]:
        """获取持仓列表"""
        positions = []
        for symbol, qty in self.positions.items():
            price = self._get_current_price(symbol)
            positions.append({
                'symbol': symbol,
                'quantity': qty,
                'avg_price': 0,  # 简化，不记录成本价
                'current_price': price,
                'value': price * qty if price else 0
            })
        return positions
    
    def order(self, symbol: str, amount: int, side: str = 'buy', price: float = None) -> Dict:
        """
        下单
        - symbol: 股票代码
        - amount: 数量（股）
        - side: 'buy' 或 'sell'
        - price: 限价（可选）
        """
        if not self.connected:
            return {'success': False, 'error': '未连接', 'message': '请先连接交易引擎'}
        
        # 获取当前价格
        current_price = price or self._get_current_price(symbol)
        if current_price == 0:
            return {'success': False, 'error': '无法获取价格', 'message': '获取股票价格失败'}
        
        order_id = len(self.orders) + 1
        order = {
            'id': order_id,
            'symbol': symbol,
            'amount': amount,
            'side': side,
            'price': current_price,
            'status': 'pending',
            'created_at': datetime.now().isoformat()
        }
        self.orders.append(order)
        
        # 模拟撮合
        if side == 'buy':
            cost = current_price * amount
            if cost <= self.cash:
                self.cash -= cost
                self.positions[symbol] = self.positions.get(symbol, 0) + amount
                order['status'] = 'filled'
                order['filled_price'] = current_price
                
                self.trades.append({
                    'id': len(self.trades) + 1,
                    'symbol': symbol,
                    'side': 'BUY',
                    'amount': amount,
                    'price': current_price,
                    'timestamp': datetime.now().isoformat()
                })
                self._save_data()
                
                return {
                    'success': True,
                    'order_id': order_id,
                    'status': 'filled',
                    'price': current_price,
                    'message': f'买入成功: {symbol} {amount}股 @ {current_price:.2f}'
                }
            else:
                order['status'] = 'rejected'
                return {
                    'success': False,
                    'error': '资金不足',
                    'message': f'资金不足: 需要{current_price * amount:.2f}, 可用{self.cash:.2f}'
                }
        
        elif side == 'sell':
            current_position = self.positions.get(symbol, 0)
            if amount <= current_position:
                revenue = current_price * amount
                self.cash += revenue
                self.positions[symbol] = current_position - amount
                if self.positions[symbol] == 0:
                    del self.positions[symbol]
                order['status'] = 'filled'
                order['filled_price'] = current_price
                
                self.trades.append({
                    'id': len(self.trades) + 1,
                    'symbol': symbol,
                    'side': 'SELL',
                    'amount': amount,
                    'price': current_price,
                    'timestamp': datetime.now().isoformat()
                })
                self._save_data()
                
                return {
                    'success': True,
                    'order_id': order_id,
                    'status': 'filled',
                    'price': current_price,
                    'message': f'卖出成功: {symbol} {amount}股 @ {current_price:.2f}'
                }
            else:
                order['status'] = 'rejected'
                return {
                    'success': False,
                    'error': '持仓不足',
                    'message': f'持仓不足: 持有{current_position}股, 需要{amount}股'
                }
        
        return {'success': False, 'error': '无效操作', 'message': f'不支持的操作: {side}'}
    
    def get_trades(self, limit: int = 50) -> List[Dict]:
        """获取交易记录"""
        return self.trades[-limit:]
    
    def reset(self) -> Dict:
        """重置账户"""
        self.cash = self.initial_cash
        self.positions = {}
        self.orders = []
        self.trades = []
        self._save_data()
        return {'success': True, 'message': '账户已重置'}
