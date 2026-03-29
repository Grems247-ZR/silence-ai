"""
方案 B: 券商 QMT 实盘 (需资产门槛)
对接迅投 QMT 极速交易终端
"""

import os
from typing import Dict, List, Optional
from datetime import datetime

from .base_broker import BaseBroker


class QMTBroker(BaseBroker):
    """
    券商 QMT 实盘引擎
    - 需要券商开户
    - 需要日均资产 ≥ 50万
    - 需要安装 xtquant 库
    """
    
    def __init__(self, account_id: str = None, qmt_path: str = None):
        super().__init__("券商QMT实盘")
        self.account_id = account_id
        self.qmt_path = qmt_path
        self.xtquant_available = False
        self.trader = None
        self._check_xtquant()
    
    def _check_xtquant(self):
        """检查 QMT 环境"""
        try:
            # 尝试导入 xtquant
            import xtquant
            from xtquant import xttrader, xtconstant
            self.xtquant_available = True
            print("✅ QMT 环境检测成功")
        except ImportError:
            print("⚠️ 未安装 xtquant，QMT 实盘模式不可用")
            print("   请从券商获取 QMT 安装包后，在 QMT 终端目录下运行:")
            print("   pip install xtquant")
    
    def connect(self, account_id: str = None, qmt_path: str = None, **kwargs) -> Dict:
        """连接 QMT 实盘"""
        if not self.xtquant_available:
            return {
                'success': False,
                'error': 'QMT环境未安装',
                'help': '请联系券商开通QMT权限，并安装xtquant库',
                'guide': 'https://support.qmt.com/install'
            }
        
        self.account_id = account_id or self.account_id
        if not self.account_id:
            return {
                'success': False,
                'error': '请提供券商账户ID',
                'help': '登录QMT终端后，在设置中查看账户ID'
            }
        
        try:
            from xtquant import xttrader
            
            # 初始化交易连接
            self.trader = xttrader.XtTrader()
            # 注意：实际连接参数需根据券商提供的文档配置
            self.trader.connect(self.account_id)
            
            self.connected = True
            self.last_update = datetime.now()
            
            return {
                'success': True,
                'message': f'已连接QMT实盘，账户: {self.account_id}',
                'warning': '⚠️ 实盘交易涉及真实资金，请确认账户余额充足'
            }
        except Exception as e:
            return {
                'success': False,
                'error': f'连接失败: {str(e)}',
                'help': '请检查QMT终端是否已启动，账户ID是否正确'
            }
    
    def get_balance(self) -> Dict:
        """获取实盘账户余额"""
        if not self.connected or not self.trader:
            return {}
        
        try:
            # 调用 QMT API 获取资产
            asset = self.trader.query_asset()
            return {
                'total': asset.total_asset,
                'cash': asset.available,
                'available': asset.available,
                'frozen': asset.frozen
            }
        except Exception as e:
            print(f"获取余额失败: {e}")
            return {}
    
    def get_positions(self) -> List[Dict]:
        """获取实盘持仓"""
        if not self.connected or not self.trader:
            return []
        
        try:
            positions = self.trader.query_positions()
            return [{
                'symbol': p.stock_code,
                'quantity': p.volume,
                'avg_price': p.avg_price,
                'current_price': p.last_price,
                'value': p.market_value
            } for p in positions]
        except Exception as e:
            print(f"获取持仓失败: {e}")
            return []
    
    def order(self, symbol: str, amount: int, side: str = 'buy', price: float = None) -> Dict:
        """实盘下单"""
        if not self.connected or not self.trader:
            return {'success': False, 'error': '未连接', 'message': '请先连接实盘'}
        
        # 转换股票代码格式
        if symbol.startswith('6'):
            full_symbol = f'sh{symbol}'
        else:
            full_symbol = f'sz{symbol}'
        
        try:
            from xtquant import xtconstant
            
            if side == 'buy':
                # 市价单用 -1
                order_price = price if price else -1
                order_id = self.trader.order_stock_buy(
                    self.account_id, full_symbol, order_price, amount
                )
            else:
                order_price = price if price else -1
                order_id = self.trader.order_stock_sell(
                    self.account_id, full_symbol, order_price, amount
                )
            
            return {
                'success': True,
                'order_id': order_id,
                'message': f'实盘订单已提交，订单号: {order_id}',
                'warning': '请登录QMT终端确认订单状态'
            }
        except Exception as e:
            return {'success': False, 'error': str(e), 'message': f'下单失败: {str(e)}'}
    
    def cancel_order(self, order_id: str) -> Dict:
        """撤单"""
        if not self.connected or not self.trader:
            return {'success': False, 'error': '未连接'}
        
        try:
            self.trader.cancel_order(self.account_id, int(order_id))
            return {'success': True, 'message': f'订单{order_id}已撤销'}
        except Exception as e:
            return {'success': False, 'error': str(e)}


class HuataiBroker(QMTBroker):
    """华泰证券专用实盘"""
    
    def __init__(self, account_id: str = None):
        super().__init__(account_id)
        self.name = "华泰证券实盘"
    
    def connect(self, account_id: str = None, **kwargs) -> Dict:
        result = super().connect(account_id)
        if result.get('success'):
            result['message'] += '\n⚠️ 华泰证券实盘交易，请确保已开通QMT权限'
        return result
