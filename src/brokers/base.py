"""
券商接口基类
"""

from abc import ABC, abstractmethod
import json
from datetime import datetime
from pathlib import Path


class Broker(ABC):
    """券商接口基类"""
    
    @abstractmethod
    def place_order(self, order):
        """下单"""
        pass
    
    @abstractmethod
    def get_position(self, symbol):
        """获取持仓"""
        pass
    
    @abstractmethod
    def get_account(self):
        """获取账户信息"""
        pass


class MockBroker(Broker):
    """模拟券商（用于测试）"""
    
    def __init__(self, initial_cash=100000):
        self.initial_cash = initial_cash
        self.cash = initial_cash
        self.positions = {}  # {symbol: quantity}
        self.orders = []
        self.trades = []
        self.data_file = Path("data/trades.json")
        self.data_file.parent.mkdir(exist_ok=True)
        self._load_history()
    
    def _load_history(self):
        """加载历史交易"""
        if self.data_file.exists():
            try:
                with open(self.data_file, 'r') as f:
                    data = json.load(f)
                    self.cash = data.get('cash', self.initial_cash)
                    self.positions = data.get('positions', {})
                    self.trades = data.get('trades', [])
            except:
                pass
    
    def _save_history(self):
        """保存交易历史"""
        with open(self.data_file, 'w') as f:
            json.dump({
                'cash': self.cash,
                'positions': self.positions,
                'trades': self.trades[-100:],
            }, f, indent=2)
    
    def place_order(self, order):
        """下单"""
        symbol = order['symbol']
        action = order['action']
        quantity = order['quantity']
        price = order.get('price', None)
        
        # 记录订单
        order_record = {
            'order_id': len(self.orders) + 1,
            'symbol': symbol,
            'action': action,
            'quantity': quantity,
            'price': price,
            'status': 'pending',
            'timestamp': datetime.now().isoformat()
        }
        self.orders.append(order_record)
        
        # 模拟成交
        if action == 'BUY':
            if price is None:
                from src.core.data_feed import data_feed
                price = data_feed.get_current_price(symbol)
                if price is None:
                    price = 100
            
            cost = price * quantity
            if cost <= self.cash:
                self.cash -= cost
                self.positions[symbol] = self.positions.get(symbol, 0) + quantity
                order_record['status'] = 'filled'
                order_record['filled_price'] = price
                
                trade = {
                    'type': 'BUY',
                    'symbol': symbol,
                    'quantity': quantity,
                    'price': price,
                    'cost': cost,
                    'timestamp': datetime.now().isoformat()
                }
                self.trades.append(trade)
                print(f"[交易] 买入 {symbol} {quantity}股 @ {price:.2f}")
            else:
                order_record['status'] = 'rejected'
                order_record['reason'] = '资金不足'
                print(f"[交易] 买入失败: 资金不足")
        
        elif action == 'SELL':
            current_position = self.positions.get(symbol, 0)
            if quantity <= current_position:
                if price is None:
                    from src.core.data_feed import data_feed
                    price = data_feed.get_current_price(symbol)
                    if price is None:
                        price = 100
                
                self.cash += price * quantity
                self.positions[symbol] = current_position - quantity
                if self.positions[symbol] == 0:
                    del self.positions[symbol]
                order_record['status'] = 'filled'
                order_record['filled_price'] = price
                
                trade = {
                    'type': 'SELL',
                    'symbol': symbol,
                    'quantity': quantity,
                    'price': price,
                    'proceed': price * quantity,
                    'timestamp': datetime.now().isoformat()
                }
                self.trades.append(trade)
                print(f"[交易] 卖出 {symbol} {quantity}股 @ {price:.2f}")
            else:
                order_record['status'] = 'rejected'
                order_record['reason'] = '持仓不足'
                print(f"[交易] 卖出失败: 持仓不足")
        
        self._save_history()
        return order_record
    
    def get_position(self, symbol):
        """获取持仓"""
        return self.positions.get(symbol, 0)
    
    def get_account(self):
        """获取账户信息"""
        total_value = self.cash
        from src.core.data_feed import data_feed
        
        for symbol, quantity in self.positions.items():
            price = data_feed.get_current_price(symbol)
            if price:
                total_value += price * quantity
        
        return {
            'cash': round(self.cash, 2),
            'positions': self.positions,
            'total_value': round(total_value, 2),
            'initial_cash': self.initial_cash,
            'pnl': round(total_value - self.initial_cash, 2),
            'pnl_percent': round((total_value - self.initial_cash) / self.initial_cash * 100, 2)
        }
    
    def get_trades(self, limit=50):
        """获取最近交易"""
        return self.trades[-limit:]


# 全局实例
broker = MockBroker(initial_cash=100000)
