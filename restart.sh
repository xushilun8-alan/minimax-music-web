#!/bin/bash
cd /Users/xusl/openclaw_projects/web_music
lsof -ti:5006 2>/dev/null | xargs kill -9 2>/dev/null || true
sleep 1
mkdir -p logs
nohup python3 app.py > logs/app.log 2>&1 &
echo "Started with PID: $!"