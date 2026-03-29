"""
增强回测报告模块
提供详细的绩效分析、图表数据和统计指标
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import json


class EnhancedReport:
    """增强回测报告生成器"""
    
    def __init__(self):
        self.monthly_returns = {}
        self.yearly_returns = {}
    
    def generate_report(self, symbol: str, trades: List[Dict], 
                        equity_curve: List[float], dates: List[str],
                        daily_returns: List[float]) -> Dict:
        """
        生成增强回测报告
        
        Args:
            symbol: 股票代码
            trades: 交易记录
            equity_curve: 权益曲线
            dates: 日期列表
            daily_returns: 每日收益率
        
        Returns:
            完整报告
        """
        # 基础统计
        basic_stats = self._calculate_basic_stats(equity_curve, daily_returns)
        
        # 月度收益分析
        monthly_analysis = self._analyze_monthly_returns(dates, daily_returns)
        
        # 年度收益分析
        yearly_analysis = self._analyze_yearly_returns(dates, daily_returns)
        
        # 交易分析
        trade_analysis = self._analyze_trades(trades)
        
        # 回撤分析
        drawdown_analysis = self._analyze_drawdowns(equity_curve, dates)
        
        # 风险指标
        risk_metrics = self._calculate_risk_metrics(daily_returns, equity_curve)
        
        # 盈亏分布
        profit_distribution = self._analyze_profit_distribution(trades)
        
        # 图表数据
        chart_data = self._prepare_chart_data(equity_curve, daily_returns, dates)
        
        return {
            'success': True,
            'symbol': symbol,
            'basic_stats': basic_stats,
            'monthly_analysis': monthly_analysis,
            'yearly_analysis': yearly_analysis,
            'trade_analysis': trade_analysis,
            'drawdown_analysis': drawdown_analysis,
            'risk_metrics': risk_metrics,
            'profit_distribution': profit_distribution,
            'chart_data': chart_data,
            'trades': trades[-50:]
        }
    
    def _calculate_basic_stats(self, equity_curve: List[float], daily_returns: List[float]) -> Dict:
        """计算基础统计指标"""
        if not equity_curve:
            return {}
        
        total_return = (equity_curve[-1] / equity_curve[0] - 1) * 100
        annual_return = np.mean(daily_returns) * 252 * 100 if daily_returns else 0
        volatility = np.std(daily_returns) * np.sqrt(252) * 100 if daily_returns else 0
        sharpe = (annual_return / volatility) if volatility > 0 else 0
        
        return {
            'total_return': round(total_return, 2),
            'annual_return': round(annual_return, 2),
            'volatility': round(volatility, 2),
            'sharpe_ratio': round(sharpe, 3),
            'max_value': round(max(equity_curve), 2),
            'min_value': round(min(equity_curve), 2),
            'avg_value': round(np.mean(equity_curve), 2)
        }
    
    def _analyze_monthly_returns(self, dates: List[str], returns: List[float]) -> Dict:
        """分析月度收益"""
        if len(dates) != len(returns):
            return {}
        
        monthly_data = {}
        for date, ret in zip(dates, returns):
            if not date:
                continue
            try:
                dt = datetime.strptime(str(date), '%Y-%m-%d')
                month_key = dt.strftime('%Y-%m')
                if month_key not in monthly_data:
                    monthly_data[month_key] = []
                monthly_data[month_key].append(ret)
            except:
                continue
        
        monthly_returns = {}
        for month, rets in monthly_data.items():
            monthly_returns[month] = round(np.sum(rets) * 100, 2)
        
        # 计算最佳/最差月份
        if monthly_returns:
            best_month = max(monthly_returns.items(), key=lambda x: x[1])
            worst_month = min(monthly_returns.items(), key=lambda x: x[1])
            avg_monthly = np.mean(list(monthly_returns.values()))
            positive_months = len([v for v in monthly_returns.values() if v > 0])
            negative_months = len([v for v in monthly_returns.values() if v < 0])
        else:
            best_month = ('无数据', 0)
            worst_month = ('无数据', 0)
            avg_monthly = 0
            positive_months = 0
            negative_months = 0
        
        return {
            'monthly_returns': monthly_returns,
            'best_month': {'month': best_month[0], 'return': best_month[1]},
            'worst_month': {'month': worst_month[0], 'return': worst_month[1]},
            'avg_monthly_return': round(avg_monthly, 2),
            'positive_months': positive_months,
            'negative_months': negative_months,
            'win_rate_monthly': round(positive_months / (positive_months + negative_months) * 100, 1) if (positive_months + negative_months) > 0 else 0
        }
    
    def _analyze_yearly_returns(self, dates: List[str], returns: List[float]) -> Dict:
        """分析年度收益"""
        if len(dates) != len(returns):
            return {}
        
        yearly_data = {}
        for date, ret in zip(dates, returns):
            if not date:
                continue
            try:
                dt = datetime.strptime(str(date), '%Y-%m-%d')
                year_key = dt.strftime('%Y')
                if year_key not in yearly_data:
                    yearly_data[year_key] = []
                yearly_data[year_key].append(ret)
            except:
                continue
        
        yearly_returns = {}
        for year, rets in yearly_data.items():
            yearly_returns[year] = round(np.sum(rets) * 100, 2)
        
        # 计算累计收益
        cumulative = 1
        cumulative_returns = {}
        for year in sorted(yearly_returns.keys()):
            cumulative *= (1 + yearly_returns[year] / 100)
            cumulative_returns[year] = round((cumulative - 1) * 100, 2)
        
        return {
            'yearly_returns': yearly_returns,
            'cumulative_returns': cumulative_returns
        }
    
    def _analyze_trades(self, trades: List[Dict]) -> Dict:
        """分析交易记录"""
        if not trades:
            return {
                'total_trades': 0,
                'winning_trades': 0,
                'losing_trades': 0,
                'win_rate': 0,
                'avg_win': 0,
                'avg_loss': 0,
                'profit_factor': 0,
                'max_win': 0,
                'max_loss': 0
            }
        
        winning = [t for t in trades if t.get('profit', 0) > 0]
        losing = [t for t in trades if t.get('profit', 0) < 0]
        
        win_profits = [t.get('profit', 0) for t in winning]
        loss_profits = [abs(t.get('profit', 0)) for t in losing]
        
        return {
            'total_trades': len(trades),
            'winning_trades': len(winning),
            'losing_trades': len(losing),
            'win_rate': round(len(winning) / len(trades) * 100, 1) if trades else 0,
            'avg_win': round(np.mean(win_profits), 2) if win_profits else 0,
            'avg_loss': round(np.mean(loss_profits), 2) if loss_profits else 0,
            'profit_factor': round(sum(win_profits) / sum(loss_profits), 2) if sum(loss_profits) > 0 else 0,
            'max_win': round(max(win_profits), 2) if win_profits else 0,
            'max_loss': round(max(loss_profits), 2) if loss_profits else 0
        }
    
    def _analyze_drawdowns(self, equity_curve: List[float], dates: List[str]) -> Dict:
        """分析回撤"""
        if not equity_curve or len(equity_curve) != len(dates):
            return {}
        
        # 计算回撤
        peak = np.maximum.accumulate(equity_curve)
        drawdown = (peak - equity_curve) / peak * 100
        
        # 找出最大回撤区间
        max_dd_idx = np.argmax(drawdown)
        max_dd = drawdown[max_dd_idx]
        
        # 找出回撤开始和结束
        start_idx = 0
        for i in range(max_dd_idx, -1, -1):
            if equity_curve[i] == peak[i]:
                start_idx = i
                break
        
        end_idx = max_dd_idx
        for i in range(max_dd_idx, len(equity_curve)):
            if equity_curve[i] >= peak[max_dd_idx]:
                end_idx = i
                break
        
        # 回撤统计
        drawdowns = []
        current_dd_start = 0
        for i in range(1, len(drawdown)):
            if drawdown[i] == 0 and drawdown[i-1] > 0:
                drawdowns.append(max(drawdown[current_dd_start:i]))
                current_dd_start = i
            elif drawdown[i] > 0 and drawdown[i-1] == 0:
                current_dd_start = i
        
        if drawdown[-1] > 0:
            drawdowns.append(max(drawdown[current_dd_start:]))
        
        return {
            'max_drawdown': round(max_dd, 2),
            'max_drawdown_start': dates[start_idx] if start_idx < len(dates) else '未知',
            'max_drawdown_end': dates[end_idx] if end_idx < len(dates) else '未知',
            'max_drawdown_duration': end_idx - start_idx,
            'avg_drawdown': round(np.mean(drawdowns), 2) if drawdowns else 0,
            'drawdown_count': len(drawdowns),
            'drawdown_series': drawdown
        }
    
    def _calculate_risk_metrics(self, daily_returns: List[float], equity_curve: List[float]) -> Dict:
        """计算风险指标"""
        if not daily_returns:
            return {}
        
        returns_array = np.array(daily_returns)
        
        # 下行风险
        negative_returns = returns_array[returns_array < 0]
        downside_deviation = np.std(negative_returns) * np.sqrt(252) * 100 if len(negative_returns) > 0 else 0
        
        # 夏普比率
        sharpe = np.mean(returns_array) / np.std(returns_array) * np.sqrt(252) if np.std(returns_array) > 0 else 0
        
        # 索提诺比率
        sortino = np.mean(returns_array) / downside_deviation * np.sqrt(252) if downside_deviation > 0 else 0
        
        # 卡玛比率
        total_return = (equity_curve[-1] / equity_curve[0] - 1) * 100 if equity_curve else 0
        max_drawdown = self._analyze_drawdowns(equity_curve, [str(i) for i in range(len(equity_curve))]).get('max_drawdown', 1)
        calmar = total_return / max_drawdown if max_drawdown > 0 else 0
        
        return {
            'sharpe_ratio': round(sharpe, 3),
            'sortino_ratio': round(sortino, 3),
            'calmar_ratio': round(calmar, 2),
            'downside_deviation': round(downside_deviation, 2),
            'var_95': round(np.percentile(returns_array, 5) * 100, 2),  # 95% VaR
            'cvar_95': round(np.mean(returns_array[returns_array <= np.percentile(returns_array, 5)]) * 100, 2)  # CVaR
        }
    
    def _analyze_profit_distribution(self, trades: List[Dict]) -> Dict:
        """分析盈亏分布"""
        if not trades:
            return {'profits': [], 'bins': []}
        
        profits = [t.get('profit', 0) for t in trades if t.get('profit', 0) != 0]
        
        if not profits:
            return {'profits': [], 'bins': []}
        
        # 计算分布
        hist, bins = np.histogram(profits, bins=20)
        
        return {
            'profits': profits,
            'histogram': hist.tolist(),
            'bins': bins.tolist(),
            'mean_profit': round(np.mean(profits), 2),
            'median_profit': round(np.median(profits), 2),
            'std_profit': round(np.std(profits), 2)
        }
    
    def _prepare_chart_data(self, equity_curve: List[float], daily_returns: List[float], dates: List[str]) -> Dict:
        """准备图表数据"""
        # 采样点（最多200个点）
        step = max(1, len(equity_curve) // 200)
        sampled_equity = equity_curve[::step]
        sampled_dates = dates[::step] if len(dates) == len(equity_curve) else [str(i) for i in range(len(equity_curve))][::step]
        
        # 累计收益
        cumulative_returns = [(v / equity_curve[0] - 1) * 100 for v in equity_curve]
        sampled_cumulative = cumulative_returns[::step]
        
        # 月度收益热力图数据
        monthly_data = self._analyze_monthly_returns(dates, daily_returns)
        monthly_matrix = []
        for month, ret in monthly_data.get('monthly_returns', {}).items():
            try:
                dt = datetime.strptime(month, '%Y-%m')
                monthly_matrix.append({
                    'year': dt.year,
                    'month': dt.month,
                    'return': ret
                })
            except:
                continue
        
        return {
            'equity_curve': {
                'dates': sampled_dates,
                'values': sampled_equity,
                'cumulative_returns': sampled_cumulative
            },
            'monthly_heatmap': monthly_matrix,
            'daily_returns': daily_returns[-252:]  # 最近一年的日收益率
        }


enhanced_report = EnhancedReport()
