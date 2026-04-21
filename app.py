#!/usr/bin/env python3
"""
MiniMax Music 2.6 Web UI
运行后访问 http://localhost:5000
"""

from flask import Flask, render_template_string, request, jsonify, send_file
import requests
import os
import uuid
import time
from datetime import datetime

app = Flask(__name__)

API_KEY = "sk-cp-7-tRX462qCewqaMTQ9jQu9TnOjjCOMVCWqbxFKsDV0JO8cVwEVy7299ddC7QFyTlkYu49VSCVOW5HfT3NP56B7fbqAagAYSAl-G5_LmlxWJNlSHWXd-dpow"
API_URL = "https://api.minimaxi.com/v1/music_generation"
OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))

# 预设风格模板
PRESETS = [
    {"name": "五月天摇滚Live", "prompt": "五月天摇滚live风格演唱会版本，激昂热血，主唱阿信声线", "lyrics": "[verse]\n穿越人海只为与你相遇\n在这星空下不再分离\n等待日出光芒照亮黑暗\n[chorus]\n让我们一起飞向诺亚方舟\n承载梦想继续前行"},
    {"name": "抒情民谣", "prompt": "抒情民谣，木吉他伴奏，温暖清新", "lyrics": "[verse]\n月光洒在窗台上\n思念随风飘向远方\n[chorus]\n你是我心中的光"},
    {"name": "电子舞曲", "prompt": "电子舞曲，节奏强劲，合成器音色", "lyrics": "[verse]\n灯光闪烁舞池中央\n我们一起疯狂\n[chorus]\n今夜不眠"},
    {"name": "中国风", "prompt": "中国风古筝伴奏，优雅古典", "lyrics": "[verse]\n山水画卷中\n墨香染宣纸\n[chorus]\n千古风流人物"},
]

HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>MiniMax Music 2.6 生成器</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #1a1a2e; color: #eee; min-height: 100vh; padding: 20px; }
        .container { max-width: 900px; margin: 0 auto; }
        h1 { text-align: center; color: #00d4ff; margin-bottom: 30px; font-size: 2em; }
        .card { background: #16213e; border-radius: 16px; padding: 24px; margin-bottom: 20px; box-shadow: 0 4px 20px rgba(0,0,0,0.3); }
        .presets { display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 20px; }
        .preset-btn { background: #0f3460; border: none; color: #00d4ff; padding: 10px 16px; border-radius: 8px; cursor: pointer; font-size: 14px; transition: all 0.3s; }
        .preset-btn:hover { background: #00d4ff; color: #1a1a2e; }
        label { display: block; margin-bottom: 8px; color: #00d4ff; font-weight: 500; }
        textarea, input { width: 100%; background: #0f3460; border: 1px solid #1a4a7a; color: #fff; padding: 12px; border-radius: 8px; font-size: 14px; margin-bottom: 16px; }
        textarea { min-height: 150px; resize: vertical; font-family: monospace; }
        textarea:focus, input:focus { outline: none; border-color: #00d4ff; }
        .btn { background: linear-gradient(135deg, #00d4ff, #0066ff); border: none; color: #fff; padding: 14px 32px; border-radius: 8px; font-size: 16px; cursor: pointer; width: 100%; transition: all 0.3s; font-weight: bold; }
        .btn:hover { transform: translateY(-2px); box-shadow: 0 4px 15px rgba(0,212,255,0.4); }
        .btn:disabled { background: #333; cursor: not-allowed; transform: none; }
        .status { text-align: center; padding: 20px; margin-top: 20px; border-radius: 8px; display: none; }
        .status.loading { background: #1a4a7a; display: block; }
        .status.success { background: #0a4a2a; display: block; }
        .status.error { background: #4a1a1a; display: block; }
        .spinner { width: 40px; height: 40px; border: 4px solid #333; border-top-color: #00d4ff; border-radius: 50%; animation: spin 1s linear infinite; margin: 0 auto 15px; }
        @keyframes spin { to { transform: rotate(360deg); } }
        .result { margin-top: 20px; text-align: center; }
        .result audio { width: 100%; margin-top: 15px; }
        .result h3 { color: #00d4ff; margin-bottom: 10px; }
        .info { font-size: 12px; color: #888; margin-top: 8px; }
        .lyrics-hint { font-size: 12px; color: #666; margin-top: -12px; margin-bottom: 16px; }
    </style>
</head>
<body>
    <div class="container">
        <h1>🎵 MiniMax Music 2.6 生成器</h1>
        
        <div class="card">
            <label>快速模板</label>
            <div class="presets">
                {% for preset in presets %}
                <button class="preset-btn" onclick="loadPreset('{{ loop.index0 }}')">{{ preset.name }}</button>
                {% endfor %}
            </div>
            
            <form id="musicForm">
                <label for="prompt">音乐风格描述</label>
                <input type="text" id="prompt" name="prompt" placeholder="例如: 五月天摇滚live风格演唱会版本，激昂热血" required>
                
                <label for="lyrics">歌词</label>
                <textarea id="lyrics" name="lyrics" placeholder="[verse]
穿越人海只为与你相遇
在这星空下不再分离
[chorus]
让我们一起飞向诺亚方舟" required></textarea>
                <div class="lyrics-hint">支持标签: [verse] 主歌, [chorus] 副歌, [bridge] 桥段, [outro] 尾奏</div>
                
                <button type="submit" class="btn" id="submitBtn">🎵 生成音乐</button>
            </form>
            
            <div class="status" id="status">
                <div class="spinner"></div>
                <div id="statusText">正在生成，请稍候...</div>
                <div class="info" id="statusInfo">首次生成可能需要15-30秒</div>
            </div>
            
            <div class="result" id="result"></div>
        </div>
    </div>

    <script>
        const presets = {{ presets|tojson }};
        
        function loadPreset(index) {
            const preset = presets[index];
            document.getElementById('prompt').value = preset.prompt;
            document.getElementById('lyrics').value = preset.lyrics;
        }
        
        document.getElementById('musicForm').addEventListener('submit', async (e) => {
            e.preventDefault();
            
            const btn = document.getElementById('submitBtn');
            const status = document.getElementById('status');
            const statusText = document.getElementById('statusText');
            const statusInfo = document.getElementById('statusInfo');
            const result = document.getElementById('result');
            
            btn.disabled = true;
            status.className = 'status loading';
            statusText.textContent = '正在生成音乐...';
            statusInfo.textContent = '请耐心等待，AI作曲需要一定时间';
            result.innerHTML = '';
            
            const formData = {
                prompt: document.getElementById('prompt').value,
                lyrics: document.getElementById('lyrics').value
            };
            
            try {
                const response = await fetch('/generate', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(formData)
                });
                
                const data = await response.json();
                
                if (data.success) {
                    status.className = 'status success';
                    statusText.textContent = '✅ 生成成功!';
                    statusInfo.textContent = `时长: ${data.duration.toFixed(1)}秒 | 耗时: ${data.elapsed.toFixed(1)}秒`;
                    result.innerHTML = `
                        <h3>🎉 音乐已生成</h3>
                        <audio controls src="/play/${data.filename}">
                            您的浏览器不支持音频播放
                        </audio>
                        <div class="info">文件: ${data.filename}</div>
                    `;
                } else {
                    status.className = 'status error';
                    statusText.textContent = '❌ 生成失败';
                    statusInfo.textContent = data.error;
                }
            } catch (err) {
                status.className = 'status error';
                statusText.textContent = '❌ 网络错误';
                statusInfo.textContent = err.message;
            }
            
            btn.disabled = false;
        });
    </script>
</body>
</html>
'''

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE, presets=PRESETS)

@app.route('/generate', methods=['POST'])
def generate():
    data = request.json
    prompt = data.get('prompt', '')
    lyrics = data.get('lyrics', '')
    
    if not prompt or not lyrics:
        return jsonify({"success": False, "error": "缺少参数"})
    
    start_time = time.time()
    
    try:
        response = requests.post(
            API_URL,
            headers={
                "Authorization": f"Bearer {API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model": "music-2.6",
                "prompt": prompt,
                "lyrics": lyrics
            },
            timeout=300
        )
        
        result = response.json()
        
        if result.get("base_resp", {}).get("status_code") == 0:
            audio_hex = result["data"]["audio"]
            audio_bytes = bytes.fromhex(audio_hex)
            
            filename = f"music_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}.mp3"
            filepath = os.path.join(OUTPUT_DIR, filename)
            
            with open(filepath, "wb") as f:
                f.write(audio_bytes)
            
            elapsed = time.time() - start_time
            duration = result["extra_info"]["music_duration"] / 1000
            
            return jsonify({
                "success": True,
                "filename": filename,
                "duration": duration,
                "elapsed": elapsed
            })
        else:
            return jsonify({
                "success": False,
                "error": result.get("base_resp", {}).get("status_msg", "未知错误")
            })
            
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})

@app.route('/play/<filename>')
def play(filename):
    filepath = os.path.join(OUTPUT_DIR, filename)
    if os.path.exists(filepath):
        return send_file(filepath, mimetype='audio/mpeg')
    return "File not found", 404

if __name__ == '__main__':
    print("\n" + "="*50)
    print("🎵 MiniMax Music 2.6 Web UI 已启动")
    print("🌐 访问地址: http://localhost:5000")
    print("="*50 + "\n")
    app.run(host='0.0.0.0', port=5006, debug=False)
