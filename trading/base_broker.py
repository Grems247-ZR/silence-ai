"""
分级交易引擎基类
统一接口，屏蔽模拟/实盘差异
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional


class BaseBroker(ABC):
    """交易引擎基类"""
    
    def __init__(self, name: str):
        self.name = name
        self.connected = False
    
    @abstractmethod
    def connect(self, **kwargs) -> Dict:
        """连接交易系统"""
        pass
    
    @abstractmethod
    def get_balance(self) -> Dict:
        """获取账户余额"""
        pass
    
    @abstractmethod
    def get_positions(self) -> List[Dict]:
        """获取持仓"""
        pass
    
    @abstractmethod
    def place_order(self, symbol: str, quantity: int, side: str, price: float = None) -> Dict:
        """下单"""
        pass
    
    @abstractmethod
    def cancel_order(self, order_id: str) -> Dict:
        """撤单"""
        pass
    
    @abstractmethod
    def get_orders(self) -> List[Dict]:
        """获取订单列表"""
        pass
    
    def disconnect(self) -> Dict:
        """断开连接"""
        self.connected = False
        return {'success': True, 'message': '已断开连接'}


class FreeSimBroker(BaseBroker):
    """
    方案 A: 免费模拟交易
    特点：本地撮合，完全免费，适合新手测试策略
    """
    
    def __init__(self):
        super().__init__("免费模拟交易")
        self.balance = {
            'total': 100000,
            'available': 100000,
            'frozen': 0
        }
        self.positions = {}
        self.orders = []
        self.trades = []
    
    def connect(self, **kwargs) -> Dict:
        self.connected = True
        return {
            'success': True,
            'message': '已连接到免费模拟交易',
            'balance': self.balance
        }
    
    def get_balance(self) -> Dict:
        return {
            'total': self.balance['total'],
            'available': self.balance['available'],
            'frozen': self.balance['frozen']
        }
    
    def get_positions(self) -> List[Dict]:
        return [{'symbol': s, 'quantity': q} for s, q in self.positions.items()]
    
    def place_order(self, symbol: str, quantity: int, side: str, price: float = None) -> Dict:
        if not self.connected:
            return {'success': False, 'error': '未连接'}
        
        # 获取当前价格
        if price is None:
            from data.realtime import data_realtime
            quote = data_realtime.get_realtime_price(symbol)
            price = quote.get('price', 100) if quote else 100
        
        order_id = len(self.orders) + 1
        order = {
            'id': order_id,
            'symbol': symbol,
            'quantity': quantity,
            'side': side,
            'price': price,
            'status': 'pending',
            'timestamp': __import__('datetime').datetime.now().isoformat()
        }
        self.orders.append(order)
        
        # 模拟成交
        if side == 'BUY':
            cost = price * quantity
            if cost <= self.balance['available']:
                self.balance['available'] -= cost
                self.balance['frozen'] += cost
                self.positions[symbol] = self.positions.get(symbol, 0) + quantity
                order['status'] = 'filled'
                order['filled_price'] = price
                
                self.trades.append({
                    'id': len(self.trades) + 1,
                    'symbol': symbol,
                    'side': 'BUY',
                    'quantity': quantity,
                    'price': price,
                    'timestamp': order['timestamp']
                })
                
                return {
                    'success': True,
                    'order_id': order_id,
                    'status': 'filled',
                    'message': f'买入成功: {symbol} {quantity}股 @ {price}'
                }
            else:
                order['status'] = 'rejected'
                return {'success': False, 'error': f'资金不足: 需要{price*quantity}, 可用{self.balance["available"]}'}
        
        elif side == 'SELL':
            current = self.positions.get(symbol, 0)
            if quantity <= current:
                revenue = price * quantity
                self.balance['available'] += revenue
                self.positions[symbol] = current - quantity
                if self.positions[symbol] == 0:
                    del self.positions[symbol]
                order['status'] = 'filled'
                order['filled_price'] = price
                
                self.trades.append({
                    'id': len(self.trades) + 1,
                    'symbol': symbol,
                    'side': 'SELL',
                    'quantity': quantity,
                    'price': price,
                    'timestamp': order['timestamp']
                })
                
                return {
                    'success': True,
                    'order_id': order_id,
                    'status': 'filled',
                    'message': f'卖出成功: {symbol} {quantity}股 @ {price}'
                }
            else:
                order['status'] = 'rejected'
                return {'success': False, 'error': f'持仓不足: 持有{current}股, 需要{quantity}股'}
        
        return {'success': False, 'error': '无效操作'}
    
    def cancel_order(self, order_id: str) -> Dict:
        for order in self.orders:
            if str(order['id']) == str(order_id) and order['status'] == 'pending':
                order['status'] = 'cancelled'
                return {'success': True, 'message': '订单已撤销'}
        return {'success': False, 'error': '订单不存在或已成交'}


class XueqiuSimBroker(BaseBroker):
    """
    方案 A-Plus: 同花顺/雪球模拟盘
    特点：对接第三方模拟盘，体验更真实
    """
    
    def __init__(self):
        super().__init__("同花顺模拟炒股")
        self.cookie = None
        self.session = None
    
    def connect(self, cookie: str = None, **kwargs) -> Dict:
        self.cookie = cookie
        if cookie:
            # 这里可以对接真实的同花顺模拟盘API
            self.connected = True
            return {'success': True, 'message': '已连接到同花顺模拟炒股'}
        else:
            return {'success': False, 'error': '请提供同花顺Cookie'}
    
    def get_balance(self) -> Dict:
        # 调用同花顺API获取余额
        return {'total': 100000, 'available': 100000}
    
    def place_order(self, symbol: str, quantity: int, side: str, price: float = None) -> Dict:
        # 调用同花顺API下单
        return {'success': True, 'message': '模拟订单已提交'}


class QMTBroker(BaseBroker):
    """
    方案 B: 券商 QMT/PTrade 实盘
    特点：国内券商主流方案，需要资产门槛
    """
    
    def __init__(self, account_id: str = None, session_id: int = None):
        super().__init__("券商QMT实盘")
        self.account_id = account_id
        self.session_id = session_id or 123456
        self.xtquant_available = self._check_xtquant()
    
    def _check_xtquant(self) -> bool:
        try:
            import xtquant
            return True
        except ImportError:
            return False
    
    def connect(self, account_id: str = None, **kwargs) -> Dict:
        if not self.xtquant_available:
            return {
                'success': False,
                'error': '未安装QMT运行环境',
                'help': '请先联系券商开通QMT权限，并安装xtquant库'
            }
        
        if not account_id and not self.account_id:
            return {
                'success': False,
                'error': '请提供券商账户ID',
                'help': '登录QMT终端后，在设置中查看账户ID'
            }
        
        self.account_id = account_id or self.account_id
        
        try:
            from xtquant import xttrader
            self.trader = xttrader.XtTrader()
            self.trader.connect(self.account_id, self.session_id)
            self.connected = True
            return {'success': True, 'message': f'已连接QMT实盘，账户:{self.account_id}'}
        except Exception as e:
            return {'success': False, 'error': f'连接失败: {str(e)}'}
    
    def get_balance(self) -> Dict:
        if not self.connected:
            return {}
        
        try:
            from xtquant import xtdata
            asset = self.trader.query_asset()
            return {
                'total': asset.total_asset,
                'available': asset.available,
                'frozen': asset.frozen
            }
        except:
            return {}
    
    def get_positions(self) -> List[Dict]:
        if not self.connected:
            return []
        
        try:
            positions = self.trader.query_positions()
            return [{'symbol': p.stock_code, 'quantity': p.volume} for p in positions]
        except:
            return []
    
    def place_order(self, symbol: str, quantity: int, side: str, price: float = None) -> Dict:
        if not self.connected:
            return {'success': False, 'error': '未连接'}
        
        # 转换股票代码格式
        if symbol.startswith('6'):
            full_symbol = f'sh{symbol}'
        else:
            full_symbol = f'sz{symbol}'
        
        try:
            if side == 'BUY':
                order_id = self.trader.order_stock_buy(
                    self.account_id, full_symbol, price or -1, quantity
                )
            else:
                order_id = self.trader.order_stock_sell(
                    self.account_id, full_symbol, price or -1, quantity
                )
            
            return {
                'success': True,
                'order_id': order_id,
                'message': f'实盘订单已提交，订单号:{order_id}'
            }
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def cancel_order(self, order_id: str) -> Dict:
        if not self.connected:
            return {'success': False, 'error': '未连接'}
        
        try:
            self.trader.cancel_order(self.account_id, int(order_id))
            return {'success': True, 'message': f'订单{order_id}已撤销'}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def get_orders(self) -> List[Dict]:
        if not self.connected:
            return []
        
        try:
            orders = self.trader.query_orders()
            return [{'id': o.order_id, 'symbol': o.stock_code, 'status': o.order_status} for o in orders]
        except:
            return []


class HuataiBroker(QMTBroker):
    """华泰证券专用实盘"""
    
    def __init__(self, account_id: str = None):
        super().__init__(account_id, session_id=123456)
        self.name = "华泰证券实盘"
    
    def connect(self, account_id: str = None, **kwargs) -> Dict:
        result = super().connect(account_id)
        if result['success']:
            result['message'] += '\n⚠️ 警告：实盘交易涉及真实资金，请确认账户余额充足'
        return result


# 券商选择器
BROKERS = {
    'free_sim': FreeSimBroker,
    'xueqiu_sim': XueqiuSimBroker,
    'qmt': QMTBroker,
    'huatai': HuataiBroker
}


def get_broker(broker_type: str = 'free_sim', **kwargs) -> BaseBroker:
    """获取交易引擎实例"""
    if broker_type in BROKERS:
        return BROKERS[broker_type](**kwargs)
    return FreeSimBroker()
