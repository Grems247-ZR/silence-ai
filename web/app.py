"""
Silence AI - 量化交易平台
"""

from flask import Flask, render_template, jsonify, request, send_from_directory
from flask_cors import CORS
import sys
from pathlib import Path
from datetime import datetime, timedelta
import os

sys.path.append(str(Path(__file__).parent.parent))

from data.realtime import data_historical
from data.market_data import market_data
from trading.broker import broker
from config.settings import WEB_CONFIG, STOCK_POOL

app = Flask(__name__, static_folder='static', template_folder='templates')
CORS(app)

# 后台数据更新线程
from data.global_snapshot import global_snapshot
global_snapshot.start_background_update()


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/kline/<symbol>')
def kline_page(symbol):
    return render_template('kline.html', symbol=symbol)


@app.route('/stock/<symbol>')
def stock_detail(symbol):
    return render_template('stock_detail.html', symbol=symbol)


@app.route('/live-guide')
def live_guide():
    return render_template('live_guide.html')


@app.route('/api/stock/list')
def get_stock_list():
    return jsonify(STOCK_POOL)


@app.route('/api/stock/intelligent', methods=['GET'])
def intelligent():
    """智能推荐"""
    recommendations = market_data.screen_stocks()
    return jsonify({
        'success': True,
        'recommendations': recommendations
    })


@app.route('/api/stock/history', methods=['GET'])
def history():
    symbol = request.args.get('symbol')
    if not symbol:
        return jsonify({'error': '缺少symbol'}), 400
    
    end = request.args.get('end', datetime.now().strftime('%Y%m%d'))
    start = request.args.get('start', (datetime.now() - timedelta(days=365)).strftime('%Y%m%d'))
    
    df = data_historical.get_daily_data(symbol, start, end)
    
    if df is not None and len(df) > 0:
        kline_data = []
        for _, row in df.iterrows():
            kline_data.append({
                'date': row['date'],
                'open': float(row['open']),
                'high': float(row['high']),
                'low': float(row['low']),
                'close': float(row['close']),
                'volume': int(row['volume'])
            })
        return jsonify({'success': True, 'data': kline_data})
    
    return jsonify({'error': '获取失败'}), 400


@app.route('/api/stock/realtime/<symbol>', methods=['GET'])
def realtime(symbol):
    stock = market_data.get_realtime_price(symbol)
    if stock:
        return jsonify(stock)
    return jsonify({'error': '未找到'}), 404


@app.route('/api/stock/search', methods=['GET'])
def search():
    keyword = request.args.get('q', '')
    results = market_data.search_stocks(keyword)
    return jsonify(results)


@app.route('/api/account')
def account():
    return jsonify(broker.get_account())


@app.route('/api/trade', methods=['POST'])
def trade():
    data = request.json
    order = {
        'action': data.get('action'),
        'symbol': data.get('symbol'),
        'quantity': data.get('quantity'),
        'price': data.get('price')
    }
    result = broker.place_order(order)
    return jsonify(result)


# 量化API
from web.api.quant_api import quant_bp
app.register_blueprint(quant_bp)

# 策略API
from web.api.strategy_api import strategy_bp
app.register_blueprint(strategy_bp)

# 对比API
from web.api.compare_api import compare_bp
app.register_blueprint(compare_bp)

# 组合API
from web.api.portfolio_api import portfolio_bp
app.register_blueprint(portfolio_bp)


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 3000))
    print("=" * 60)
    print("Silence AI 量化交易平台启动")
    print("=" * 60)
    print(f"访问地址: http://0.0.0.0:{port}")
    print("=" * 60)
    
    app.run(
        host='0.0.0.0',
        port=port,
        debug=False
    )
