"""
量化投资 API
"""

from flask import Blueprint, request, jsonify
import sys
from pathlib import Path
from datetime import datetime, timedelta
import pandas as pd
import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from quant.strategy_library import get_strategy, list_strategies
from quant.backtest_engine import BacktestEngine
from data.history_manager import history_manager

quant_bp = Blueprint('quant', __name__)
backtest_engine = BacktestEngine()


@quant_bp.route('/api/quant/strategies', methods=['GET'])
def get_strategies():
    """获取策略列表"""
    return jsonify({'success': True, 'strategies': list_strategies()})


@quant_bp.route('/api/quant/backtest', methods=['POST'])
def run_backtest():
    """运行回测 - 使用真实历史数据"""
    data = request.json
    symbol = data.get('symbol')
    strategy_name = data.get('strategy')
    params = data.get('params', {})
    
    # 默认回测周期：近2年
    end_date = datetime.now().strftime('%Y-%m-%d')
    start_date = (datetime.now() - timedelta(days=730)).strftime('%Y-%m-%d')
    
    # 获取真实历史数据
    df = history_manager.get_kline(symbol, start_date, end_date)
    
    if df is None or df.empty:
        return jsonify({'error': '获取历史数据失败'}), 400
    
    # 获取策略
    strategy = get_strategy(strategy_name, **params)
    if not strategy:
        return jsonify({'error': '策略不存在'}), 400
    
    # 运行回测
    result = backtest_engine.run_backtest(symbol, strategy, start_date, end_date)
    
    if 'error' in result:
        return jsonify({'error': result['error']}), 400
    
    return jsonify({
        'success': True,
        'performance': result
    })


