#!/usr/bin/env python3
"""
MiniMax Music 2.6 Web UI
支持模板管理的音乐生成工具
"""

from flask import Flask, render_template_string, request, jsonify, send_file
import requests
import os
import uuid
import time
import sqlite3
from datetime import datetime

app = Flask(__name__)

# 配置
API_KEY = "sk-cp-7-tRX462qCewqaMTQ9jQu9TnOjjCOMVCWqbxFKsDV0JO8cVwEVy7299ddC7QFyTlkYu49VSCVOW5HfT3NP56B7fbqAagAYSAl-G5_LmlxWJNlSHWXd-dpow"
API_URL = "https://api.minimaxi.com/v1/music_generation"
OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(OUTPUT_DIR, "templates.db")
PID_FILE = os.path.join(OUTPUT_DIR, "web_music.pid")
PORT = 5006

# 歌词标签
LYRICS_TAGS = [
    ("Intro", "前奏"),
    ("Verse", "主歌"),
    ("Pre Chorus", "前副歌"),
    ("Chorus", "副歌"),
    ("Interlude", "间奏"),
    ("Bridge", "桥段"),
    ("Outro", "尾奏"),
    ("Post Chorus", "后副歌"),
    ("Transition", "过渡"),
    ("Break", "Break"),
    ("Hook", "Hook"),
    ("Build Up", "渐强"),
    ("Inst", "纯音乐"),
    ("Solo", "Solo"),
]

# 默认预设
DEFAULT_PRESETS = [
    {
        "name": "五月天摇滚Live",
        "prompt": "五月天摇滚live风格演唱会版本，激昂热血，主唱阿信声线",
        "lyrics": "[Verse]\n穿越人海只为与你相遇\n在这星空下不再分离\n\n[Chorus]\n让我们一起飞向诺亚方舟\n承载梦想继续前行",
        "tags": "摇滚,live"
    },
]

# ========== 数据库操作 ==========

