"""
投资组合回测引擎
支持多股票组合回测，计算组合绩效
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional
from datetime import datetime, timedelta
from data.history_manager import history_manager


class PortfolioBacktestEngine:
    """投资组合回测引擎"""
    
    def __init__(self, initial_capital=100000):
        self.initial_capital = initial_capital
        self.capital = initial_capital
    
    def run_backtest(self, symbols: List[str], strategy_func, weights: List[float] = None,
                     start_date: str = None, end_date: str = None) -> Dict:
        """
        运行组合回测
        
        Args:
            symbols: 股票代码列表
            strategy_func: 策略函数，输入股票代码和数据，返回信号
            weights: 各股票权重（默认等权重）
            start_date: 开始日期
            end_date: 结束日期
        
        Returns:
            组合回测结果
        """
        if end_date is None:
            end_date = datetime.now().strftime('%Y-%m-%d')
        if start_date is None:
            start_date = (datetime.now() - timedelta(days=730)).strftime('%Y-%m-%d')
        
        # 默认等权重
        if weights is None:
            weights = [1.0 / len(symbols)] * len(symbols)
        
        # 获取所有股票的历史数据
        all_data = {}
        for symbol in symbols:
            df = history_manager.get_kline(symbol, start_date, end_date)
            if df is not None and not df.empty:
                all_data[symbol] = df
        
        if not all_data:
            return {'error': '无法获取任何股票数据'}
        
        # 对齐日期
        all_dates = self._align_dates(all_data)
        
        # 逐日回测
        portfolio_values = [self.initial_capital]
        daily_returns = []
        positions = {symbol: 0 for symbol in symbols}
        trades = []
        equity_curves = {symbol: [] for symbol in symbols}
        
        for i, date in enumerate(all_dates):
            total_value = 0
            
            for j, symbol in enumerate(symbols):
                if symbol not in all_data:
                    continue
                
                df = all_data[symbol]
                price = self._get_price_at_date(df, date)
                if price is None:
                    continue
                
                # 获取策略信号
                historical_data = df[df['date'] <= date]
                if len(historical_data) < 20:
                    continue
                
                signal = strategy_func(symbol, historical_data)
                
                # 根据信号调整仓位
                weight = weights[j]
                target_value = portfolio_values[-1] * weight
                target_shares = int(target_value / price)
                
                if signal == 'BUY' and target_shares > positions[symbol]:
                    buy_shares = target_shares - positions[symbol]
                    cost = buy_shares * price
                    if cost <= self.capital:
                        self.capital -= cost
                        positions[symbol] = target_shares
                        trades.append({
                            'date': date,
                            'symbol': symbol,
                            'action': 'BUY',
                            'price': price,
                            'quantity': buy_shares,
                            'cost': cost
                        })
                
                elif signal == 'SELL' and positions[symbol] > 0:
                    sell_shares = positions[symbol]
                    revenue = sell_shares * price
                    self.capital += revenue
                    positions[symbol] = 0
                    trades.append({
                        'date': date,
                        'symbol': symbol,
                        'action': 'SELL',
                        'price': price,
                        'quantity': sell_shares,
                        'revenue': revenue
                    })
                
                # 计算当前持仓价值
                position_value = positions[symbol] * price
                total_value += position_value
                equity_curves[symbol].append(position_value)
            
            total_value += self.capital
            portfolio_values.append(total_value)
            
            if len(portfolio_values) > 1:
                daily_return = (portfolio_values[-1] - portfolio_values[-2]) / portfolio_values[-2]
                daily_returns.append(daily_return)
        
        # 计算绩效
        returns_series = pd.Series(daily_returns)
        performance = self._calculate_performance(returns_series, portfolio_values, trades)
        performance['equity_curve'] = portfolio_values
        performance['trades'] = trades[-50:]
        
        return performance
    
    def run_equal_weight_backtest(self, symbols: List[str], strategy_func, 
                                    start_date: str = None, end_date: str = None) -> Dict:
        """等权重组合回测"""
        weights = [1.0 / len(symbols)] * len(symbols)
        return self.run_backtest(symbols, strategy_func, weights, start_date, end_date)
    
    def run_market_cap_backtest(self, symbols: List[str], market_caps: List[float],
                                  strategy_func, start_date: str = None, end_date: str = None) -> Dict:
        """市值加权组合回测"""
        total_cap = sum(market_caps)
        weights = [cap / total_cap for cap in market_caps]
        return self.run_backtest(symbols, strategy_func, weights, start_date, end_date)
    
    def _align_dates(self, all_data: Dict) -> List:
        """对齐所有股票的日期"""
        date_sets = []
        for symbol, df in all_data.items():
            if 'date' in df.columns:
                dates = pd.to_datetime(df['date']).tolist()
                date_sets.append(set(dates))
        
        if not date_sets:
            return []
        
        common_dates = set.intersection(*date_sets) if len(date_sets) > 1 else date_sets[0]
        return sorted(list(common_dates))
    
    def _get_price_at_date(self, df: pd.DataFrame, target_date) -> Optional[float]:
        """获取指定日期的价格"""
        if 'date' in df.columns:
            mask = pd.to_datetime(df['date']) == pd.to_datetime(target_date)
            if mask.any():
                return df[mask]['close'].iloc[0]
        return None
    
    def _calculate_performance(self, returns, equity, trades):
        """计算绩效指标"""
        if len(returns) == 0:
            return {
                'total_return': 0,
                'annual_return': 0,
                'sharpe_ratio': 0,
                'max_drawdown': 0,
                'win_rate': 0,
                'profit_factor': 0,
                'total_trades': 0,
                'initial_cash': self.initial_capital,
                'final_value': self.initial_capital
            }
        
        total_return = (equity[-1] / equity[0] - 1) * 100 if equity else 0
        annual_return = returns.mean() * 252 * 100 if len(returns) > 0 else 0
        sharpe = (returns.mean() / returns.std() * np.sqrt(252)) if returns.std() > 0 else 0
        
        # 最大回撤
        peak = np.maximum.accumulate(equity)
        drawdown = (peak - equity) / peak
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
            'initial_cash': self.initial_capital,
            'final_value': round(equity[-1], 2) if equity else self.initial_capital
        }


portfolio_engine = PortfolioBacktestEngine()
