"""
交易执行模块
"""

import json
from datetime import datetime
from pathlib import Path


class MockBroker:
    """模拟券商"""
    
    def __init__(self, initial_cash=100000):
        self.initial_cash = initial_cash
        self.cash = initial_cash
        self.positions = {}
        self.orders = []
        self.trades = []
        self.data_file = Path("data/trades.json")
        self.data_file.parent.mkdir(exist_ok=True)
        self._load_history()
    
    def _load_history(self):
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
        with open(self.data_file, 'w') as f:
            json.dump({
                'cash': self.cash,
                'positions': self.positions,
                'trades': self.trades[-100:],
            }, f, indent=2)
    
    def place_order(self, order):
        symbol = order['symbol']
        action = order['action']
        quantity = order['quantity']
        price = order.get('price')
        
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
                price = 100
            
            cost = price * quantity
            if cost <= self.cash:
                self.cash -= cost
                self.positions[symbol] = self.positions.get(symbol, 0) + quantity
                order_record['status'] = 'filled'
                order_record['filled_price'] = price
                
                self.trades.append({
                    'type': 'BUY',
                    'symbol': symbol,
                    'quantity': quantity,
                    'price': price,
                    'cost': cost,
                    'timestamp': datetime.now().isoformat()
                })
                print(f"[交易] 买入 {symbol} {quantity}股 @ {price:.2f}")
            else:
                order_record['status'] = 'rejected'
                order_record['reason'] = '资金不足'
                print(f"[交易] 买入失败: 资金不足")
        
        elif action == 'SELL':
            current_position = self.positions.get(symbol, 0)
            if quantity <= current_position:
                if price is None:
                    price = 100
                
                self.cash += price * quantity
                self.positions[symbol] = current_position - quantity
                if self.positions[symbol] == 0:
                    del self.positions[symbol]
                order_record['status'] = 'filled'
                order_record['filled_price'] = price
                
                self.trades.append({
                    'type': 'SELL',
                    'symbol': symbol,
                    'quantity': quantity,
                    'price': price,
                    'proceed': price * quantity,
                    'timestamp': datetime.now().isoformat()
                })
                print(f"[交易] 卖出 {symbol} {quantity}股 @ {price:.2f}")
            else:
                order_record['status'] = 'rejected'
                order_record['reason'] = '持仓不足'
                print(f"[交易] 卖出失败: 持仓不足")
        
        self._save_history()
        return order_record
    
    def get_position(self, symbol):
        return self.positions.get(symbol, 0)
    
    def get_account(self):
        # 计算总资产（使用模拟价格）
        total_value = self.cash
        for symbol, quantity in self.positions.items():
            # 简单的价格模拟
            code_num = int(symbol[-4:]) if symbol[-4:].isdigit() else 0
            if symbol.startswith('6'):
                price = 20 + (code_num % 80)
            elif symbol.startswith('3'):
                price = 30 + (code_num % 120)
            else:
                price = 15 + (code_num % 70)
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
        return self.trades[-limit:]


broker = MockBroker(initial_cash=100000)