def get_db():
    """获取数据库连接"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """初始化数据库"""
    with get_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS templates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                prompt TEXT NOT NULL,
                lyrics TEXT NOT NULL,
                tags TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cursor = db.execute("SELECT COUNT(*) as cnt FROM templates")
        if cursor.fetchone()["cnt"] == 0:
            for preset in DEFAULT_PRESETS:
                db.execute(
                    "INSERT INTO templates (name, prompt, lyrics, tags) VALUES (?, ?, ?, ?)",
                    (preset["name"], preset["prompt"], preset["lyrics"], preset["tags"])
                )

@app.route('/api/templates', methods=['GET'])
def get_templates():
    """获取所有模板"""
    try:
        with get_db() as db:
            templates = db.execute(
                "SELECT * FROM templates ORDER BY updated_at DESC"
            ).fetchall()
            return jsonify({
                "success": True,
                "templates": [dict(t) for t in templates]
            })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})

@app.route('/api/templates', methods=['POST'])
def create_template():
    """创建模板"""
    try:
        data = request.json
        name = data.get('name', '').strip()
        prompt = data.get('prompt', '').strip()
        lyrics = data.get('lyrics', '').strip()
        tags = data.get('tags', '').strip()
        
        if not name or not prompt or not lyrics:
            return jsonify({"success": False, "error": "名称、风格描述、歌词不能为空"})
        
        with get_db() as db:
            cursor = db.execute(
                "INSERT INTO templates (name, prompt, lyrics, tags) VALUES (?, ?, ?, ?)",
                (name, prompt, lyrics, tags)
            )
            template_id = cursor.lastrowid
            
        return jsonify({
            "success": True,
            "id": template_id,
            "message": "模板创建成功"
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})

@app.route('/api/templates/<int:template_id>', methods=['PUT'])
def update_template(template_id):
    """更新模板"""
    try:
        data = request.json
        name = data.get('name', '').strip()
        prompt = data.get('prompt', '').strip()
        lyrics = data.get('lyrics', '').strip()
        tags = data.get('tags', '').strip()
        
        if not name or not prompt or not lyrics:
            return jsonify({"success": False, "error": "名称、风格描述、歌词不能为空"})
        
        with get_db() as db:
            db.execute(
                """UPDATE templates 
                   SET name=?, prompt=?, lyrics=?, tags=?, updated_at=CURRENT_TIMESTAMP
                   WHERE id=?""",
                (name, prompt, lyrics, tags, template_id)
            )
            
        return jsonify({
            "success": True,
            "message": "模板更新成功"
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})

@app.route('/api/templates/<int:template_id>', methods=['DELETE'])
def delete_template(template_id):
    """删除模板"""
    try:
        with get_db() as db:
            db.execute("DELETE FROM templates WHERE id=?", (template_id,))
        return jsonify({"success": True, "message": "模板已删除"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})

# ========== 音乐生成 ==========

@app.route('/generate', methods=['POST'])
def generate():
    """生成音乐"""
    data = request.json
    prompt = data.get('prompt', '')
    lyrics = data.get('lyrics', '')
    is_instrumental = data.get('is_instrumental', False)
    aigc_watermark = data.get('aigc_watermark', False)
    audio_setting = data.get('audio_setting', {})
    
    if not prompt:
        return jsonify({"success": False, "error": "缺少风格描述"})
    if not is_instrumental and not lyrics:
        return jsonify({"success": False, "error": "缺少歌词"})
    
    start_time = time.time()
    
    payload = {
        "model": "music-2.6",
        "prompt": prompt,
        "is_instrumental": is_instrumental,
        "aigc_watermark": aigc_watermark,
    }
    if not is_instrumental:
        payload["lyrics"] = lyrics
    if audio_setting:
        payload["audio_setting"] = audio_setting
    
    try:
        response = requests.post(
            API_URL,
            headers={
                "Authorization": f"Bearer {API_KEY}",
                "Content-Type": "application/json"
            },
            json=payload,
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
    """播放音乐"""
    filepath = os.path.join(OUTPUT_DIR, filename)
    if os.path.exists(filepath):
        return send_file(filepath, mimetype='audio/mpeg')
    return "File not found", 404

@app.route('/api/music/list', methods=['GET'])
def list_music():
    """获取音乐列表"""
    try:
        files = []
        if os.path.exists(OUTPUT_DIR):
            for f in os.listdir(OUTPUT_DIR):
                if f.endswith('.mp3') or f.endswith('.wav') or f.endswith('.pcm'):
                    filepath = os.path.join(OUTPUT_DIR, f)
                    stat = os.stat(filepath)
                    files.append({
                        "name": f,
                        "size": stat.st_size,
                        "created": stat.st_ctime,
                        "modified": stat.st_mtime
                    })
        files.sort(key=lambda x: x["created"], reverse=True)
        return jsonify({"success": True, "files": files})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})

@app.route('/api/music/rename', methods=['POST'])
def rename_music():
    """重命名音乐文件"""
    try:
        data = request.json
        old_name = data.get('old_name', '').strip()
        new_name = data.get('new_name', '').strip()
        
        if not old_name or not new_name:
            return jsonify({"success": False, "error": "文件名不能为空"})
        
        old_path = os.path.join(OUTPUT_DIR, old_name)
        new_path = os.path.join(OUTPUT_DIR, new_name)
        
        if not os.path.exists(old_path):
            return jsonify({"success": False, "error": "文件不存在"})
        if os.path.exists(new_path):
            return jsonify({"success": False, "error": "目标文件名已存在"})
        
        os.rename(old_path, new_path)
        return jsonify({"success": True, "message": "重命名成功"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})

@app.route('/api/music/delete', methods=['POST'])
def delete_music():
    """删除音乐文件"""
    try:
        data = request.json
        filename = data.get('filename', '').strip()
        
        if not filename:
            return jsonify({"success": False, "error": "文件名不能为空"})
        
        filepath = os.path.join(OUTPUT_DIR, filename)
        
        if not os.path.exists(filepath):
            return jsonify({"success": False, "error": "文件不存在"})
        
        os.remove(filepath)
        return jsonify({"success": True, "message": "删除成功"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})

@app.route('/download/<filename>')
def download(filename):
    """下载音乐文件"""
    filepath = os.path.join(OUTPUT_DIR, filename)
    if os.path.exists(filepath):
        return send_file(filepath, as_attachment=True)
    return "File not found", 404

@app.route('/')
def index():
    """主页"""
    return render_template_string(HTML_TEMPLATE, tags=LYRICS_TAGS)

HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>MiniMax Music 2.6 生成器</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%); color: #eee; min-height: 100vh; padding: 20px; }
        .container { max-width: 1000px; margin: 0 auto; }
        h1 { text-align: center; color: #00d4ff; margin-bottom: 30px; font-size: 2em; text-shadow: 0 0 20px rgba(0,212,255,0.3); }
        .card { background: #16213e; border-radius: 16px; padding: 24px; margin-bottom: 20px; box-shadow: 0 4px 20px rgba(0,0,0,0.3); }
        .section-title { color: #00d4ff; font-size: 1.1em; margin-bottom: 12px; display: flex; align-items: center; gap: 8px; }
        
        /* 模板管理 */
        .template-bar { display: flex; gap: 10px; margin-bottom: 15px; flex-wrap: wrap; }
        .template-select { flex: 1; min-width: 200px; background: #0f3460; border: 1px solid #1a4a7a; color: #fff; padding: 10px; border-radius: 8px; font-size: 14px; }
        .btn { background: linear-gradient(135deg, #00d4ff, #0066ff); border: none; color: #fff; padding: 10px 20px; border-radius: 8px; cursor: pointer; font-size: 14px; transition: all 0.3s; font-weight: 500; }
        .btn:hover { transform: translateY(-2px); box-shadow: 0 4px 15px rgba(0,212,255,0.4); }
        .btn:disabled { background: #333; cursor: not-allowed; transform: none; }
        .btn-danger { background: linear-gradient(135deg, #ff4757, #c0392b); }
        .btn-success { background: linear-gradient(135deg, #2ecc71, #27ae60); }
        .btn-warning { background: linear-gradient(135deg, #f39c12, #e67e22); }
        
        /* 标签 */
        .tags-display { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }
        .tag-item { background: #0f3460; color: #00d4ff; padding: 4px 10px; border-radius: 12px; font-size: 12px; }
        
        /* 歌词标签 */
        .lyrics-tags { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 12px; }
        .tag-btn { background: #0a2540; border: 1px solid #1a4a7a; color: #88c8ff; padding: 6px 12px; border-radius: 6px; cursor: pointer; font-size: 12px; transition: all 0.2s; }
        .tag-btn:hover { background: #1a4a7a; color: #fff; }
        
        /* 表单 */
        label { display: block; margin-bottom: 8px; color: #00d4ff; font-weight: 500; }
        .textarea-container { position: relative; margin-bottom: 16px; }
        textarea { width: 100%; min-height: 200px; background: #0f3460; border: 1px solid #1a4a7a; color: #fff; padding: 12px; border-radius: 8px; font-size: 14px; resize: vertical; font-family: monospace; line-height: 1.6; }
        textarea:focus { outline: none; border-color: #00d4ff; }
        .char-counter { position: absolute; bottom: 8px; right: 12px; font-size: 12px; color: #666; }
        .char-counter.warning { color: #f39c12; }
        .char-counter.error { color: #ff4757; font-weight: bold; }
        input[type="text"] { width: 100%; background: #0f3460; border: 1px solid #1a4a7a; color: #fff; padding: 12px; border-radius: 8px; font-size: 14px; margin-bottom: 16px; }
        input:focus { outline: none; border-color: #00d4ff; }
        
        .submit-btn { background: linear-gradient(135deg, #00d4ff, #0066ff); border: none; color: #fff; padding: 16px 32px; border-radius: 8px; font-size: 18px; cursor: pointer; width: 100%; transition: all 0.3s; font-weight: bold; }
        .submit-btn:hover { transform: translateY(-2px); box-shadow: 0 4px 20px rgba(0,212,255,0.5); }
        .submit-btn:disabled { background: #333; cursor: not-allowed; }
        
        /* 状态 */
        .status { text-align: center; padding: 20px; margin-top: 20px; border-radius: 8px; display: none; }
        .status.loading { background: #1a4a7a; display: block; }
        .status.success { background: #0a4a2a; display: block; }
        .status.error { background: #4a1a1a; display: block; }
        .spinner { width: 40px; height: 40px; border: 4px solid #333; border-top-color: #00d4ff; border-radius: 50%; animation: spin 1s linear infinite; margin: 0 auto 15px; }
        @keyframes spin { to { transform: rotate(360deg); } }
        .result { margin-top: 20px; text-align: center; }
        .result audio { width: 100%; max-width: 600px; margin-top: 15px; }
        
        /* 模态框 */
        .modal { display: none; position: fixed; top: 0; left: 0; width: 100%; height: 100%; background: rgba(0,0,0,0.8); z-index: 1000; align-items: center; justify-content: center; }
        .modal.active { display: flex; }
        .modal-content { background: #16213e; border-radius: 16px; padding: 30px; max-width: 500px; width: 90%; max-height: 90vh; overflow-y: auto; }
        .modal-title { color: #00d4ff; font-size: 1.3em; margin-bottom: 20px; }
        .modal-buttons { display: flex; gap: 10px; justify-content: flex-end; margin-top: 20px; }
        
        /* 音乐列表 */
        .main-layout { display: grid; grid-template-columns: 1fr 380px; gap: 20px; }
        .music-list-card { background: #16213e; border-radius: 16px; padding: 20px; box-shadow: 0 4px 20px rgba(0,0,0,0.3); max-height: calc(100vh - 120px); overflow-y: auto; position: sticky; top: 20px; }
        .music-list-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 15px; }
        .music-item { background: #0f3460; border-radius: 10px; padding: 12px 15px; margin-bottom: 10px; display: flex; align-items: center; gap: 10px; flex-direction: column; }
        .music-item:hover { background: #1a4a7a; }
        .music-item.playing { border: 1px solid #00d4ff; }
        .music-info { width: 100%; display: flex; align-items: center; gap: 10px; }
        .music-name { font-size: 13px; color: #fff; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; flex: 1; }
        .music-meta { font-size: 11px; color: #888; margin-top: 3px; width: 100%; }
        .music-actions { display: flex; gap: 6px; }
        .music-actions button { background: none; border: none; color: #00d4ff; cursor: pointer; font-size: 14px; padding: 4px 6px; border-radius: 4px; transition: all 0.2s; }
        .music-actions button:hover { background: rgba(0,212,255,0.2); }
        .music-actions .delete-btn { color: #ff4757; }
        .music-actions .delete-btn:hover { background: rgba(255,71,87,0.2); }
        .empty-list { text-align: center; color: #666; padding: 40px 20px; font-size: 14px; }
        .rename-input { background: #0a2540; border: 1px solid #00d4ff; color: #fff; padding: 6px 10px; border-radius: 6px; font-size: 13px; width: 100%; }
        .progress-bar { width: 100%; height: 4px; background: #333; border-radius: 2px; margin-top: 8px; cursor: pointer; }
        .progress-fill { height: 100%; background: #00d4ff; border-radius: 2px; width: 0%; transition: width 0.1s; }
        .time-display { font-size: 11px; color: #888; margin-top: 2px; }
        
        @media (max-width: 900px) {
            .main-layout { grid-template-columns: 1fr; }
            .music-list-card { position: static; max-height: 400px; }
        }
            .container { padding: 10px; }
            .card { padding: 16px; }
            h1 { font-size: 1.5em; }
            textarea { min-height: 150px; }
            .template-bar { flex-direction: column; }
            .btn { width: 100%; text-align: center; }
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🎵 MiniMax Music 2.6 生成器</h1>
        
        <div class="main-layout">
            <div class="left-column">
        <!-- 模板管理 -->
        <div class="card">
            <div class="section-title">📋 模板管理</div>
            <div class="template-bar">
                <select id="templateSelect" class="template-select">
                    <option value="">-- 选择模板 --</option>
                </select>
                <button class="btn" onclick="loadTemplate()">📥 加载</button>
                <button class="btn btn-success" onclick="openCreateModal()">➕ 新建</button>
                <button class="btn btn-warning" onclick="openEditModal()">✏️ 编辑</button>
                <button class="btn btn-danger" onclick="confirmDelete()">🗑️ 删除</button>
            </div>
            <div>
                <label>标签分类</label>
                <input type="text" id="tagsInput" placeholder="输入标签，用逗号分隔，如: 摇滚,live,热血" onkeyup="updateTagsDisplay()">
                <div id="tagsDisplay" class="tags-display"></div>
            </div>
        </div>
        
        <!-- 音乐生成 -->
        <div class="card">
            <div class="section-title">🎼 音乐创作</div>
            
            <label for="prompt">音乐风格描述</label>
            <div class="textarea-container">
                <textarea id="prompt" name="prompt" placeholder="例如: 五月天摇滚live风格演唱会版本，激昂热血，主唱阿信声线" maxlength="2000" oninput="updateCharCounter('prompt')"></textarea>
                <div id="promptCounter" class="char-counter">0 / 2000</div>
            </div>
            
            <label>歌词 <span style="color:#888;font-weight:normal">(点击标签快捷添加)</span></label>
            <div class="lyrics-tags">
                {% for tag, desc in tags %}
                <button class="tag-btn" onclick="insertLyricsTag('[{{ tag }}]')" title="{{ desc }}">[{{ tag }}]</button>
                {% endfor %}
            </div>
            <div class="textarea-container">
                <textarea id="lyrics" name="lyrics" placeholder="[Verse]
穿越人海只为与你相遇
在这星空下不再分离

[Chorus]
让我们一起飞向诺亚方舟
承载梦想继续前行" maxlength="5000" oninput="updateCharCounter('lyrics')"></textarea>
                <div id="lyricsCounter" class="char-counter">0 / 5000</div>
            </div>
            
            <label>
                <input type="checkbox" id="isInstrumental" onchange="toggleLyricsRequired()"> 纯音乐模式 (无人声)
            </label>
            
            <div style="margin: 15px 0; padding: 15px; background: #0a2540; border-radius: 8px;">
                <div style="color: #00d4ff; font-size: 14px; margin-bottom: 12px;">🎛️ 音频输出配置</div>
                <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px;">
                    <div>
                        <label style="font-size: 12px; color: #88c8ff;">采样率</label>
                        <select id="sampleRate" style="width:100%; background:#0f3460; border:1px solid #1a4a7a; color:#fff; padding:8px; border-radius:6px;">
                            <option value="16000">16000</option>
                            <option value="24000">24000</option>
                            <option value="32000">32000</option>
                            <option value="44100" selected>44100</option>
                        </select>
                    </div>
                    <div>
                        <label style="font-size: 12px; color: #88c8ff;">比特率</label>
                        <select id="bitrate" style="width:100%; background:#0f3460; border:1px solid #1a4a7a; color:#fff; padding:8px; border-radius:6px;">
                            <option value="32000">32k</option>
                            <option value="64000">64k</option>
                            <option value="128000">128k</option>
                            <option value="256000" selected>256k</option>
                        </select>
                    </div>
                    <div>
                        <label style="font-size: 12px; color: #88c8ff;">格式</label>
                        <select id="audioFormat" style="width:100%; background:#0f3460; border:1px solid #1a4a7a; color:#fff; padding:8px; border-radius:6px;">
                            <option value="mp3" selected>mp3</option>
                            <option value="wav">wav</option>
                            <option value="pcm">pcm</option>
                        </select>
                    </div>
                </div>
                <div style="margin-top: 10px;">
                    <label style="font-size: 12px; color: #88c8ff;">
                        <input type="checkbox" id="aigcWatermark"> 添加AI生成水印 (非流式模式)
                    </label>
                </div>
            </div>
            
            <button type="submit" class="submit-btn" id="submitBtn" onclick="generateMusic()">
                🎵 生成音乐
            </button>
            
            <div class="status" id="status">
                <div class="spinner"></div>
                <div id="statusText">正在生成，请稍候...</div>
                <div id="statusInfo">首次生成可能需要15-30秒</div>
            </div>
            
            <div class="result" id="result"></div>
        </div>
        </div>
        
        <!-- 音乐列表 -->
        <div class="music-list-card">
            <div class="music-list-header">
                <div class="section-title">📁 音乐列表</div>
                <button class="btn" onclick="loadMusicList()" style="padding:6px 12px;font-size:12px;">🔄 刷新</button>
            </div>
            <div id="musicList"></div>
        </div>
    </div>
    </div>
    
    <!-- 创建/编辑模板模态框 -->
    <div class="modal" id="templateModal">
        <div class="modal-content">
            <div class="modal-title" id="modalTitle">新建模板</div>
            <input type="hidden" id="editTemplateId">
            
            <label for="templateName">模板名称</label>
            <input type="text" id="templateName" placeholder="例如: 我的摇滚模板">
            
            <label for="templatePrompt">音乐风格描述</label>
            <textarea id="templatePrompt" style="min-height:100px" placeholder="描述音乐风格..."></textarea>
            
            <label for="templateLyrics">歌词</label>
            <textarea id="templateLyrics" style="min-height:150px" placeholder="歌词内容..."></textarea>
            
            <label for="templateTags">标签 (逗号分隔)</label>
            <input type="text" id="templateTags" placeholder="摇滚,live">
            
            <div class="modal-buttons">
                <button class="btn" onclick="closeModal()">取消</button>
                <button class="btn btn-success" onclick="saveTemplate()">💾 保存</button>
            </div>
        </div>
    </div>
    
    <!-- 删除确认模态框 -->
    <div class="modal" id="deleteModal">
        <div class="modal-content">
            <div class="modal-title">⚠️ 确认删除</div>
            <p style="margin: 20px 0; color: #ff6b6b;">确定要删除模板 "<span id="deleteTemplateName"></span>" 吗？此操作不可恢复。</p>
            <div class="modal-buttons">
                <button class="btn" onclick="closeDeleteModal()">取消</button>
                <button class="btn btn-danger" onclick="deleteTemplate()">🗑️ 删除</button>
            </div>
        </div>
    </div>

    <script>
        let currentTemplates = [];
        let currentDeleteId = null;
        
        document.addEventListener('DOMContentLoaded', () => { loadTemplates(); });
        
        async function loadTemplates() {
            try {
                const res = await fetch('/api/templates');
                const data = await res.json();
                if (data.success) {
                    currentTemplates = data.templates;
                    renderTemplateOptions();
                }
            } catch (err) { console.error('加载模板失败:', err); }
        }
        
        function renderTemplateOptions() {
            const select = document.getElementById('templateSelect');
            select.innerHTML = '<option value="">-- 选择模板 --</option>';
            currentTemplates.forEach(t => {
                const opt = document.createElement('option');
                opt.value = t.id;
                opt.textContent = t.name + (t.tags ? ` [${t.tags}]` : '');
                select.appendChild(opt);
            });
        }
        
        function loadTemplate() {
            const id = document.getElementById('templateSelect').value;
            if (!id) { alert('请选择模板'); return; }
            const template = currentTemplates.find(t => t.id == id);
            if (template) {
                document.getElementById('prompt').value = template.prompt;
                document.getElementById('lyrics').value = template.lyrics;
                document.getElementById('tagsInput').value = template.tags || '';
                updateCharCounter('prompt');
                updateCharCounter('lyrics');
                updateTagsDisplay();
            }
        }
        
        function openCreateModal() {
            document.getElementById('modalTitle').textContent = '➕ 新建模板';
            document.getElementById('editTemplateId').value = '';
            document.getElementById('templateName').value = '';
            document.getElementById('templatePrompt').value = document.getElementById('prompt').value;
            document.getElementById('templateLyrics').value = document.getElementById('lyrics').value;
            document.getElementById('templateTags').value = document.getElementById('tagsInput').value;
            document.getElementById('templateModal').classList.add('active');
        }
        
        function openEditModal() {
            const id = document.getElementById('templateSelect').value;
            if (!id) { alert('请选择要编辑的模板'); return; }
            const template = currentTemplates.find(t => t.id == id);
            if (template) {
                document.getElementById('modalTitle').textContent = '✏️ 编辑模板';
                document.getElementById('editTemplateId').value = template.id;
                document.getElementById('templateName').value = template.name;
                document.getElementById('templatePrompt').value = template.prompt;
                document.getElementById('templateLyrics').value = template.lyrics;
                document.getElementById('templateTags').value = template.tags || '';
                document.getElementById('templateModal').classList.add('active');
            }
        }
        
        function closeModal() { document.getElementById('templateModal').classList.remove('active'); }
        
        async function saveTemplate() {
            const id = document.getElementById('editTemplateId').value;
            const name = document.getElementById('templateName').value.trim();
            const prompt = document.getElementById('templatePrompt').value.trim();
            const lyrics = document.getElementById('templateLyrics').value.trim();
            const tags = document.getElementById('templateTags').value.trim();
            
            if (!name || !prompt || !lyrics) { alert('名称、风格描述、歌词不能为空'); return; }
            
            const method = id ? 'PUT' : 'POST';
            const url = id ? `/api/templates/${id}` : '/api/templates';
            
            try {
                const res = await fetch(url, {
                    method,
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ name, prompt, lyrics, tags })
                });
                const data = await res.json();
                if (data.success) {
                    closeModal();
                    loadTemplates();
                    alert(id ? '模板已更新' : '模板已创建');
                } else { alert('错误: ' + data.error); }
            } catch (err) { alert('保存失败: ' + err.message); }
        }
        
        function confirmDelete() {
            const id = document.getElementById('templateSelect').value;
            if (!id) { alert('请选择要删除的模板'); return; }
            const template = currentTemplates.find(t => t.id == id);
            if (template) {
                currentDeleteId = id;
                document.getElementById('deleteTemplateName').textContent = template.name;
                document.getElementById('deleteModal').classList.add('active');
            }
        }
        
        function closeDeleteModal() {
            document.getElementById('deleteModal').classList.remove('active');
            currentDeleteId = null;
        }
        
        async function deleteTemplate() {
            if (!currentDeleteId) return;
            try {
                const res = await fetch(`/api/templates/${currentDeleteId}`, { method: 'DELETE' });
                const data = await res.json();
                if (data.success) {
                    closeDeleteModal();
                    loadTemplates();
                    alert('模板已删除');
                } else { alert('错误: ' + data.error); }
            } catch (err) { alert('删除失败: ' + err.message); }
        }
        
        function updateCharCounter(field) {
            const el = document.getElementById(field);
            const counter = document.getElementById(field + 'Counter');
            const len = el.value.length;
            const max = parseInt(el.getAttribute('maxlength')) || 2000;
            counter.textContent = `${len} / ${max}`;
            counter.className = 'char-counter';
            if (len > max * 0.9) counter.classList.add('warning');
            if (len >= max) counter.classList.add('error');
        }
        
        function updateTagsDisplay() {
            const input = document.getElementById('tagsInput').value;
            const container = document.getElementById('tagsDisplay');
            const tags = input.split(',').map(t => t.trim()).filter(t => t);
            container.innerHTML = tags.map(t => `<span class="tag-item">${t}</span>`).join('');
        }
        
        function insertLyricsTag(tag) {
            const textarea = document.getElementById('lyrics');
            const start = textarea.selectionStart;
            const end = textarea.selectionEnd;
            const text = textarea.value;
            const formattedTag = '\\n' + tag + '\\n';
            textarea.value = text.substring(0, start) + formattedTag + text.substring(end);
            textarea.selectionStart = textarea.selectionEnd = start + formattedTag.length;
            textarea.focus();
            updateCharCounter('lyrics');
        }
        
        function toggleLyricsRequired() {
            const isInstrumental = document.getElementById('isInstrumental').checked;
            const lyricsTextarea = document.getElementById('lyrics');
            const lyricsLabel = lyricsTextarea.closest('div').previousElementSibling;
            if (isInstrumental) {
                lyricsTextarea.removeAttribute('required');
                lyricsLabel.innerHTML = '歌词 <span style="color:#888;font-weight:normal">(纯音乐模式无需歌词)</span>';
            } else {
                lyricsTextarea.setAttribute('required', 'true');
                lyricsLabel.innerHTML = '歌词 <span style="color:#888;font-weight:normal">(点击标签快捷添加)</span>';
            }
        }
        
        async function generateMusic() {
            const prompt = document.getElementById('prompt').value.trim();
            const lyrics = document.getElementById('lyrics').value.trim();
            const isInstrumental = document.getElementById('isInstrumental').checked;
            const aigcWatermark = document.getElementById('aigcWatermark').checked;
            
            if (!prompt) { alert('请填写风格描述'); return; }
            if (!isInstrumental && !lyrics) { alert('请填写歌词或选择纯音乐模式'); return; }
            
            const audioSetting = {
                sample_rate: parseInt(document.getElementById('sampleRate').value),
                bitrate: parseInt(document.getElementById('bitrate').value),
                format: document.getElementById('audioFormat').value
            };
            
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
            
            try {
                const response = await fetch('/generate', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ 
                        prompt, 
                        lyrics: isInstrumental ? '' : lyrics,
                        is_instrumental: isInstrumental,
                        aigc_watermark: aigcWatermark,
                        audio_setting: audioSetting
                    })
                });
                const data = await response.json();
                
                if (data.success) {
                    status.className = 'status success';
                    statusText.textContent = '✅ 生成成功!';
                    statusInfo.textContent = `时长: ${data.duration.toFixed(1)}秒 | 耗时: ${data.elapsed.toFixed(1)}秒`;
                    result.innerHTML = `
                        <h3 style="color:#00d4ff;margin:15px 0;">🎉 音乐已生成</h3>
                        <audio controls src="/play/${data.filename}">您的浏览器不支持音频播放</audio>
                        <div style="margin-top:10px;font-size:12px;color:#888;">文件: ${data.filename}</div>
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
        }
        
        // ========== 音乐列表 ==========
        let currentMusicList = [];
        let currentAudio = null;
        let currentPlayingName = null;
        let currentProgressBar = null;
        
        function formatFileSize(bytes) {
            if (bytes < 1024) return bytes + ' B';
            if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
            return (bytes / (1024 * 1024)).toFixed(2) + ' MB';
        }
        
        function formatTime(timestamp) {
            const d = new Date(timestamp * 1000);
            return d.toLocaleString('zh-CN', { month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' });
        }
        
        function formatSeconds(seconds) {
            if (isNaN(seconds)) return '0:00';
            const m = Math.floor(seconds / 60);
            const s = Math.floor(seconds % 60);
            return m + ':' + (s < 10 ? '0' : '') + s;
        }
        
        function loadMusicList() {
            fetch('/api/music/list')
                .then(r => r.json())
                .then(data => {
                    if (data.success) {
                        currentMusicList = data.files;
                        renderMusicList();
                    }
                })
                .catch(err => console.error('加载音乐列表失败:', err));
        }
        
        function renderMusicList() {
            const container = document.getElementById('musicList');
            if (currentMusicList.length === 0) {
                container.innerHTML = '<div class="empty-list">暂无音乐文件<br>生成的音乐会显示在这里</div>';
                return;
            }
            container.innerHTML = currentMusicList.map(f => `
                <div class="music-item" data-name="${f.name}" id="music-item-${f.name.replace(/[^a-zA-Z0-9]/g, '_')}">
                    <div class="music-info">
                        <div class="music-name" title="${f.name}">${f.name}</div>
                        <div class="music-actions">
                            <button onclick="togglePlay('${f.name}')" id="play-btn-${f.name.replace(/[^a-zA-Z0-9]/g, '_')}" title="播放">▶</button>
                            <button onclick="downloadMusic('${f.name}')" title="下载">⬇</button>
                            <button onclick="startRename('${f.name}')" title="重命名">✏</button>
                            <button class="delete-btn" onclick="confirmDeleteMusic('${f.name}')" title="删除">🗑</button>
                        </div>
                    </div>
                    <div class="progress-bar" onclick="seekProgress(event, '${f.name}')" id="progress-${f.name.replace(/[^a-zA-Z0-9]/g, '_')}">
                        <div class="progress-fill" id="progress-fill-${f.name.replace(/[^a-zA-Z0-9]/g, '_')}"></div>
                    </div>
                    <div class="time-display" id="time-${f.name.replace(/[^a-zA-Z0-9]/g, '_')}">0:00 / 0:00</div>
                </div>
            `).join('');
        }
        
        function togglePlay(filename) {
            const safeId = filename.replace(/[^a-zA-Z0-9]/g, '_');
            const btn = document.getElementById('play-btn-' + safeId);
            
            if (currentPlayingName === filename && currentAudio) {
                if (currentAudio.paused) {
                    currentAudio.play();
                    btn.textContent = '⏸';
                } else {
                    currentAudio.pause();
                    btn.textContent = '▶';
                }
                return;
            }
            
            if (currentAudio) {
                currentAudio.pause();
                currentAudio = null;
                if (currentPlayingName) {
                    const prevBtn = document.getElementById('play-btn-' + currentPlayingName.replace(/[^a-zA-Z0-9]/g, '_'));
                    if (prevBtn) prevBtn.textContent = '▶';
                    const prevItem = document.getElementById('music-item-' + currentPlayingName.replace(/[^a-zA-Z0-9]/g, '_'));
                    if (prevItem) prevItem.classList.remove('playing');
                    const prevFill = document.getElementById('progress-fill-' + currentPlayingName.replace(/[^a-zA-Z0-9]/g, '_'));
                    if (prevFill) prevFill.style.width = '0%';
                }
            }
            
            currentAudio = new Audio('/play/' + encodeURIComponent(filename));
            currentPlayingName = filename;
            currentProgressBar = document.getElementById('progress-fill-' + safeId);
            const timeDisplay = document.getElementById('time-' + safeId);
            const item = document.getElementById('music-item-' + safeId);
            
            item.classList.add('playing');
            btn.textContent = '⏸';
            
            currentAudio.addEventListener('timeupdate', () => {
                if (currentAudio.duration) {
                    const percent = (currentAudio.currentTime / currentAudio.duration) * 100;
                    if (currentProgressBar) currentProgressBar.style.width = percent + '%';
                    if (timeDisplay) timeDisplay.textContent = formatSeconds(currentAudio.currentTime) + ' / ' + formatSeconds(currentAudio.duration);
                }
            });
            
            currentAudio.addEventListener('ended', () => {
                btn.textContent = '▶';
                item.classList.remove('playing');
                if (currentProgressBar) currentProgressBar.style.width = '0%';
                if (timeDisplay) timeDisplay.textContent = '0:00 / ' + formatSeconds(currentAudio.duration);
                currentPlayingName = null;
            });
            
            currentAudio.play().catch(err => {
                console.error('播放失败:', err);
                btn.textContent = '▶';
                item.classList.remove('playing');
            });
        }
        
        function seekProgress(event, filename) {
            if (!currentAudio || currentPlayingName !== filename) return;
            const bar = document.getElementById('progress-' + filename.replace(/[^a-zA-Z0-9]/g, '_'));
            if (!bar) return;
            const rect = bar.getBoundingClientRect();
            const percent = (event.clientX - rect.left) / rect.width;
            if (currentAudio.duration) {
                currentAudio.currentTime = percent * currentAudio.duration;
            }
        }
        
        function playMusic(filename) {
            togglePlay(filename);
        }
        
        function downloadMusic(filename) {
            window.open('/download/' + encodeURIComponent(filename), '_blank');
        }
        
        function startRename(filename) {
            const safeId = filename.replace(/[^a-zA-Z0-9]/g, '_');
            const item = document.getElementById('music-item-' + safeId);
            if (!item) return;
            const info = item.querySelector('.music-info');
            const ext = filename.substring(filename.lastIndexOf('.'));
            const baseName = filename.substring(0, filename.lastIndexOf('.'));
            info.innerHTML = `
                <input type="text" class="rename-input" value="${baseName}" onkeydown="if(event.key==='Enter')confirmRename('${filename}')">
                <div class="music-meta">扩展名: ${ext}</div>
            `;
            info.querySelector('.rename-input').focus();
        }
        
        function confirmRename(oldName) {
            const safeId = oldName.replace(/[^a-zA-Z0-9]/g, '_');
            const item = document.getElementById('music-item-' + safeId);
            if (!item) return;
            const input = item.querySelector('.rename-input');
            const newBase = input.value.trim();
            const ext = oldName.substring(oldName.lastIndexOf('.'));
            const newName = newBase + ext;
            if (!newBase) { alert('文件名不能为空'); return; }
            if (newBase === oldName.substring(0, oldName.lastIndexOf('.'))) {
                loadMusicList();
                return;
            }
            fetch('/api/music/rename', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ old_name: oldName, new_name: newName })
            })
            .then(r => r.json())
            .then(data => {
                if (data.success) {
                    loadMusicList();
                } else {
                    alert('重命名失败: ' + data.error);
                    loadMusicList();
                }
            })
            .catch(err => { alert('重命名失败: ' + err.message); loadMusicList(); });
        }
        
        function confirmDeleteMusic(filename) {
            if (!confirm(`确定要删除 "${filename}" 吗？此操作不可恢复。`)) return;
            fetch('/api/music/delete', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ filename })
            })
            .then(r => r.json())
            .then(data => {
                if (data.success) {
                    loadMusicList();
                } else {
                    alert('删除失败: ' + data.error);
                }
            })
            .catch(err => alert('删除失败: ' + err.message));
        }
        
        document.addEventListener('DOMContentLoaded', () => {
            loadTemplates();
            loadMusicList();
        });
    </script>
</body>
</html>
'''

if __name__ == '__main__':
    init_db()
    with open(PID_FILE, 'w') as f:
        f.write(str(os.getpid()))
    
    print("\n" + "="*50)
    print("🎵 MiniMax Music 2.6 Web UI 已启动")
    print(f"🌐 访问地址: http://localhost:{PORT}")
    print(f"📁 输出目录: {OUTPUT_DIR}")
    print(f"🗄️  数据库: {DB_PATH}")
    print("="*50 + "\n")
    
    app.run(host='0.0.0.0', port=PORT, debug=False)
