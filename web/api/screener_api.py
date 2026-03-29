"""
选股器 API
"""

from flask import Blueprint, request, jsonify
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from data.screener import market_screener
from data.market_stocks import market_stocks

screener_bp = Blueprint('screener', __name__)


@screener_bp.route('/api/screener/run', methods=['GET', 'POST'])
def run_screener():
    """运行全市场选股"""
    force = request.args.get('force', 'false').lower() == 'true'
    
    # 获取全市场股票
    all_stocks = market_stocks.get_all_stocks()
    
    # 运行选股
    results = market_screener.screen_all_stocks(all_stocks, force)
    
    return jsonify({
        'success': True,
        'count': len(results),
        'results': results,
        'stats': market_screener.get_statistics()
    })


@screener_bp.route('/api/screener/style/<style>', methods=['GET'])
def get_by_style(style):
    """按投资风格获取推荐"""
    results = market_screener.get_stocks_by_style(style)
    
    return jsonify({
        'success': True,
        'style': style,
        'count': len(results),
        'results': results
    })


@screener_bp.route('/api/screener/stats', methods=['GET'])
def get_stats():
    """获取选股统计"""
    stats = market_screener.get_statistics()
    return jsonify(stats)


@screener_bp.route('/api/screener/conditions', methods=['GET'])
def get_conditions():
    """获取选股条件"""
    return jsonify(market_screener.conditions)
