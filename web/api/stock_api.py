"""
股票数据 API
"""

from flask import Blueprint, request, jsonify
import sys
from pathlib import Path
from datetime import datetime, timedelta

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from data.realtime import data_realtime, data_historical
from data.screener import market_screener

stock_bp = Blueprint('stock_api', __name__)


@stock_bp.route('/api/stock/intelligent', methods=['GET'])
def get_intelligent():
    """智能推荐 - 全市场选股"""
    force = request.args.get('force', 'false').lower() == 'true'
    
    # 运行全市场选股
    market_screener.screen_all_stocks(force)
    
    # 获取推荐
    recommendations = market_screener.get_recommendations(limit=30)
    
    return jsonify({
        'success': True,
        'count': len(recommendations),
        'recommendations': recommendations,
        'last_update': market_screener.last_update
    })


@stock_bp.route('/api/stock/history', methods=['GET'])
def get_history():
    """获取历史K线"""
    symbol = request.args.get('symbol')
    start = request.args.get('start')
    end = request.args.get('end')
    
    if not symbol:
        return jsonify({'error': '缺少股票代码'}), 400
    
    if not end:
        end = datetime.now().strftime('%Y%m%d')
    if not start:
        start = (datetime.now() - timedelta(days=365)).strftime('%Y%m%d')
    
    df = data_historical.get_daily_data(symbol, start, end)
    
    if df is not None and len(df) > 0:
        kline_data = []
        for _, row in df.iterrows():
            kline_data.append({
                'date': str(row['日期'])[:10],
                'open': float(row['开盘']),
                'high': float(row['最高']),
                'low': float(row['最低']),
                'close': float(row['收盘']),
                'volume': int(row['成交量'])
            })
        return jsonify({
            'success': True,
            'symbol': symbol,
            'data': kline_data
        })
    
    return jsonify({'error': '获取数据失败'}), 400


@stock_bp.route('/api/stock/search', methods=['GET'])
def search_stocks():
    """搜索股票"""
    keyword = request.args.get('q', '')
    if not keyword:
        return jsonify({})
    
    results = data_realtime.search_stocks(keyword)
    return jsonify(results)


@stock_bp.route('/api/stock/realtime/<symbol>', methods=['GET'])
def get_realtime(symbol):
    """获取实时行情"""
    data = data_realtime.get_realtime_price(symbol)
    if data:
        return jsonify(data)
    return jsonify({'error': '获取失败'}), 404


@stock_bp.route('/api/stock/quotes', methods=['GET'])
def get_quotes():
    """获取热门股票行情"""
    limit = request.args.get('limit', 20, type=int)
    quotes = data_realtime.get_all_realtime(limit)
    return jsonify(quotes)
