"""
市场数据 API - 真实全市场数据
"""

from flask import Blueprint, request, jsonify
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from data.market_data import market_data

market_bp = Blueprint('market', __name__)


@market_bp.route('/api/stock/intelligent', methods=['GET'])
def intelligent():
    """智能推荐 - 全市场实时扫描"""
    min_score = request.args.get('min_score', 60, type=int)
    top_n = request.args.get('top_n', 20, type=int)
    
    recommendations = market_data.screen_stocks(min_score, top_n)
    
    return jsonify({
        'success': True,
        'count': len(recommendations),
        'recommendations': recommendations,
        'last_update': market_data.last_update
    })


@market_bp.route('/api/stock/realtime/<symbol>', methods=['GET'])
def realtime(symbol):
    """实时行情"""
    stock = market_data.get_realtime_price(symbol)
    if stock:
        return jsonify(stock)
    return jsonify({'error': '未找到'}), 404


@market_bp.route('/api/stock/search', methods=['GET'])
def search():
    """搜索股票"""
    keyword = request.args.get('q', '')
    df = market_data.fetch_all_stocks()
    if df is None or df.empty:
        return jsonify([])
    
    keyword_lower = keyword.lower()
    results = []
    for _, row in df.iterrows():
        if keyword_lower in str(row['symbol']).lower() or keyword_lower in str(row['name']).lower():
            results.append({
                'symbol': row['symbol'],
                'name': row['name'],
                'price': row['price']
            })
            if len(results) >= 20:
                break
    
    return jsonify(results)
