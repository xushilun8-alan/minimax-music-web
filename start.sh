#!/bin/bash
cd "$(dirname "$0")"
echo "🎵 启动 MiniMax Music Web UI..."
echo "🌐 访问地址: http://localhost:5006"
echo "按 Ctrl+C 停止服务"
echo ""
python3 app.py
