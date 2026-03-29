"""
自定义策略管理模块
支持用户编写自己的策略代码
"""

import os
import re
import ast
import importlib.util
import sys
from pathlib import Path
from datetime import datetime
import json


class CustomStrategyManager:
    """自定义策略管理器"""
    
    def __init__(self):
        self.strategies_dir = Path("user_strategies")
        self.strategies_dir.mkdir(exist_ok=True)
        self.templates_dir = Path("quant/templates")
        self.templates_dir.mkdir(exist_ok=True)
        self._init_templates()
    
    def _init_templates(self):
        """初始化策略模板"""
        template = '''"""
自定义量化策略
请实现 on_data 方法，返回交易信号列表
"""

import pandas as pd
import numpy as np


class CustomStrategy:
    """自定义策略类"""
    
    def __init__(self, name="自定义策略", params=None):
        self.name = name
        self.params = params or {}
        self.signals = []
    
    def on_data(self, data):
        """
        策略核心逻辑
        
        参数:
            data: DataFrame，包含 'close', 'open', 'high', 'low', 'volume' 等列
        
        返回:
            List[Dict]: 信号列表，每个信号格式:
                {
                    'date': index,  # 日期索引
                    'action': 'BUY' or 'SELL',  # 买卖方向
                    'price': price,  # 触发价格
                    'strategy': self.name,
                    'reason': '信号原因'  # 可选
                }
        """
        signals = []
        
        # 确保有足够数据
        if len(data) < 20:
            return signals
        
        # 获取收盘价
        close = data['close'] if 'close' in data.columns else data.iloc[:, 0]
        
        # ========== 在这里编写你的策略逻辑 ==========
        # 示例：简单的均线策略
        ma5 = close.rolling(5).mean()
        ma20 = close.rolling(20).mean()
        
        for i in range(1, len(data)):
            # 金叉买入
            if ma5.iloc[i] > ma20.iloc[i] and ma5.iloc[i-1] <= ma20.iloc[i-1]:
                signals.append({
                    'date': data.index[i] if hasattr(data, 'index') else i,
                    'action': 'BUY',
                    'price': close.iloc[i],
                    'strategy': self.name,
                    'reason': f'金叉: MA5({ma5.iloc[i]:.2f}) > MA20({ma20.iloc[i]:.2f})'
                })
            # 死叉卖出
            elif ma5.iloc[i] < ma20.iloc[i] and ma5.iloc[i-1] >= ma20.iloc[i-1]:
                signals.append({
                    'date': data.index[i] if hasattr(data, 'index') else i,
                    'action': 'SELL',
                    'price': close.iloc[i],
                    'strategy': self.name,
                    'reason': f'死叉: MA5({ma5.iloc[i]:.2f}) < MA20({ma20.iloc[i]:.2f})'
                })
        # ========================================
        
        return signals
    
    def set_params(self, **kwargs):
        """设置参数"""
        self.params.update(kwargs)
    
    def get_params(self):
        """获取参数"""
        return self.params
'''
        
        with open(self.templates_dir / "default_template.py", 'w', encoding='utf-8') as f:
            f.write(template)
    
    def save_strategy(self, name: str, code: str):
        """保存用户策略"""
        # 安全检查
        if not self._validate_code(code):
            return False, "代码包含不安全的内容"
        
        # 保存文件
        filepath = self.strategies_dir / f"{name}.py"
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(code)
        
        return True, "保存成功"
    
    def load_strategy(self, name: str):
        """加载用户策略"""
        filepath = self.strategies_dir / f"{name}.py"
        if filepath.exists():
            with open(filepath, 'r', encoding='utf-8') as f:
                return f.read()
        return None
    
    def list_strategies(self):
        """列出所有自定义策略"""
        strategies = []
        for file in self.strategies_dir.glob("*.py"):
            strategies.append({
                'name': file.stem,
                'path': str(file),
                'modified': datetime.fromtimestamp(file.stat().st_mtime).strftime('%Y-%m-%d %H:%M:%S')
            })
        return strategies
    
    def delete_strategy(self, name: str):
        """删除策略"""
        filepath = self.strategies_dir / f"{name}.py"
        if filepath.exists():
            filepath.unlink()
            return True
        return False
    
    def _validate_code(self, code: str):
        """验证代码安全性"""
        # 禁止的危险模块
        dangerous_imports = ['os.system', 'subprocess', 'eval', 'exec', '__import__', 'open', 'file']
        
        for danger in dangerous_imports:
            if danger in code:
                return False
        
        # 检查语法
        try:
            ast.parse(code)
        except SyntaxError as e:
            return False
        
        return True
    
    def import_strategy(self, name: str):
        """动态导入策略模块"""
        filepath = self.strategies_dir / f"{name}.py"
        if not filepath.exists():
            return None
        
        spec = importlib.util.spec_from_file_location(name, filepath)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
        
        if hasattr(module, 'CustomStrategy'):
            return module.CustomStrategy
        return None


