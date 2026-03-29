"""
策略性能对比模块
支持多策略同时回测和对比
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional
from datetime import datetime, timedelta
from data.history_manager import history_manager


class StrategyComparator:
    """策略性能对比器"""
    
    def __init__(self):
        self.results = {}
    
    def compare_strategies(self, symbol: str, strategies: List[Dict],
                          start_date: str = None, end_date: str = None) -> Dict:
        """
        对比多个策略
        
        Args:
            symbol: 股票代码
            strategies: 策略列表，每个包含 name 和 strategy 实例
            start_date: 开始日期
            end_date: 结束日期
        
        Returns:
            对比结果
        """
        if end_date is None:
            end_date = datetime.now().strftime('%Y-%m-%d')
        if start_date is None:
            start_date = (datetime.now() - timedelta(days=730)).strftime('%Y-%m-%d')
        
        # 获取历史数据
        df = history_manager.get_kline(symbol, start_date, end_date)
        if df is None or df.empty:
            return {'error': '获取数据失败'}
        
        results = {}
        for strat in strategies:
            name = strat['name']
            strategy = strat['strategy']
            
            # 运行回测
            result = self._run_single_backtest(df, strategy)
            results[name] = result
        
        # 生成对比报告
        comparison = self._generate_comparison(results)
        
        return {
            'success': True,
            'symbol': symbol,
            'start_date': start_date,
            'end_date': end_date,
            'results': results,
            'comparison': comparison
        }
    
    def _run_single_backtest(self, df: pd.DataFrame, strategy) -> Dict:
        """运行单策略回测"""
        capital = 100000
        position = 0
        trades = []
        equity_curve = [capital]
        daily_returns = []
        
        for i in range(20, len(df)):
            current_data = df.iloc[:i+1]
            current_price = current_data['close'].iloc[-1]
            date = current_data['date'].iloc[-1]
            
            try:
                signal = strategy.generate_signal(current_data)
                
                if signal and signal.get('action') == 'BUY' and capital > 0:
                    quantity = signal.get('quantity', 100)
                    cost = current_price * quantity
                    if cost <= capital:
                        capital -= cost
                        position += quantity
                        trades.append({
                            'date': date,
                            'type': 'BUY',
                            'price': current_price,
                            'quantity': quantity
                        })
                
                elif signal and signal.get('action') == 'SELL' and position > 0:
                    revenue = current_price * position
                    capital += revenue
                    profit = revenue - (trades[-1].get('cost', 0) if trades else 0)
                    trades.append({
                        'date': date,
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
            
            if len(equity_curve) > 1:
                daily_return = (equity_curve[-1] - equity_curve[-2]) / equity_curve[-2]
                daily_returns.append(daily_return)
        
        # 计算绩效
        returns_series = pd.Series(daily_returns)
        
        total_return = (equity_curve[-1] / equity_curve[0] - 1) * 100 if equity_curve else 0
        annual_return = returns_series.mean() * 252 * 100 if len(returns_series) > 0 else 0
        sharpe = (returns_series.mean() / returns_series.std() * np.sqrt(252)) if len(returns_series) > 0 and returns_series.std() > 0 else 0
        
        # 最大回撤
        peak = np.maximum.accumulate(equity_curve)
        drawdown = (peak - equity_curve) / peak
        max_drawdown = drawdown.max() * 100
        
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
        
        return {
            'total_return': round(total_return, 2),
            'annual_return': round(annual_return, 2),
            'sharpe_ratio': round(sharpe, 3),
            'max_drawdown': round(max_drawdown, 2),
            'win_rate': round(win_rate, 1),
            'profit_factor': round(profit_factor, 2),
            'total_trades': len(trades),
            'final_value': round(equity_curve[-1], 2),
            'equity_curve': equity_curve[::10]  # 采样
        }
    
    def _generate_comparison(self, results: Dict) -> Dict:
        """生成对比报告"""
        comparison = {
            'ranking': {},
            'best_metrics': {},
            'worst_metrics': {}
        }
        
        metrics = ['total_return', 'sharpe_ratio', 'win_rate', 'profit_factor']
        
        for metric in metrics:
            best = max(results.items(), key=lambda x: x[1].get(metric, -999))
            worst = min(results.items(), key=lambda x: x[1].get(metric, 999))
            comparison['best_metrics'][metric] = {
                'strategy': best[0],
                'value': best[1].get(metric, 0)
            }
            comparison['worst_metrics'][metric] = {
                'strategy': worst[0],
                'value': worst[1].get(metric, 0)
            }
        
        # 综合排名（按夏普比率）
        sorted_strategies = sorted(results.items(), 
                                   key=lambda x: x[1].get('sharpe_ratio', -999), 
                                   reverse=True)
        comparison['ranking'] = [
            {'rank': i+1, 'name': name, 'sharpe': data['sharpe_ratio']}
            for i, (name, data) in enumerate(sorted_strategies)
        ]
        
        return comparison


strategy_comparator = StrategyComparator()
