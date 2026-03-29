"""
全市场数据 API - 使用新的 DataSourceManager
"""

from flask import Blueprint, request, jsonify
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from data.data_source_manager import dsm

market_bp = Blueprint('market', __name__)


@market_bp.route('/api/market/screen', methods=['GET'])
def screen_stocks():
    """全市场智能选股"""
    min_pct = request.args.get('min_pct', -5, type=float)
    max_pct = request.args.get('max_pct', 10, type=float)
    min_amount = request.args.get('min_amount', 1e8, type=float)
    top_n = request.args.get('top_n', 50, type=int)
    
    # 获取全市场行情并筛选
    results = dsm.screen_stocks(min_pct, max_pct, min_amount, top_n)
    
    # 添加评分和理由
    for stock in results:
        pct = stock.get('pct_chg', 0)
        amount = stock.get('amount', 0)
        
        # 计算评分
        score = 50
        if pct > 5:
            score += 25
        elif pct > 2:
            score += 20
        elif pct > 0:
            score += 15
        
        amount_yi = amount / 100000000
        if amount_yi > 10:
            score += 25
        elif amount_yi > 5:
            score += 20
        elif amount_yi > 1:
            score += 10
        
        stock['score'] = min(100, score)
        
        # 评级
        if score >= 85:
            stock['rating'] = "强烈推荐"
        elif score >= 75:
            stock['rating'] = "推荐"
        elif score >= 65:
            stock['rating'] = "关注"
        else:
            stock['rating'] = "中性"
        
        # 理由
        reasons = []
        if pct > 3:
            reasons.append(f"上涨{pct:.1f}%")
        if amount_yi > 5:
            reasons.append(f"成交额{amount_yi:.0f}亿")
        stock['reason'] = "；".join(reasons) if reasons else "技术形态良好"
    
    return jsonify({
        'success': True,
        'count': len(results),
        'recommendations': results,
        'last_update': None
    })


@market_bp.route('/api/market/search', methods=['GET'])
def search_stocks():
    """搜索股票"""
    keyword = request.args.get('q', '')
    if not keyword:
        return jsonify([])
    
    results = dsm.search_stocks(keyword)
    return jsonify(results)


@market_bp.route('/api/market/stock/<symbol>', methods=['GET'])
def get_stock(symbol):
    """获取单只股票信息"""
    name = dsm.get_stock_name(symbol)
    kline = dsm.get_kline(symbol, "d", 1)
    
    if kline:
        latest = kline[-1]
        return jsonify({
            'symbol': symbol,
            'name': name,
            'price': latest.get('close', 0),
            'change': latest.get('pct_chg', 0),
            'volume': latest.get('volume', 0),
            'amount': latest.get('amount', 0)
        })
    
    return jsonify({'symbol': symbol, 'name': name, 'price': 0})


@market_bp.route('/api/market/kline/<symbol>', methods=['GET'])
def get_kline(symbol):
    """获取K线数据"""
    period = request.args.get('period', 'd')
    count = request.args.get('count', 300, type=int)
    
    kline = dsm.get_kline(symbol, period, count)
    return jsonify({
        'success': True,
        'symbol': symbol,
        'data': kline
    })


@market_bp.route('/api/market/stats', methods=['GET'])
def get_stats():
    """获取市场统计"""
    stocks = dsm.get_all_stocks()
    return jsonify({
        'total_stocks': len(stocks),
        'last_update': None
    })


# 兼容旧API
@market_bp.route('/api/stock/intelligent', methods=['GET'])
def intelligent_compat():
    return screen_stocks()


@market_bp.route('/api/stock/search', methods=['GET'])
def search_compat():
    return search_stocks()


@market_bp.route('/api/stock/realtime/<symbol>', methods=['GET'])
def realtime_compat(symbol):
    return get_stock(symbol)


@market_bp.route('/api/stock/history', methods=['GET'])
def history_compat():
    """兼容K线API"""
    symbol = request.args.get('symbol')
    if not symbol:
        return jsonify({'error': '缺少symbol'}), 400
    return get_kline(symbol)
