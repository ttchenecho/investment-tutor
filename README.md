# 陈踢踢自媒体视频自动化项目

> 从 Markdown 预览文档生成竖屏短视频，支持 TTS 配音、PNG烧录字幕、画中画、多平台发布
> 最后验证：2026-05-05（字幕PNG烧录方案已实现）

---

## 🚀 快速上手

### 前置条件

```bash
# 检查环境（首次使用）
python3 scripts/check_env.py
```

需要：Python 3.8+、FFmpeg、Playwright、MiniMax Token Plan API Key

### 一键生成视频

```bash
# 1. 配置 API Key（首次使用）
cp config/minimax.json.example config/minimax.json
# 编辑 config/minimax.json，填入你的 API Key

# 2. 生成视频
python3 scripts/generate_video.py --preview "obsidian-docs/预览/xxx.md"

# 输出：output/videos/final.mp4
```

---

## ⚠️ 关键配置（必读）

### MiniMax TTS（Token Plan 用户）

```json
{
  "api_key": "sk-cp-xxxxxxxxxx",
  "endpoint": "https://api.minimax.chat",
  "model": "speech-2.8-hd",
  "speed": 1.5,
  "voice_id": "ab7cc7d5ad068cd2fdebfdf616b0c241"
}
```

- ✅ 端点：`/v1/t2a_v2`（不是 `/v1/text_to_speech`）
- ✅ 模型：`speech-2.8-hd`（不是 `speech-02-turbo`）
- ✅ API Key：以 `sk-cp-` 开头（Token Plan 专用）
- ✅ 响应是 JSON，音频需要解码：`binascii.unhexlify(data['data']['audio'])`

### 字体

- 字体文件：`~/Library/Fonts/Kosefont-JP.ttf`
- 下载地址：https://github.com/lxgw/kose-font

### 画中画素材规则

素材按 **位置** 和 **是否可循环** 两个维度管理：

**段落位置规则**：
- **第一段**：可用 opening + daily + emotion，禁用 ending（opening 素材情绪匹配才用，不强制）
- **中间段**：只用 daily + emotion，严格禁用 opening 和 ending
- **最后一段**：先正常选日常/情绪素材，**最后强制追加 ending 素材**（wave-goodbye 系列）

**可循环素材**（用于填充剩余时间，三个角度轮换）：
- `typing-front`、`typing-left-side`、`typing-right-side`、`daze`

**不可循环素材**（一次性动作，按 category 限制使用位置）：
- opening 类：`greet-point-up`（仅第一段）
- ending 类：`wave-goodbye`、`wave-goodbye-2`、`typing-look-up-wave`、`close-laptop`（仅最后一段，放最后）
- daily/emotion 类：其余所有素材（中间+首段通用）

**拼接公式**：
- 普通段落：`情绪素材（可选）+ 可循环填充`
- 无情绪匹配：`导演式日常组合（喝咖啡/思考/引用等）+ 可循环填充`
- 最后一段：`情绪/日常填充 + ending 素材（强制压轴）`

---

## 项目结构

```
chentiti-media/
├── README.md                    # 本文件（快速上手）
├── WORKFLOW.md                  # 完整工作流程详解 ⭐
├── TROUBLESHOOTING.md           # 常见问题排查 ⭐
├── OPTIMIZATION.md              # 优化记录
├── scripts/
│   ├── check_env.py            # 环境检查
│   ├── generate_video.py       # 一键生成视频（主入口）
│   ├── generate_audio.py       # MiniMax TTS 配音
│   ├── generate_dazibao.py     # 大字报 HTML 生成
│   ├── html_to_png.py          # HTML 转 PNG
│   ├── generate_subtitle_images.py  # 字幕PNG生成（按句子分段）
│   ├── select_pip_clips.py     # 画中画素材选择
│   └── compose_video.py        # FFmpeg 视频合成
├── config/
│   ├── minimax.json            # MiniMax API 配置（含 API Key）
│   ├── minimax.json.example    # 配置模板
│   └── platforms.json          # 平台配置
├── assets/                      # 软链接 → ~/chentiti-video-assets
│   ├── raw-clips/              # 原始素材（含结尾关注.mp4）
│   ├── pip-clips/              # 画中画素材（ProRes 4444 MOV）
│   └── raw-clips-index-detailed.json
├── output/                      # 生成文件（临时，只保留 final.mp4）
│   ├── audio/                  # 配音 MP3 + durations.json
│   ├── html/                   # 大字报 HTML
│   ├── frames/                 # 大字报 PNG
│   ├── subtitle_frames/        # 字幕 PNG（按句子）
│   ├── subtitle_data.json      # 字幕时间轴数据
│   └── videos/final.mp4        # 最终成品
└── obsidian-docs/               # 软链接 → ~/Documents/Obsidian 库/05-自媒体视频
    ├── 选题/选题库.md
    ├── 预览/                   # 预览文档（视频生成的输入）
    ├── 素材/                   # 选题素材
    └── 已发布/                 # 发布后归档
```

---

## 支持平台

- **小红书**：3:4 竖屏（1080x1440）✅ 已验证
- **抖音**：9:16 竖屏（1080x1920）待适配
- **视频号**：9:16 竖屏（1080x1920）待适配

---

## 相关文档

- **快速参考手册**：[QUICK_REFERENCE.md](QUICK_REFERENCE.md) ⭐ 常用命令和参数速查
- **完整工作流程**：[WORKFLOW.md](WORKFLOW.md) ⭐ 详细步骤说明
- **常见问题排查**：[TROUBLESHOOTING.md](TROUBLESHOOTING.md) ⭐ 问题诊断和解决
- **优化记录**：[OPTIMIZATION.md](OPTIMIZATION.md) - 历史问题和经验总结
- **爆款文案经验**：`obsidian-docs/爆款口播文案经验.md`
- **选题库**：`obsidian-docs/选题/选题库.md`

---

## 更新记录

- **2026-05-05**：实现字幕PNG烧录方案（按句子分段，QuickTime可见）
- **2026-05-05**：完整跑通，修复画中画圆形遮罩、黑屏、音频采样率等问题
- **2026-05-04**：从 OpenClaw 迁移到 Claude Code，修复 MiniMax TTS API 配置
- **2026-04-05**：初始版本
