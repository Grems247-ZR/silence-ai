#!/usr/bin/env python
"""
Silence AI 启动脚本
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from web.app import app
from config import WEB_CONFIG

if __name__ == '__main__':
    print("""
    ╔═══════════════════════════════════════════════════════════╗
    ║                                                           ║
    ║   🤖 Silence AI - 智能量化交易平台                        ║
    ║                                                           ║
    ║   正在启动...                                             ║
    ║                                                           ║
    ║   访问地址: http://{}:{}                     ║
    ║                                                           ║
    ╚═══════════════════════════════════════════════════════════╝
    """.format(WEB_CONFIG['host'], WEB_CONFIG['port']))
    
    app.run(
        host=WEB_CONFIG['host'],
        port=WEB_CONFIG['port'],
        debug=WEB_CONFIG['debug']
    )