@quant_bp.route('/api/quant/custom/backtest', methods=['POST'])
def run_custom_backtest():
    """运行用户自定义策略回测"""
    data = request.json
    symbol = data.get('symbol')
    code = data.get('code')  # 用户编写的策略代码
    
    if not code:
        return jsonify({'error': '请编写策略代码'}), 400
    
    # 默认回测周期：近2年
    end_date = datetime.now().strftime('%Y-%m-%d')
    start_date = (datetime.now() - timedelta(days=730)).strftime('%Y-%m-%d')
    
    # 获取真实历史数据
    df = history_manager.get_kline(symbol, start_date, end_date)
    
    if df is None or df.empty:
        return jsonify({'error': '获取历史数据失败'}), 400
    
    try:
        # 动态执行用户代码
        exec_globals = {}
        exec(code, exec_globals)
        
        # 检查是否有需要的函数
        if 'initialize' not in exec_globals or 'handle_data' not in exec_globals:
            return jsonify({'error': '策略代码必须包含 initialize 和 handle_data 函数'}), 400
        
        # 创建上下文
        class Context:
            pass
        
        context = Context()
        context.position = 0
        context.cash = 100000
        
        # 初始化
        exec_globals['initialize'](context)
        
        # 模拟交易
        capital = context.cash
        position = 0
        trades = []
        equity_curve = [capital]
        
        for i in range(20, len(df)):
            current_data = df.iloc[:i+1]
            current_price = current_data['close'].iloc[-1]
            
            try:
                result = exec_globals['handle_data'](context, current_data)
                
                if result and result.get('action') == 'BUY' and capital > 0:
                    quantity = result.get('quantity', 100)
                    cost = current_price * quantity
                    if cost <= capital:
                        capital -= cost
                        position += quantity
                        trades.append({
                            'date': current_data.index[i] if hasattr(current_data, 'index') else i,
                            'type': 'BUY',
                            'price': current_price,
                            'quantity': quantity,
                            'profit': 0
                        })
                
                elif result and result.get('action') == 'SELL' and position > 0:
                    revenue = current_price * position
                    capital += revenue
                    profit = revenue - (trades[-1].get('cost', 0) if trades else 0)
                    trades.append({
                        'date': current_data.index[i] if hasattr(current_data, 'index') else i,
                        'type': 'SELL',
                        'price': current_price,
                        'quantity': position,
                        'profit': profit
                    })
                    position = 0
                    
            except Exception as e:
                continue
            
            total_value = capital + position * current_price
            equity_curve.append(total_value)
        
        # 计算绩效
        returns_series = pd.Series([(equity_curve[i] - equity_curve[i-1]) / equity_curve[i-1] 
                                     for i in range(1, len(equity_curve))])
        
        total_return = (equity_curve[-1] / equity_curve[0] - 1) * 100 if equity_curve else 0
        annual_return = returns_series.mean() * 252 * 100 if len(returns_series) > 0 else 0
        sharpe = (returns_series.mean() / returns_series.std() * np.sqrt(252)) if len(returns_series) > 0 and returns_series.std() > 0 else 0
        
        # 最大回撤
        peak = np.maximum.accumulate(equity_curve)
        drawdown = (peak - equity_curve) / peak
        max_drawdown = drawdown.max() * 100 if len(drawdown) > 0 else 0
        
        # 胜率
        if trades:
            winning = [t for t in trades if t.get('profit', 0) > 0]
            win_rate = len(winning) / len(trades) * 100
            gross_profit = sum(t.get('profit', 0) for t in trades if t.get('profit', 0) > 0)
            gross_loss = abs(sum(t.get('profit', 0) for t in trades if t.get('profit', 0) < 0))
            profit_factor = gross_profit / gross_loss if gross_loss > 0 else 0
        else:
            win_rate = 0
            profit_factor = 0
        
        return jsonify({
            'success': True,
            'performance': {
                'total_return': round(total_return, 2),
                'annual_return': round(annual_return, 2),
                'sharpe_ratio': round(sharpe, 3),
                'max_drawdown': round(max_drawdown, 2),
                'win_rate': round(win_rate, 1),
                'profit_factor': round(profit_factor, 2),
                'total_trades': len(trades),
                'initial_cash': context.cash,
                'final_value': round(equity_curve[-1], 2) if equity_curve else context.cash,
                'trades': trades[-50:]
            }
        })
        
    except Exception as e:
        return jsonify({'error': f'策略执行错误: {str(e)}'}), 400


@quant_bp.route('/api/quant/optimize', methods=['POST'])
def optimize():
    """参数优化"""
    data = request.json
    symbol = data.get('symbol')
    strategy_name = data.get('strategy')
    param_grid = data.get('param_grid', {})
    
    # 默认回测周期
    end_date = datetime.now().strftime('%Y-%m-%d')
    start_date = (datetime.now() - timedelta(days=365)).strftime('%Y-%m-%d')
    
    # 获取真实历史数据
    df = history_manager.get_kline(symbol, start_date, end_date)
    
    if df is None or df.empty:
        return jsonify({'error': '获取数据失败'}), 400
    
    results = []
    
    # 简单的网格搜索
    if strategy_name == 'MA' and param_grid:
        fast_list = param_grid.get('fast', [5, 10, 15])
        slow_list = param_grid.get('slow', [20, 30, 40])
        
        for fast in fast_list:
            for slow in slow_list:
                if fast >= slow:
                    continue
                
                strategy = get_strategy('MA', fast=fast, slow=slow)
                result = backtest_engine.run_backtest(symbol, strategy, start_date, end_date)
                
                results.append({
                    'params': {'fast': fast, 'slow': slow},
                    'sharpe': result.get('sharpe_ratio', 0),
                    'return': result.get('total_return', 0)
                })
        
        results.sort(key=lambda x: x['sharpe'], reverse=True)
        
        if results:
            return jsonify({
                'success': True,
                'best_params': results[0]['params'],
                'best_score': results[0]['sharpe'],
                'all_results': results[:10]
            })
    
    return jsonify({'success': False, 'message': '优化功能仅支持MA策略'})
