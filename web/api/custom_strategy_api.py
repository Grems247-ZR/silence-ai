"""
自定义策略 API
"""

from flask import Blueprint, request, jsonify
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from quant.custom_strategy import custom_strategy_manager, ai_strategy_helper

custom_strategy_bp = Blueprint('custom_strategy', __name__)


@custom_strategy_bp.route('/api/custom/strategies', methods=['GET'])
def list_strategies():
    """列出所有自定义策略"""
    strategies = custom_strategy_manager.list_strategies()
    return jsonify({'success': True, 'strategies': strategies})


@custom_strategy_bp.route('/api/custom/strategies/<name>', methods=['GET'])
def get_strategy(name):
    """获取策略代码"""
    code = custom_strategy_manager.load_strategy(name)
    if code:
        return jsonify({'success': True, 'name': name, 'code': code})
    return jsonify({'success': False, 'error': '策略不存在'}), 404


@custom_strategy_bp.route('/api/custom/strategies', methods=['POST'])
def save_strategy():
    """保存策略"""
    data = request.json
    name = data.get('name')
    code = data.get('code')
    
    if not name or not code:
        return jsonify({'success': False, 'error': '缺少策略名称或代码'}), 400
    
    # 安全检查
    if 'import os' in code or 'import subprocess' in code:
        return jsonify({'success': False, 'error': '策略包含不安全的代码'}), 400
    
    success, message = custom_strategy_manager.save_strategy(name, code)
    return jsonify({'success': success, 'message': message})


@custom_strategy_bp.route('/api/custom/strategies/<name>', methods=['DELETE'])
def delete_strategy(name):
    """删除策略"""
    success = custom_strategy_manager.delete_strategy(name)
    return jsonify({'success': success})


@custom_strategy_bp.route('/api/custom/analyze', methods=['POST'])
def analyze_strategy():
    """分析策略代码"""
    data = request.json
    code = data.get('code', '')
    
    analysis = ai_strategy_helper.analyze_code(code)
    return jsonify(analysis)


@custom_strategy_bp.route('/api/custom/fix', methods=['POST'])
def fix_strategy():
    """修复语法错误"""
    data = request.json
    code = data.get('code', '')
    
    fixed_code, fixes = ai_strategy_helper.fix_syntax_errors(code)
    return jsonify({
        'success': True,
        'fixed_code': fixed_code,
        'fixes': fixes
    })


@custom_strategy_bp.route('/api/custom/optimize', methods=['POST'])
def optimize_strategy():
    """优化策略代码"""
    data = request.json
    code = data.get('code', '')
    
    optimized_code, optimizations = ai_strategy_helper.optimize_code(code)
    return jsonify({
        'success': True,
        'optimized_code': optimized_code,
        'optimizations': optimizations
    })


@custom_strategy_bp.route('/api/custom/advice', methods=['POST'])
def get_strategy_advice():
    """获取AI策略建议"""
    data = request.json
    code = data.get('code', '')
    
    advice = ai_strategy_helper.get_strategy_advice(code)
    return jsonify({'advice': advice})


@custom_strategy_bp.route('/api/custom/template', methods=['GET'])
def get_template():
    """获取策略模板"""
    template_path = custom_strategy_manager.templates_dir / "default_template.py"
    if template_path.exists():
        with open(template_path, 'r', encoding='utf-8') as f:
            template = f.read()
        return jsonify({'success': True, 'template': template})
    return jsonify({'success': False, 'error': '模板不存在'}), 404
