"""
实盘交易 API - 分级交易引擎
"""

from flask import Blueprint, request, jsonify
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from trading.broker_manager import broker_manager
from trading.security import credential_storage

live_bp = Blueprint('live', __name__)


@live_bp.route('/api/live/brokers', methods=['GET'])
def list_brokers():
    """列出所有可用的交易引擎"""
    brokers = broker_manager.get_available_brokers()
    return jsonify({'success': True, 'brokers': brokers})


@live_bp.route('/api/live/status', methods=['GET'])
def get_status():
    """获取当前连接状态"""
    if broker_manager.broker:
        return jsonify({
            'success': True,
            'connected': True,
            'broker_type': broker_manager.broker_type,
            'broker_name': broker_manager.broker.name,
            'balance': broker_manager.get_balance()
        })
    return jsonify({
        'success': True,
        'connected': False,
        'message': '未连接交易引擎'
    })


@live_bp.route('/api/live/connect', methods=['POST'])
def connect():
    """连接交易引擎"""
    data = request.json
    broker_type = data.get('broker_type', 'mock')
    config = data.get('config', {})
    
    # 如果是模拟盘，直接连接
    if broker_type == 'mock':
        result = broker_manager.connect('mock')
        return jsonify(result)
    
    # 实盘需要二次确认
    confirm = data.get('confirm', False)
    if not confirm:
        broker_info = next((b for b in broker_manager.get_available_brokers() if b['id'] == broker_type), {})
        return jsonify({
            'need_confirm': True,
            'message': f'⚠️ 确认连接{broker_info.get("name", broker_type)}实盘？',
            'warning': '实盘交易涉及真实资金，请确保已开通券商权限',
            'asset_threshold': broker_info.get('asset_threshold', 500000)
        })
    
    result = broker_manager.connect(broker_type, config)
    return jsonify(result)


@live_bp.route('/api/live/disconnect', methods=['POST'])
def disconnect():
    """断开连接"""
    result = broker_manager.disconnect()
    return jsonify(result)


@live_bp.route('/api/live/account', methods=['GET'])
def get_account():
    """获取账户信息"""
    if not broker_manager.broker:
        return jsonify({'error': '未连接交易引擎'}), 400
    
    balance = broker_manager.get_balance()
    positions = broker_manager.get_positions()
    
    return jsonify({
        'success': True,
        'broker': broker_manager.broker.name,
        'broker_type': broker_manager.broker_type,
        'balance': balance,
        'positions': positions
    })


@live_bp.route('/api/live/order', methods=['POST'])
def place_order():
    """下单"""
    if not broker_manager.broker:
        return jsonify({'error': '未连接交易引擎'}), 400
    
    data = request.json
    symbol = data.get('symbol')
    amount = data.get('quantity', data.get('amount'))
    side = data.get('action', data.get('side', 'buy')).lower()
    price = data.get('price')
    
    if not symbol or not amount:
        return jsonify({'error': '缺少必要参数'}), 400
    
    # 实盘二次确认
    if broker_manager.broker_type != 'mock':
        confirm = data.get('confirm', False)
        if not confirm:
            return jsonify({
                'need_confirm': True,
                'message': f'⚠️ 确认在{broker_manager.broker.name}执行{side.upper()} {symbol} {amount}股？',
                'order_preview': {'symbol': symbol, 'amount': amount, 'side': side, 'price': price}
            })
    
    result = broker_manager.order(symbol, amount, side, price)
    return jsonify(result)


@live_bp.route('/api/live/trades', methods=['GET'])
def get_trades():
    """获取交易记录"""
    if not broker_manager.broker:
        return jsonify({'error': '未连接交易引擎'}), 400
    
    limit = request.args.get('limit', 50, type=int)
    trades = broker_manager.get_trades(limit)
    return jsonify({'success': True, 'trades': trades})


@live_bp.route('/api/live/reset', methods=['POST'])
def reset_mock():
    """重置模拟盘账户"""
    if broker_manager.broker_type != 'mock':
        return jsonify({'error': '仅支持模拟盘重置'}), 400
    
    result = broker_manager.reset_mock()
    return jsonify(result)


@live_bp.route('/api/live/saved-config', methods=['GET'])
def get_saved_config():
    """获取已保存的配置"""
    broker_type = request.args.get('broker_type')
    if not broker_type:
        return jsonify({'error': '缺少broker_type'}), 400
    
    config = credential_storage.load_broker_config(broker_type)
    return jsonify({'success': True, 'config': config})
