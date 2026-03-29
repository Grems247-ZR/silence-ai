#!/usr/bin/env python
"""
Silence AI 操作员 - 启动脚本
"""

import sys
import asyncio
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

def run_websocket_server():
    """运行 WebSocket 服务器"""
    import asyncio
    from realtime.websocket_server import start_server
    
    asyncio.run(start_server())

def run_web_server():
    """运行 Web 服务器"""
    from web.app import app
    from config.settings import WEB_CONFIG
    
    app.run(
        host=WEB_CONFIG['host'],
        port=WEB_CONFIG.get('port', 3000),
        debug=False,
        threaded=True
    )

if __name__ == '__main__':
    print("""
    ╔═══════════════════════════════════════════════════════════╗
    ║                                                           ║
    ║   🤖 Silence AI 操作员 - 智能量化助手                      ║
    ║                                                           ║
    ║   功能:                                                   ║
    ║   • 自然语言交互                                          ║
    ║   • 自动执行交易                                          ║
    ║   • 电脑操作控制                                          ║
    ║   • 实时策略监控                                          ║
    ║                                                           ║
    ║   访问地址: http://localhost:3000/operator                 ║
    ║   WebSocket: ws://localhost:8765                          ║
    ║                                                           ║
    ╚═══════════════════════════════════════════════════════════╝
    """)
    
    # 启动 WebSocket 服务器（后台线程）
    ws_thread = threading.Thread(target=run_websocket_server, daemon=True)
    ws_thread.start()
    
    # 启动 Web 服务器（主线程）
    run_web_server()
