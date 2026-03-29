#!/bin/bash
echo "停止 Silence AI..."
pkill -9 -f "python.*run.py"
pkill -9 -f "flask"
sleep 2

echo "启动 Silence AI..."
cd /Users/liran/quant-ai-agent
source venv/bin/activate
python run.py &
sleep 3

echo "✅ Silence AI 已启动"
echo "访问地址: http://localhost:8080"
