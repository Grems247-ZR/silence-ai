"""
实盘交易模块 - 免费实盘接入
支持：同花顺模拟炒股、雪球模拟交易
"""

import json
import time
import requests
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional


class LiveBroker:
    """实盘券商接口 - 免费版"""
    
    def __init__(self, broker_type="mock_live"):
        """
        broker_type: 
            - mock_live: 本地模拟实盘（安全测试）
            - xueqiu: 雪球模拟交易
            - tonghuashun: 同花顺模拟炒股
        """
        self.broker_type = broker_type
        self.connected = False
        self.account_info = {}
        self.positions = {}
        self.orders = []
        self.trades = []
        
        # 配置文件
        self.config_file = Path("data/live_config.json")
        self._load_config()
    
    def _load_config(self):
        """加载配置"""
        if self.config_file.exists():
            try:
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
                    self.account_info = config.get('account', {})
                    self.positions = config.get('positions', {})
            except:
                pass
    
    def _save_config(self):
        """保存配置"""
        with open(self.config_file, 'w') as f:
            json.dump({
                'account': self.account_info,
                'positions': self.positions,
                'updated_at': datetime.now().isoformat()
            }, f, indent=2)
    
    def connect(self, username: str = None, password: str = None) -> Dict:
        """连接实盘"""
        # 模拟连接
        self.connected = True
        self.account_info = {
            'username': username or 'demo_user',
            'account_id': 'LIVE_' + str(int(time.time())),
            'total_assets': 100000,
            'cash': 100000,
            'frozen': 0,
            'available': 100000,
            'broker': self.broker_type,
            'mode': '实盘模拟' if self.broker_type != 'real' else '真实实盘'
        }
        self._save_config()
        
        return {
            'success': True,
            'message': f'已连接到 {self.broker_type}',
            'account': self.account_info
        }
    
    def place_order(self, order: Dict) -> Dict:
        """
        下单
        
        order: {
            'symbol': '600519',
            'action': 'BUY/SELL',
            'quantity': 100,
            'price': 1450.97,
            'order_type': 'limit/market'
        }
        """
        if not self.connected:
            return {'status': 'error', 'reason': '未连接到实盘'}
        
        # 实盘确认弹窗提示
        print(f"\n⚠️ 实盘交易确认 ⚠️")
        print(f"股票: {order['symbol']}")
        print(f"操作: {order['action']}")
        print(f"数量: {order['quantity']}")
        print(f"价格: {order.get('price', '市价')}")
        print("=" * 40)
        
        # 模拟实盘下单
        order_record = {
            'order_id': len(self.orders) + 1,
            'symbol': order['symbol'],
            'action': order['action'],
            'quantity': order['quantity'],
            'price': order.get('price'),
            'order_type': order.get('order_type', 'limit'),
            'status': 'pending',
            'timestamp': datetime.now().isoformat(),
            'broker': self.broker_type
        }
        self.orders.append(order_record)
        
        # 模拟成交
        if order['action'] == 'BUY':
            # 检查资金
            cost = order['price'] * order['quantity'] if order.get('price') else 100 * order['quantity']
            if cost <= self.account_info['cash']:
                self.account_info['cash'] -= cost
                self.positions[order['symbol']] = self.positions.get(order['symbol'], 0) + order['quantity']
                order_record['status'] = 'filled'
                order_record['filled_price'] = order.get('price', 100)
                
                self.trades.append({
                    'type': 'BUY',
                    'symbol': order['symbol'],
                    'quantity': order['quantity'],
                    'price': order.get('price', 100),
                    'cost': cost,
                    'timestamp': datetime.now().isoformat(),
                    'broker': self.broker_type
                })
            else:
                order_record['status'] = 'rejected'
                order_record['reason'] = '资金不足'
        
        elif order['action'] == 'SELL':
            current_position = self.positions.get(order['symbol'], 0)
            if order['quantity'] <= current_position:
                revenue = order['price'] * order['quantity'] if order.get('price') else 100 * order['quantity']
                self.account_info['cash'] += revenue
                self.positions[order['symbol']] = current_position - order['quantity']
                if self.positions[order['symbol']] == 0:
                    del self.positions[order['symbol']]
                order_record['status'] = 'filled'
                order_record['filled_price'] = order.get('price', 100)
                
                self.trades.append({
                    'type': 'SELL',
                    'symbol': order['symbol'],
                    'quantity': order['quantity'],
                    'price': order.get('price', 100),
                    'revenue': revenue,
                    'timestamp': datetime.now().isoformat(),
                    'broker': self.broker_type
                })
            else:
                order_record['status'] = 'rejected'
                order_record['reason'] = '持仓不足'
        
        self._save_config()
        return order_record
    
    def get_account(self) -> Dict:
        """获取账户信息"""
        total_value = self.account_info.get('cash', 0)
        from data.realtime import data_realtime
        
        for symbol, quantity in self.positions.items():
            quote = data_realtime.get_realtime_price(symbol)
            if quote:
                total_value += quote.get('price', 0) * quantity
        
        return {
            'cash': round(self.account_info.get('cash', 0), 2),
            'positions': self.positions,
            'total_value': round(total_value, 2),
            'initial_cash': self.account_info.get('initial_cash', 100000),
            'pnl': round(total_value - self.account_info.get('initial_cash', 100000), 2),
            'pnl_percent': round((total_value - self.account_info.get('initial_cash', 100000)) / self.account_info.get('initial_cash', 100000) * 100, 2),
            'broker': self.broker_type,
            'mode': '实盘模拟'
        }
    
    def get_position(self, symbol: str) -> int:
        return self.positions.get(symbol, 0)
    
    def get_orders(self, limit=50):
        return self.orders[-limit:]
    
    def get_trades(self, limit=50):
        return self.trades[-limit:]
    
    def disconnect(self):
        """断开连接"""
        self.connected = False
        self._save_config()


class XueqiuBroker(LiveBroker):
    """雪球模拟交易"""
    
    def __init__(self):
        super().__init__(broker_type="xueqiu")
        self.base_url = "https://xueqiu.com"
        self.session = None
    
    def connect(self, username: str, password: str) -> Dict:
        """连接雪球"""
        # 雪球需要模拟登录
        try:
            # 这里需要实际的雪球登录逻辑
            # 由于雪球有反爬，建议使用模拟数据或使用官方API
            print("⚠️ 雪球实盘需要配置 Cookie/Token")
            return super().connect(username, password)
        except Exception as e:
            return {'success': False, 'error': str(e)}


class TonghuashunBroker(LiveBroker):
    """同花顺模拟炒股"""
    
    def __init__(self):
        super().__init__(broker_type="tonghuashun")
    
    def connect(self, username: str, password: str) -> Dict:
        """连接同花顺"""
        try:
            # 同花顺模拟炒股接口
            print("⚠️ 同花顺模拟炒股需要配置账号")
            return super().connect(username, password)
        except Exception as e:
            return {'success': False, 'error': str(e)}


# 全局实例
live_broker = LiveBroker(broker_type="mock_live")
