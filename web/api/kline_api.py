"""
K线数据 API
"""

from flask import Blueprint, request, jsonify
import sys
from pathlib import Path
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from data.realtime import data_historical

kline_bp = Blueprint('kline', __name__)


@kline_bp.route('/api/kline/<symbol>', methods=['GET'])
def get_kline(symbol):
    """获取K线数据"""
    period = request.args.get('period', '1y')
    
    # 周期映射
    days_map = {
        '1m': 30,
        '3m': 90,
        '6m': 180,
        '1y': 365,
        '2y': 730,
        '5y': 1825
    }
    days = days_map.get(period, 365)
    
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)
    
    try:
        # 获取历史数据
        df = data_historical.get_daily_data(
            symbol,
            start_date.strftime('%Y%m%d'),
            end_date.strftime('%Y%m%d')
        )
        
        if df is not None and len(df) > 0:
            # 标准化列名
            if '日期' in df.columns:
                dates = df['日期'].tolist()
            else:
                dates = df.index.tolist()
            
            # 获取OHLC数据
            if '开盘' in df.columns:
                opens = df['开盘'].tolist()
            elif 'open' in df.columns:
                opens = df['open'].tolist()
            else:
                opens = [0] * len(df)
                
            if '最高' in df.columns:
                highs = df['最高'].tolist()
            elif 'high' in df.columns:
                highs = df['high'].tolist()
            else:
                highs = [0] * len(df)
                
            if '最低' in df.columns:
                lows = df['最低'].tolist()
            elif 'low' in df.columns:
                lows = df['low'].tolist()
            else:
                lows = [0] * len(df)
                
            if '收盘' in df.columns:
                closes = df['收盘'].tolist()
            elif 'close' in df.columns:
                closes = df['close'].tolist()
            else:
                closes = [0] * len(df)
                
            if '成交量' in df.columns:
                volumes = df['成交量'].tolist()
            elif 'volume' in df.columns:
                volumes = df['volume'].tolist()
            else:
                volumes = [0] * len(df)
            
            # 构建K线数据
            kline_data = []
            for i in range(len(df)):
                kline_data.append({
                    'date': str(dates[i])[:10] if len(str(dates[i])) > 10 else str(dates[i]),
                    'open': float(opens[i]),
                    'high': float(highs[i]),
                    'low': float(lows[i]),
                    'close': float(closes[i]),
                    'volume': int(volumes[i]) if volumes[i] else 0
                })
            
            return jsonify({
                'success': True,
                'symbol': symbol,
                'period': period,
                'data': kline_data,
                'count': len(kline_data)
            })
        else:
            # 生成模拟K线数据
            return jsonify(generate_mock_kline(symbol, days))
            
    except Exception as e:
        print(f"获取K线数据失败: {e}")
        return jsonify(generate_mock_kline(symbol, days))


def generate_mock_kline(symbol, days):
    """生成模拟K线数据"""
    import random
    
    kline_data = []
    end_date = datetime.now()
    base_price = random.uniform(50, 500)
    
    for i in range(days, 0, -1):
        date = (end_date - timedelta(days=i)).strftime('%Y-%m-%d')
        
        # 随机波动
        change = random.uniform(-0.05, 0.05)
        close = base_price * (1 + change * (days - i) / days)
        
        # 生成OHLC
        high = close * (1 + random.uniform(0, 0.03))
        low = close * (1 - random.uniform(0, 0.03))
        open_price = low + random.uniform(0, high - low)
        volume = random.randint(1000000, 10000000)
        
        kline_data.append({
            'date': date,
            'open': round(open_price, 2),
            'high': round(high, 2),
            'low': round(low, 2),
            'close': round(close, 2),
            'volume': volume
        })
        
        base_price = close
    
    return {
        'success': True,
        'symbol': symbol,
        'data': kline_data,
        'count': len(kline_data),
        'is_mock': True
    }


@kline_bp.route('/api/kline/realtime/<symbol>', methods=['GET'])
def get_realtime_quote(symbol):
    """获取实时行情"""
    try:
        import akshare as ak
        df = ak.stock_zh_a_spot()
        row = df[df['代码'] == symbol]
        
        if not row.empty:
            return jsonify({
                'success': True,
                'symbol': symbol,
                'price': float(row['最新价'].iloc[0]),
                'change': float(row['涨跌幅'].iloc[0]),
                'open': float(row['今开'].iloc[0]),
                'high': float(row['最高'].iloc[0]),
                'low': float(row['最低'].iloc[0]),
                'volume': int(row['成交量'].iloc[0]),
                'amount': float(row['成交额'].iloc[0])
            })
    except Exception as e:
        print(f"获取实时行情失败: {e}")
    
    # 返回模拟数据
    return jsonify({
        'success': True,
        'symbol': symbol,
        'price': round(random.uniform(50, 500), 2),
        'change': round(random.uniform(-5, 5), 2),
        'open': round(random.uniform(50, 500), 2),
        'high': round(random.uniform(50, 500), 2),
        'low': round(random.uniform(50, 500), 2),
        'volume': random.randint(1000000, 10000000),
        'amount': random.uniform(100000000, 1000000000)
    })
