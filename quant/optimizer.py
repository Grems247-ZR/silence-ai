"""
参数优化器
"""

import itertools
import numpy as np
from typing import Dict, List, Callable
import pandas as pd


class ParameterOptimizer:
    """参数优化器"""
    
    def __init__(self, strategy_class, param_grid: Dict, metric: str = 'sharpe_ratio'):
        self.strategy_class = strategy_class
        self.param_grid = param_grid
        self.metric = metric
        self.results = []
    
    def optimize(self, data: pd.DataFrame, backtest_func: Callable) -> Dict:
        """执行参数优化"""
        param_names = list(self.param_grid.keys())
        param_values = list(self.param_grid.values())
        
        for params in itertools.product(*param_values):
            param_dict = dict(zip(param_names, params))
            strategy = self.strategy_class(**param_dict)
            result = backtest_func(data, strategy)
            
            score = result.get(self.metric, 0)
            self.results.append({
                'params': param_dict,
                'score': score,
                'result': result
            })
        
        self.results.sort(key=lambda x: x['score'], reverse=True)
        
        return {
            'best_params': self.results[0]['params'] if self.results else {},
            'best_score': self.results[0]['score'] if self.results else 0,
            'all_results': self.results[:10]
        }
    
    def get_parameter_importance(self) -> Dict:
        """分析参数重要性"""
        if not self.results:
            return {}
        
        importance = {}
        param_names = list(self.param_grid.keys())
        
        for param in param_names:
            values = []
            scores = []
            for r in self.results:
                values.append(r['params'][param])
                scores.append(r['score'])
            
            # 计算参数与得分的相关性
            if len(set(values)) > 1:
                corr = np.corrcoef(values, scores)[0, 1]
                importance[param] = abs(corr)
            else:
                importance[param] = 0
        
        return importance


class WalkForwardOptimizer:
    """滚动优化器"""
    
    def __init__(self, train_window=252, test_window=63):
        self.train_window = train_window
        self.test_window = test_window
    
    def optimize(self, data: pd.DataFrame, strategy_class, param_grid: Dict, backtest_func: Callable) -> Dict:
        """滚动优化"""
        results = []
        
        for i in range(0, len(data) - self.train_window - self.test_window, self.test_window):
            train_data = data.iloc[i:i+self.train_window]
            test_data = data.iloc[i+self.train_window:i+self.train_window+self.test_window]
            
            # 在训练集上优化
            optimizer = ParameterOptimizer(strategy_class, param_grid)
            best = optimizer.optimize(train_data, backtest_func)
            
            # 在测试集上验证
            strategy = strategy_class(**best['best_params'])
            test_result = backtest_func(test_data, strategy)
            
            results.append({
                'period': f"{train_data.index[0]} - {test_data.index[-1]}",
                'best_params': best['best_params'],
                'test_result': test_result
            })
        
        return results
