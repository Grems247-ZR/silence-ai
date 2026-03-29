"""
交易引擎基类
所有交易引擎必须继承此类，确保接口统一
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Tuple
import pandas as pd
from datetime import datetime


class BaseBroker(ABC):
    """交易引擎基类"""
    
    def __init__(self, name: str):
        self.name = name
        self.connected = False
        self.last_update = None
    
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
        """获取持仓列表"""
        pass
    
    @abstractmethod
    def order(self, symbol: str, amount: int, side: str = 'buy', price: float = None) -> Dict:
        """
        下单
        - symbol: 股票代码
        - amount: 数量（股）
        - side: 'buy' 或 'sell'
        - price: 限价（可选，不填为市价）
        """
        pass
    
    def cancel_order(self, order_id: str) -> Dict:
        """撤单（可选实现）"""
        return {'success': False, 'message': '不支持撤单'}
    
    def get_orders(self) -> List[Dict]:
        """获取订单列表"""
        return []
    
    def get_trades(self) -> List[Dict]:
        """获取成交记录"""
        return []
    
    def disconnect(self) -> Dict:
        """断开连接"""
        self.connected = False
        return {'success': True, 'message': '已断开连接'}
    
    def _get_current_price(self, symbol: str) -> float:
        """获取当前价格（从全局快照）"""
        from data.global_snapshot import global_snapshot
        snapshot = global_snapshot.get_snapshot()
        if snapshot is not None:
            row = snapshot[snapshot['symbol'] == symbol]
            if not row.empty:
                return float(row['price'].iloc[0])
        return 0
