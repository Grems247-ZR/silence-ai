"""
股票加载状态 API
"""

from flask import Blueprint, jsonify
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from data.market_stocks import market_stocks

status_bp = Blueprint('status', __name__)


@status_bp.route('/api/stocks/status', methods=['GET'])
def get_stock_status():
    """获取股票加载状态"""
    stats = market_stocks.get_market_stats()
    return jsonify({
        'is_loading': market_stocks.is_loading,
        'total': len(market_stocks.stocks),
        'stats': stats,
        'message': '正在加载中...' if market_stocks.is_loading else '加载完成'
    })
