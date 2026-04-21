#!/bin/bash
# MiniMax Music Web 启动脚本
# 功能：检测已运行进程并重启，确保只有一组服务实例

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$SCRIPT_DIR"
LOG_FILE="$PROJECT_DIR/logs/web_music.log"
PID_FILE="$PROJECT_DIR/web_music.pid"
PORT=5006

mkdir -p "$PROJECT_DIR/logs"

# ── 跨平台：根据端口查 PID ─
pid_by_port() {
    local port=$1
    if command -v lsof &>/dev/null; then
        lsof -t -i :$port 2>/dev/null | head -1
        return
    fi
    if command -v ss &>/dev/null; then
        ss -tlnp 2>/dev/null | grep ":$port " | grep -o 'pid=[0-9]*' | head -1 | sed 's/pid=//'
        return
    fi
}

# ── 安全终止进程 ─
kill_safe() {
    local pid=$1 name=$2
    if [ -z "$pid" ] || ! kill -0 "$pid" 2>/dev/null; then
        return
    fi
    echo "  停止旧 $name (PID: $pid)..."
    kill "$pid" 2>/dev/null
    for i in 1 2 3; do
        sleep 1
        kill -0 "$pid" 2>/dev/null || { echo "  ✅ $name 已停止"; return; }
    done
    kill -9 "$pid" 2>/dev/null
    echo "  ⚡ $name 强制终止"
}

# ── 检查并停止旧服务 ─
stop_old() {
    local pid=""
    if [ -f "$PID_FILE" ]; then
        pid=$(cat "$PID_FILE")
    fi
    if [ -z "$pid" ]; then
        pid=$(pid_by_port $PORT)
    fi
    if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then
        kill_safe "$pid" "Web Music"
    fi
    rm -f "$PID_FILE"
}

echo "🎵 MiniMax Music Web 启动"
echo "========================================"

# 停止旧进程
echo "🛑 检查旧进程..."
stop_old
sleep 1

# 检查依赖
if ! python3 -c "import flask" 2>/dev/null; then
    echo "📦 安装依赖..."
    pip3 install flask requests --break-system-packages -q 2>/dev/null
fi

# 启动服务
echo "🚀 启动 Web 服务 (端口 $PORT)..."
cd "$PROJECT_DIR"
nohup python3 "$PROJECT_DIR/app.py" >> "$LOG_FILE" 2>&1 &
NEW_PID=$!
echo $NEW_PID > "$PID_FILE"
sleep 3

if kill -0 "$NEW_PID" 2>/dev/null; then
    echo "✅ 服务启动成功 (PID: $NEW_PID)"
else
    echo "❌ 服务启动失败，请检查日志: $LOG_FILE"
    tail -10 "$LOG_FILE" 2>/dev/null
fi

echo ""
echo "========================================"
echo "✅ 服务已启动"
echo "   访问地址: http://localhost:$PORT"
echo "========================================"
