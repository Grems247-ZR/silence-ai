"""
风险控制 API
"""

from flask import Blueprint, request, jsonify
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from quant.risk_controller import risk_controller, position_sizer

risk_bp = Blueprint('risk', __name__)


@risk_bp.route('/api/risk/config', methods=['GET'])
def get_risk_config():
    """获取风控配置"""
    return jsonify({
        'success': True,
        'config': risk_controller.get_config()
    })


@risk_bp.route('/api/risk/config', methods=['POST'])
def update_risk_config():
    """更新风控配置"""
    data = request.json
    risk_controller.update_config(data)
    return jsonify({
        'success': True,
        'config': risk_controller.get_config()
    })


@risk_bp.route('/api/risk/status', methods=['GET'])
def get_risk_status():
    """获取风险状态"""
    from trading.broker import broker
    portfolio = broker.get_account()
    status = risk_controller.get_risk_status(portfolio)
    return jsonify({
        'success': True,
        'status': status
    })


@risk_bp.route('/api/risk/check-order', methods=['POST'])
def check_order():
    """检查订单风险"""
    data = request.json
    order = data.get('order', {})
    
    from trading.broker import broker
    portfolio = broker.get_account()
    
    result = risk_controller.check_order(order, portfolio)
    return jsonify(result)


@risk_bp.route('/api/risk/position-size', methods=['POST'])
def calculate_position():
    """计算建议仓位"""
    data = request.json
    symbol = data.get('symbol')
    price = data.get('price', 100)
    method = data.get('method', 'kelly')
    win_rate = data.get('win_rate', 0.55)
    win_loss_ratio = data.get('win_loss_ratio', 2)
    
    from trading.broker import broker
    portfolio = broker.get_account()
    capital = portfolio.get('cash', 100000)
    
    if method == 'fixed':
        fraction = data.get('fraction', 0.1)
        quantity = position_sizer.fixed_fraction(capital, fraction, price)
    elif method == 'kelly':
        quantity = position_sizer.kelly(win_rate, win_loss_ratio, capital, price)
    elif method == 'volatility':
        volatility = data.get('volatility', 0.2)
        quantity = position_sizer.volatility_based(capital, volatility, 0.2, price)
    else:
        # 使用风险控制器的建议
        quantity = risk_controller.calculate_position_size(symbol, price, portfolio, win_rate)
    
    return jsonify({
        'success': True,
        'method': method,
        'suggested_quantity': quantity,
        'estimated_cost': round(price * quantity, 2)
    })


@risk_bp.route('/api/risk/stop-loss', methods=['POST'])
def check_stop_loss():
    """检查止损止盈"""
    data = request.json
    symbol = data.get('symbol')
    current_price = data.get('current_price', 0)
    entry_price = data.get('entry_price', 0)
    
    result = risk_controller.check_stop_loss(symbol, current_price, entry_price)
    
    # 添加价格信息
    result['stop_loss_price'] = risk_controller.get_stop_loss_price(entry_price) if entry_price > 0 else 0
    result['take_profit_price'] = risk_controller.get_take_profit_price(entry_price) if entry_price > 0 else 0
    
    return jsonify(result)


@risk_bp.route('/api/risk/reset-daily', methods=['POST'])
def reset_daily():
    """重置每日风控"""
    risk_controller.reset_daily()
    return jsonify({'success': True, 'message': '每日风控已重置'})
