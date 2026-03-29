"""
投资组合回测 API
"""

from flask import Blueprint, request, jsonify
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from quant.portfolio_backtest import portfolio_engine
from quant.strategy_library import get_strategy

portfolio_bp = Blueprint('portfolio', __name__)


@portfolio_bp.route('/api/portfolio/backtest', methods=['POST'])
def run_portfolio_backtest():
    """运行组合回测"""
    data = request.json
    symbols = data.get('symbols', [])
    strategy_name = data.get('strategy', 'MA')
    weights_type = data.get('weights_type', 'equal')  # equal, custom
    custom_weights = data.get('weights', [])
    
    if not symbols:
        return jsonify({'error': '请至少选择一只股票'}), 400
    
    # 策略函数
    def strategy_func(symbol, df):
        strategy = get_strategy(strategy_name)
        if not strategy:
            return 'HOLD'
        signal = strategy.generate_signal(df)
        return signal.get('action', 'HOLD')
    
    # 根据权重类型运行回测
    if weights_type == 'equal':
        result = portfolio_engine.run_equal_weight_backtest(symbols, strategy_func)
    elif weights_type == 'custom' and custom_weights:
        result = portfolio_engine.run_backtest(symbols, strategy_func, custom_weights)
    else:
        result = portfolio_engine.run_equal_weight_backtest(symbols, strategy_func)
    
    if 'error' in result:
        return jsonify({'error': result['error']}), 400
    
    return jsonify({
        'success': True,
        'performance': result
    })


@portfolio_bp.route('/api/portfolio/correlation', methods=['POST'])
def calculate_correlation():
    """计算股票相关性"""
    data = request.json
    symbols = data.get('symbols', [])
    
    if len(symbols) < 2:
        return jsonify({'error': '至少需要2只股票'}), 400
    
    from data.history_manager import history_manager
    import pandas as pd
    
    returns_dict = {}
    for symbol in symbols[:10]:
        df = history_manager.get_kline(symbol, '2023-01-01', '2024-12-31')
        if df is not None and not df.empty:
            returns = df['close'].pct_change().dropna()
            returns_dict[symbol] = returns
    
    if not returns_dict:
        return jsonify({'error': '无法获取数据'}), 400
    
    returns_df = pd.DataFrame(returns_dict)
    corr_matrix = returns_df.corr().to_dict()
    
    return jsonify({
        'success': True,
        'correlation_matrix': corr_matrix
    })