class AIStrategyHelper:
    """AI策略助手 - 帮助用户优化代码"""
    
    def __init__(self):
        self.strategy_manager = CustomStrategyManager()
    
    def analyze_code(self, code: str) -> dict:
        """分析代码，找出潜在问题"""
        issues = []
        suggestions = []
        
        # 检查常见的策略代码模式
        lines = code.split('\n')
        
        # 检查是否有 on_data 方法
        if 'def on_data' not in code:
            issues.append("❌ 缺少 on_data 方法，这是策略的核心方法")
            suggestions.append("请添加 def on_data(self, data): 方法")
        
        # 检查是否返回 signals
        if 'return signals' not in code:
            issues.append("⚠️ 未找到 return signals 语句")
            suggestions.append("请确保在方法末尾返回 signals 列表")
        
        # 检查数据访问
        if "data['close']" not in code and "data['收盘']" not in code:
            issues.append("⚠️ 未使用收盘价数据")
            suggestions.append("建议使用 data['close'] 获取收盘价")
        
        # 检查信号格式
        for i, line in enumerate(lines):
            if 'signals.append' in line:
                if '{' not in line or '}' not in line:
                    issues.append(f"⚠️ 第{i+1}行: 信号格式可能不正确")
                    suggestions.append("信号应该是字典格式: {'date':..., 'action':..., 'price':...}")
        
        # 语法检查
        try:
            ast.parse(code)
        except SyntaxError as e:
            issues.append(f"❌ 语法错误: {e.msg} at line {e.lineno}")
            suggestions.append(f"请检查第{e.lineno}行的语法")
        
        # 提供优化建议
        if 'rolling' in code:
            suggestions.append("💡 提示: 使用滚动窗口计算指标时，注意处理前期的 NaN 值")
        
        if len(lines) < 30:
            suggestions.append("💡 策略代码可以更丰富，添加更多技术指标可以提升效果")
        
        return {
            'issues': issues,
            'suggestions': suggestions,
            'has_issues': len(issues) > 0,
            'syntax_ok': len([i for i in issues if '语法错误' in i]) == 0
        }
    
    def fix_syntax_errors(self, code: str) -> tuple:
        """修复语法错误"""
        fixed_code = code
        fixes = []
        
        # 修复常见语法错误
        lines = code.split('\n')
        
        # 检查缩进问题
        for i, line in enumerate(lines):
            if line.strip() and not line.startswith(' ') and not line.startswith('\t'):
                if i > 0 and lines[i-1].strip() and lines[i-1].endswith(':'):
                    fixed_lines = list(fixed_code.split('\n'))
                    fixed_lines[i] = '    ' + fixed_lines[i]
                    fixed_code = '\n'.join(fixed_lines)
                    fixes.append(f"修复第{i+1}行缩进")
        
        # 修复括号不匹配
        if code.count('(') != code.count(')'):
            fixed_code += ')'
            fixes.append("修复括号不匹配")
        
        # 修复引号问题
        if code.count("'") % 2 != 0:
            fixed_code = fixed_code.replace("'", '"')
            fixes.append("修复引号不匹配")
        
        return fixed_code, fixes
    
    def optimize_code(self, code: str) -> tuple:
        """优化策略代码"""
        optimized = code
        optimizations = []
        
        # 添加性能优化建议
        lines = code.split('\n')
        
        # 检查是否可以预计算
        if 'for i in range(' in code and 'rolling' not in code:
            optimizations.append("💡 建议使用 pandas 的滚动窗口函数 (rolling) 替代循环，提升性能")
        
        # 检查是否使用向量化操作
        if 'for' in code and 'append' in code:
            optimizations.append("💡 考虑使用向量化操作替代循环，可以大幅提升回测速度")
        
        # 添加止损建议
        if 'stop_loss' not in code.lower():
            optimizations.append("💡 建议添加止损逻辑，控制风险")
        
        # 添加注释
        if '# ' not in code:
            optimized = "# 自定义策略\n" + code
            optimizations.append("添加了代码注释")
        
        return optimized, optimizations
    
    def get_strategy_advice(self, code: str) -> str:
        """获取策略改进建议（AI风格）"""
        analysis = self.analyze_code(code)
        
        advice = []
        advice.append("📊 **策略分析报告**\n")
        
        if analysis['issues']:
            advice.append("### ❌ 发现的问题：")
            for issue in analysis['issues']:
                advice.append(f"- {issue}")
            advice.append("")
        
        if analysis['suggestions']:
            advice.append("### 💡 改进建议：")
            for suggestion in analysis['suggestions']:
                advice.append(f"- {suggestion}")
            advice.append("")
        
        # 添加策略质量评估
        score = self._evaluate_strategy_quality(code)
        advice.append(f"### 📈 策略质量评分: {score}/100")
        
        if score < 60:
            advice.append("策略需要进一步优化，建议添加更多技术指标和风控逻辑")
        elif score < 80:
            advice.append("策略基础良好，可以通过参数优化进一步提升")
        else:
            advice.append("策略质量优秀，建议进行实盘验证")
        
        return '\n'.join(advice)
    
    def _evaluate_strategy_quality(self, code: str) -> int:
        """评估策略代码质量"""
        score = 60  # 基础分
        
        # 加分项
        if 'def on_data' in code:
            score += 5
        if 'signals.append' in code:
            score += 10
        if 'return signals' in code:
            score += 5
        if 'rolling' in code:
            score += 5
        if 'stop_loss' in code.lower():
            score += 10
        if 'take_profit' in code.lower():
            score += 5
        if '#' in code:  # 有注释
            score += 5
        if len(code.split('\n')) > 20:
            score += 5
        
        # 减分项
        if 'import os' in code or 'import subprocess' in code:
            score -= 20
        if 'eval' in code or 'exec' in code:
            score -= 30
        
        return min(max(score, 0), 100)


ai_strategy_helper = AIStrategyHelper()
custom_strategy_manager = CustomStrategyManager()
