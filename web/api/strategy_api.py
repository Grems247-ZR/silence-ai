"""
策略管理 API
"""

from flask import Blueprint, request, jsonify
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from data.strategy_storage import strategy_storage

strategy_bp = Blueprint('strategy', __name__)


@strategy_bp.route('/api/strategies', methods=['GET'])
def list_strategies():
    """获取所有策略列表"""
    strategies = strategy_storage.list_strategies()
    return jsonify({
        'success': True,
        'strategies': strategies
    })


@strategy_bp.route('/api/strategies/<name>', methods=['GET'])
def get_strategy(name):
    """获取单个策略"""
    strategy = strategy_storage.load_strategy(name)
    if strategy:
        return jsonify({
            'success': True,
            'strategy': strategy
        })
    return jsonify({'success': False, 'error': '策略不存在'}), 404


@strategy_bp.route('/api/strategies', methods=['POST'])
def save_strategy():
    """保存策略"""
    data = request.json
    name = data.get('name')
    code = data.get('code')
    description = data.get('description', '')
    
    if not name or not code:
        return jsonify({'success': False, 'error': '缺少策略名称或代码'}), 400
    
    strategy = strategy_storage.save_strategy(name, code, description)
    return jsonify({
        'success': True,
        'strategy': strategy
    })


@strategy_bp.route('/api/strategies/<name>', methods=['PUT'])
def update_strategy(name):
    """更新策略"""
    data = request.json
    code = data.get('code')
    description = data.get('description')
    
    if not code:
        return jsonify({'success': False, 'error': '缺少策略代码'}), 400
    
    strategy = strategy_storage.update_strategy(name, code, description)
    if strategy:
        return jsonify({
            'success': True,
            'strategy': strategy
        })
    return jsonify({'success': False, 'error': '策略不存在'}), 404


@strategy_bp.route('/api/strategies/<name>', methods=['DELETE'])
def delete_strategy(name):
    """删除策略"""
    success = strategy_storage.delete_strategy(name)
    if success:
        return jsonify({'success': True})
    return jsonify({'success': False, 'error': '策略不存在'}), 404
