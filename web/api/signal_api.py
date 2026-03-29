"""
信号推送 API
"""

from flask import Blueprint, request, jsonify, session
from flask_socketio import SocketIO, emit
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from quant.signal_pusher import signal_pusher, signal_monitor

signal_bp = Blueprint('signal', __name__)

# SocketIO 实例（需要在 app.py 中初始化）
socketio = None


def init_socketio(app):
    """初始化 SocketIO"""
    global socketio
    socketio = SocketIO(app, cors_allowed_origins="*")
    return socketio


@signal_bp.route('/api/signal/config/email', methods=['POST'])
def config_email():
    """配置邮件推送"""
    data = request.json
    smtp_server = data.get('smtp_server', 'smtp.gmail.com')
    smtp_port = data.get('smtp_port', 587)
    username = data.get('username')
    password = data.get('password')
    receivers = data.get('receivers', [])
    
    if not username or not password or not receivers:
        return jsonify({'error': '请填写完整信息'}), 400
    
    signal_pusher.configure_email(smtp_server, smtp_port, username, password, receivers)
    
    # 测试邮件
    success = signal_pusher.test_email()
    
    return jsonify({
        'success': success,
        'message': '邮件配置成功' if success else '邮件配置成功但测试失败，请检查配置'
    })


@signal_bp.route('/api/signal/config/webhook', methods=['POST'])
def config_webhook():
    """配置 Webhook 推送"""
    data = request.json
    url = data.get('url')
    headers = data.get('headers', {})
    
    if not url:
        return jsonify({'error': '请填写 Webhook URL'}), 400
    
    signal_pusher.configure_webhook(url, headers)
    
    return jsonify({
        'success': True,
        'message': 'Webhook 配置成功'
    })


@signal_bp.route('/api/signal/config/websocket', methods=['GET'])
def websocket_info():
    """获取 WebSocket 连接信息"""
    return jsonify({
        'success': True,
        'url': 'ws://' + request.host + '/socket.io/',
        'message': '使用 SocketIO 客户端连接'
    })


@signal_bp.route('/api/signal/history', methods=['GET'])
def get_signal_history():
    """获取信号历史"""
    limit = request.args.get('limit', 20, type=int)
    history = signal_pusher.get_history(limit)
    return jsonify({
        'success': True,
        'signals': history
    })


@signal_bp.route('/api/signal/monitor/start', methods=['POST'])
def start_monitor():
    """启动信号监控"""
    interval = request.json.get('interval', 10)
    signal_monitor.start_monitoring(interval)
    return jsonify({
        'success': True,
        'message': f'信号监控已启动，检查间隔 {interval} 秒'
    })


@signal_bp.route('/api/signal/monitor/stop', methods=['POST'])
def stop_monitor():
    """停止信号监控"""
    signal_monitor.stop_monitoring()
    return jsonify({
        'success': True,
        'message': '信号监控已停止'
    })


@signal_bp.route('/api/signal/monitor/status', methods=['GET'])
def monitor_status():
    """获取监控状态"""
    return jsonify({
        'success': True,
        'running': signal_monitor.monitoring
    })


@signal_bp.route('/api/signal/test', methods=['POST'])
def test_signal():
    """测试推送信号"""
    data = request.json
    signal = {
        'symbol': data.get('symbol', 'TEST'),
        'name': data.get('name', '测试股票'),
        'action': data.get('action', 'BUY'),
        'price': data.get('price', 100),
        'reason': data.get('reason', '测试信号'),
        'timestamp': data.get('timestamp', datetime.now().isoformat()),
        'strategy': data.get('strategy', '测试策略')
    }
    
    results = signal_pusher.push_signal(signal)
    
    return jsonify({
        'success': True,
        'results': results,
        'signal': signal
    })
