"""
策略对比 API
"""

from flask import Blueprint, request, jsonify
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from quant.strategy_comparator import strategy_comparator
from quant.strategy_library import get_strategy

compare_bp = Blueprint('compare', __name__)


@compare_bp.route('/api/compare/strategies', methods=['POST'])
def compare_strategies():
    """对比多个策略"""
    data = request.json
    symbol = data.get('symbol', '600519')
    strategies_list = data.get('strategies', ['MA', 'RSI'])
    
    # 构建策略列表
    strategies = []
    for name in strategies_list:
        strategy = get_strategy(name)
        if strategy:
            strategies.append({
                'name': name,
                'strategy': strategy
            })
    
    if not strategies:
        return jsonify({'error': '没有有效的策略'}), 400
    
    # 运行对比
    result = strategy_comparator.compare_strategies(symbol, strategies)
    
    return jsonify(result)


@compare_bp.route('/api/compare/rank', methods=['GET'])
def get_strategy_rank():
    """获取策略排名"""
    # 预定义策略列表
    strategy_names = ['MA', 'RSI']
    
    result = strategy_comparator.compare_strategies('600519', 
        [{'name': n, 'strategy': get_strategy(n)} for n in strategy_names if get_strategy(n)])
    
    if result.get('success'):
        return jsonify({
            'success': True,
            'ranking': result['comparison']['ranking']
        })
    
    return jsonify({'success': False, 'error': '获取排名失败'}), 400
