# MiniMax Music 2.6 Web UI

基于 MiniMax Music 2.6 API 的音乐生成 Web 界面。

## 功能

- 🎨 预设风格模板（五月天摇滚、抒情民谣、电子舞曲、中国风）
- 📝 实时编辑风格描述和歌词
- ▶️ 在线播放生成的音乐
- 📊 显示生成耗时和时长

## 安装

```bash
cd web_music
pip3 install flask requests --break-system-packages
```

## 运行

```bash
./start.sh
# 或
python3 app.py
```

然后访问 http://localhost:5006

## API

使用现有的 MiniMax API 密钥，模型为 `music-2.6`。

## 目录结构

```
web_music/
├── app.py           # Flask 主程序
├── start.sh         # 启动脚本
├── requirements.txt # Python 依赖
└── README.md        # 本文件
```

## 歌词标签

支持以下标签格式化歌词：
- `[verse]` - 主歌
- `[chorus]` - 副歌
- `[bridge]` - 桥段
- `[outro]` - 尾奏
