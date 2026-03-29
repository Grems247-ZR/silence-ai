"""
AI策略生成 API
"""

from flask import Blueprint, request, jsonify
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from quant.ai.generator import ai_generator

ai_bp = Blueprint('ai', __name__)


@ai_bp.route('/api/ai/generate', methods=['POST'])
def generate_strategy():
    """生成策略代码"""
    data = request.json
    prompt = data.get('prompt', '')
    
    if not prompt:
        return jsonify({'success': False, 'error': '请输入策略需求'}), 400
    
    code, error = ai_generator.generate(prompt)
    
    if error:
        return jsonify({'success': False, 'error': error}), 500
    
    return jsonify({
        'success': True,
        'code': code,
        'prompt': prompt
    })


@ai_bp.route('/api/ai/status', methods=['GET'])
def get_status():
    """获取AI服务状态"""
    has_key = bool(ai_generator.api_key)
    return jsonify({
        'success': True,
        'available': has_key,
        'message': 'AI服务已就绪' if has_key else '请配置DeepSeek API Key',
        'guide': 'https://platform.deepseek.com 注册即送500万tokens'
    })
