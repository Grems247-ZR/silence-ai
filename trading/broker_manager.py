"""
交易管理器 - 统一入口
用户只需选择引擎类型，无需关心底层实现
"""

from typing import Dict, Optional
from .engines.mock_broker import MockBroker
from .engines.qmt_broker import QMTBroker, HuataiBroker
from .security import credential_storage


class BrokerManager:
    """交易管理器"""
    
    def __init__(self):
        self._broker = None
        self._broker_type = None
    
    @property
    def broker(self):
        return self._broker
    
    @property
    def broker_type(self):
        return self._broker_type
    
    def get_available_brokers(self) -> list:
        """获取可用的交易引擎列表"""
        return [
            {
                'id': 'mock',
                'name': '内部模拟盘',
                'description': '完全免费，使用真实行情价格模拟撮合',
                'requires_config': False,
                'requires_asset': False,
                'risk_level': 'low',
                'recommended': '新手测试策略'
            },
            {
                'id': 'qmt',
                'name': '券商QMT实盘',
                'description': '对接迅投QMT极速交易终端，需券商开户',
                'requires_config': True,
                'requires_asset': True,
                'asset_threshold': 500000,
                'risk_level': 'high',
                'recommended': '专业投资者'
            },
            {
                'id': 'huatai',
                'name': '华泰证券实盘',
                'description': '华泰证券官方QMT接口',
                'requires_config': True,
                'requires_asset': True,
                'asset_threshold': 500000,
                'risk_level': 'high',
                'recommended': '华泰客户'
            }
        ]
    
    def connect(self, broker_type: str, config: dict = None) -> Dict:
        """连接交易引擎"""
        # 断开现有连接
        if self._broker:
            self._broker.disconnect()
        
        # 创建对应引擎
        if broker_type == 'mock':
            self._broker = MockBroker(initial_cash=100000)
        elif broker_type == 'qmt':
            account_id = config.get('account_id') if config else None
            self._broker = QMTBroker(account_id=account_id)
        elif broker_type == 'huatai':
            account_id = config.get('account_id') if config else None
            self._broker = HuataiBroker(account_id=account_id)
        else:
            return {'success': False, 'error': f'不支持的引擎类型: {broker_type}'}
        
        # 连接
        result = self._broker.connect(**(config or {}))
        
        if result.get('success'):
            self._broker_type = broker_type
            # 保存配置
            if config and broker_type != 'mock':
                credential_storage.save_broker_config(broker_type, config)
        
        return result
    
    def disconnect(self) -> Dict:
        """断开连接"""
        if self._broker:
            result = self._broker.disconnect()
            self._broker = None
            self._broker_type = None
            return result
        return {'success': True, 'message': '已断开连接'}
    
    def get_balance(self) -> Dict:
        """获取账户余额"""
        if not self._broker:
            return {'error': '未连接交易引擎'}
        return self._broker.get_balance()
    
    def get_positions(self) -> list:
        """获取持仓"""
        if not self._broker:
            return []
        return self._broker.get_positions()
    
    def order(self, symbol: str, amount: int, side: str = 'buy', price: float = None) -> Dict:
        """下单"""
        if not self._broker:
            return {'success': False, 'error': '未连接交易引擎'}
        return self._broker.order(symbol, amount, side, price)
    
    def get_trades(self, limit: int = 50) -> list:
        """获取交易记录"""
        if not self._broker:
            return []
        return self._broker.get_trades(limit)
    
    def reset_mock(self) -> Dict:
        """重置模拟盘账户"""
        if self._broker_type == 'mock' and self._broker:
            return self._broker.reset()
        return {'success': False, 'error': '仅支持模拟盘'}


# 全局实例
broker_manager = BrokerManager()
