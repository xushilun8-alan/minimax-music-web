#!/bin/bash
# MiniMax Music Web 停止脚本

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$SCRIPT_DIR"
PID_FILE="$PROJECT_DIR/web_music.pid"
PORT=5006

kill_safe() {
    local pid=$1 name=$2
    if [ -z "$pid" ] || ! kill -0 "$pid" 2>/dev/null; then
        echo "  ⚠️  $name 未运行"
        return
    fi
    echo "  停止 $name (PID: $pid)..."
    kill "$pid" 2>/dev/null
    for i in 1 2 3; do
        sleep 1
        kill -0 "$pid" 2>/dev/null || { echo "  ✅ $name 已停止"; return; }
    done
    kill -9 "$pid" 2>/dev/null
    echo "  ⚡ $name 强制终止 (PID: $pid)"
}

echo "🛑 停止 MiniMax Music Web 服务..."
echo "========================================"

# 读 PID 文件
PID=""
[ -f "$PID_FILE" ] && PID=$(cat "$PID_FILE")

# 尝试停止
kill_safe "$PID" "Web Music (5006)"

# 兜底：用端口查找
if command -v lsof &>/dev/null; then
    EXTRA=$(lsof -t -i :$PORT 2>/dev/null)
    for pid in $EXTRA; do
        echo "  🧹 清理端口占用进程 (PID: $pid)..."
        kill -9 "$pid" 2>/dev/null
    done
fi

# 兜底：用 ps 查找残留
for proc in app.py web_music; do
    EXTRA=$(ps aux 2>/dev/null | grep -i "$proc" | grep -v grep | awk '{print $2}')
    for pid in $EXTRA; do
        echo "  🧹 清理残留进程 (PID: $pid)..."
        kill -9 "$pid" 2>/dev/null
    done
done

rm -f "$PID_FILE"
echo "========================================"
echo "✅ 所有服务已停止"
