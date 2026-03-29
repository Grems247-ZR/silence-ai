#!/bin/bash
cd /Users/liran/quant-ai-agent
echo "启动 Silence AI..."
python run.py &
sleep 3
echo "打开浏览器..."
open http://localhost:5001
echo "服务器已在后台运行"
echo "要停止服务器，运行: pkill -f 'python run.py'"
