"""
增强回测报告 API
"""

from flask import Blueprint, request, jsonify
import sys
from pathlib import Path
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from quant.enhanced_report import enhanced_report
from quant.strategy_library import get_strategy
from data.history_manager import history_manager

report_bp = Blueprint('report', __name__)


@report_bp.route('/api/report/enhanced', methods=['POST'])
def generate_enhanced_report():
    """生成增强回测报告"""
    data = request.json
    symbol = data.get('symbol', '600519')
    strategy_name = data.get('strategy', 'MA')
    start_date = data.get('start_date', (datetime.now() - timedelta(days=730)).strftime('%Y-%m-%d'))
    end_date = data.get('end_date', datetime.now().strftime('%Y-%m-%d'))
    
    # 获取历史数据
    df = history_manager.get_kline(symbol, start_date, end_date)
    if df is None or df.empty:
        return jsonify({'error': '获取数据失败'}), 400
    
    # 运行回测获取交易记录和权益曲线
    strategy = get_strategy(strategy_name)
    if not strategy:
        return jsonify({'error': '策略不存在'}), 400
    
    # 模拟回测
    capital = 100000
    position = 0
    trades = []
    equity_curve = [capital]
    daily_returns = []
    dates = []
    
    for i in range(20, len(df)):
        current_data = df.iloc[:i+1]
        current_price = current_data['close'].iloc[-1]
        date = current_data['date'].iloc[-1]
        dates.append(str(date))
        
        try:
            signal = strategy.generate_signal(current_data)
            
            if signal and signal.get('action') == 'BUY' and capital > 0:
                quantity = signal.get('quantity', 100)
                cost = current_price * quantity
                if cost <= capital:
                    capital -= cost
                    position += quantity
                    trades.append({
                        'date': str(date),
                        'type': 'BUY',
                        'price': current_price,
                        'quantity': quantity,
                        'cost': cost,
                        'profit': 0
                    })
            
            elif signal and signal.get('action') == 'SELL' and position > 0:
                revenue = current_price * position
                capital += revenue
                profit = revenue - (trades[-1].get('cost', 0) if trades else 0)
                trades.append({
                    'date': str(date),
                    'type': 'SELL',
                    'price': current_price,
                    'quantity': position,
                    'revenue': revenue,
                    'profit': profit
                })
                position = 0
                
        except Exception as e:
            continue
        
        total_value = capital + position * current_price
        equity_curve.append(total_value)
        
        if len(equity_curve) > 1:
            daily_return = (equity_curve[-1] - equity_curve[-2]) / equity_curve[-2]
            daily_returns.append(daily_return)
    
    # 生成增强报告
    report = enhanced_report.generate_report(
        symbol, trades, equity_curve, dates, daily_returns
    )
    
    return jsonify(report)
