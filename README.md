# MiniMax Music 2.6 Web UI

基于 MiniMax Music 2.6 API 的音乐生成 Web 界面，支持模板管理。

## 功能特性

- 🎨 **模板管理**: 保存、编辑、删除音乐风格+歌词模板，支持标签分类 (SQLite)
- 📝 **歌词标签**: 14种歌词结构标签快捷插入 `[Verse]`, `[Chorus]`, `[Bridge]` 等
- ▶️ **在线播放**: 生成后直接浏览器播放
- 📊 **实时反馈**: 字数统计(超限变红)、生成耗时、时长显示
- 📱 **响应式设计**: 适配桌面和移动设备

## 歌词标签

支持以下标签（点击自动插入并换行）:
- `[Intro]` - 前奏
- `[Verse]` - 主歌
- `[Pre Chorus]` - 前副歌
- `[Chorus]` - 副歌
- `[Interlude]` - 间奏
- `[Bridge]` - 桥段
- `[Outro]` - 尾奏
- `[Post Chorus]` - 后副歌
- `[Transition]` - 过渡
- `[Break]` - Break
- `[Hook]` - Hook
- `[Build Up]` - 渐强
- `[Inst]` - 纯音乐
- `[Solo]` - Solo

## 快速开始

### 启动服务

```bash
cd /Users/xusl/openclaw_projects/web_music
./启动服务.sh
```

### 停止服务

```bash
./停止服务.sh
```

### 访问

打开浏览器访问: **http://localhost:5006**

## 目录结构

```
web_music/
├── app.py              # Flask 主程序
├── templates.db         # SQLite 模板数据库
├── web_music.pid       # 进程 PID 文件
├── logs/               # 日志目录
│   └── web_music.log
├── 启动服务.sh          # 启动脚本
├── 停止服务.sh          # 停止脚本
├── requirements.txt    # Python 依赖
└── README.md           # 本文件
```

## 手动安装依赖

```bash
pip3 install flask requests --break-system-packages
```

## API

使用现有的 MiniMax API 密钥，模型为 `music-2.6`。

## 模板管理

1. 选择已有模板或新建模板
2. 填写模板名称、风格描述、歌词、标签
3. 保存后可随时加载使用
4. 支持编辑和删除（删除需确认）

## 字数限制

- 风格描述: 最大 2000 字
- 歌词: 最大 5000 字
- 超出时字数统计变红提示
