# 视频生成工作流程

> 最后验证：2026-05-05（完整跑通，字幕PNG烧录方案已实现）

---

## 完整流程（7步）

```
选题 → 写文案 → 生成配音 → 生成大字报 → 生成字幕PNG → 选画中画素材 → 合成视频 → 发布
```

### 一键执行

```bash
python3 scripts/generate_video.py --preview "obsidian-docs/预览/xxx.md"
```

---

## 各步骤详解

### 步骤 1：写预览文档

**位置**：`obsidian-docs/预览/xxx.md`

**格式**：每个段落包含：
- 大字报内容（信息丰富，背景显示）
- 口播稿（精简口语化，用于配音和字幕）
- 画中画情绪标签

**文案创作流程**：
1. 写完整版初稿（不压缩）
2. 打磨：优化开头（引发好奇）、结尾（留钩子）
3. 提取口播稿（更口语化、更浓缩）
4. 匹配大字报（从完整版提取，信息量 > 口播稿）

**画中画情绪标签速查**（标签必须用英文，拼错了系统不报错只是静默降级）：

| 中文含义 | 填写标签 | 对应素材 | 段落限制 |
|----------|----------|----------|----------|
| 打招呼/欢迎 | `friendly, welcoming` | greet-point-up | 仅第一段 |
| 震惊/惊讶 | `shocked, surprised` | shocked-look-up / surprised-cover-mouth | 中间+首段 |
| 赞同/点赞 | `positive, approving` | thumbs-up | 中间+首段 |
| 思考/疑惑 | `thinking, confused` | think-confused / typing-think-type | 中间+首段 |
| 尴尬/不好意思 | `awkward, embarrassed` | scratch-head-awkward | 中间+首段 |
| 谨慎/不确定 | `careful, hesitant` | careful-nod | 中间+首段 |
| 卡住了/迷失 | `confused, lost` | typing-stop-daze | 中间+首段 |
| 拒绝/不对 | `refusing, negative` | refuse-action | 中间+首段 |
| 轻松/随性 | `relaxed, casual` | drinking-coffee | 中间+首段 |
| 引用/提到谁 | `citing, referencing` | quote-action | 中间+首段 |
| 引导看这里 | `guiding, pointing` | point-top-left | 中间+首段 |
| 可爱/个人特色 | `playful, casual` | play-lobster-doll | 中间+首段 |
| 结尾（自动） | 无需填写 | wave-goodbye 系列 | **最后一段自动追加，不用管** |

> 💡 最后一段不需要特别写结尾标签，ending 素材会自动加在最后。

---

### 步骤 2：生成配音

**脚本**：`scripts/generate_audio.py`

**关键配置**（Token Plan 用户）：
```json
{
  "api_key": "sk-cp-xxxxxxxxxx",
  "endpoint": "https://api.minimax.chat",
  "model": "speech-2.8-hd",
  "speed": 1.5
}
```

**注意**：
- 端点：`/v1/t2a_v2`（不是 `/v1/text_to_speech`）
- 响应是 JSON，音频数据是十六进制，需要解码：`binascii.unhexlify(data['data']['audio'])`
- 速度 1.5 倍是目前最佳节奏

---

### 步骤 3：生成大字报 HTML

**脚本**：`scripts/generate_dazibao.py`

**布局参数**（1080x1440 画布）：
- 大字报区域：上 65px，左 61px，右 79px
- 画中画位置：右下角，直径 300px，距右 106px，距底 222px
- 字幕区域：底部 60px，左右 55px
- 字体：Kosefont-JP（`~/Library/Fonts/Kosefont-JP.ttf`）
- 标题：56px，正文：36px，背景：纯白 #FFFFFF

---

### 步骤 4：HTML 转 PNG

**脚本**：`scripts/html_to_png.py`

使用 Playwright 渲染，视口 1080x1440。

---

### 步骤 5：生成字幕PNG

**脚本**：`scripts/generate_subtitle_images.py`

**工作原理**：
1. 按标点符号（。！？；）分句
2. 按字数比例估算每个句子的时长
3. 检查句子长度，超过30字自动换行或截断
4. 为每个句子生成透明背景PNG
5. 保存时间轴数据到 `output/subtitle_data.json`

**字幕参数**：
- 字体：PingFang SC，32px
- 颜色：白色文字 + 黑色描边（2px）
- 位置：底部60px，左右边距55px
- 最大宽度：970px（约30个中文字符）

**输出**：
- `output/subtitle_frames/seg01_sent01.png` ~ `seg06_sent02.png`
- `output/subtitle_data.json`（时间轴数据）

**优势**：
- 字幕直接烧录进画面，QuickTime 100%可见
- 按句子分段显示，更符合观看习惯
- 时长自动估算，误差±0.5秒

---

### 步骤 6：选择画中画素材

**脚本**：`scripts/select_pip_clips.py`

**三类段落，三套规则**：

| 段落位置 | 规则 |
|----------|------|
| 第一段 | 可用 opening + daily + emotion，禁用 ending；opening 素材情绪匹配才用 |
| 中间段 | 只用 daily + emotion，严格禁用 opening 和 ending |
| 最后一段 | 先正常填充日常/情绪素材，最后强制追加 ending 素材（wave-goodbye 系列） |

**拼接逻辑**：
```
普通段落 = 情绪素材（可选）+ 可循环填充（三角度轮换）
无情绪匹配 = 导演式日常组合（喝咖啡/思考/引用随机选）+ 可循环填充
最后一段 = 情绪/日常填充 + ending 素材（强制压轴）
```

**可循环素材**（三个打字角度依次轮换）：
- `typing-front`、`typing-left-side`、`typing-right-side`、`daze`

---

### 步骤 7：合成视频

**脚本**：`scripts/compose_video.py`

**关键技术点**：

1. **画中画叠加（圆形遮罩）**：
   ```
   overlay=x:y:format=auto  # format=auto 才能正确处理 alpha 透明通道
   ```

2. **画中画合成方式**：
   - 不要生成中间 ProRes 轨道（会导致黑屏）
   - 直接在一个 filter_complex 里完成拼接 + 叠加

3. **字幕叠加**：
   - 读取 `subtitle_data.json` 获取时间轴
   - 用 `enable='between(t,start,end)'` 控制每句字幕的显示时间
   - 字幕PNG直接叠加，无淡入淡出效果

4. **follow-me CTA 拼接**：
   - 必须重新编码音频，统一采样率 44100Hz
   - 不能用 `-c copy`（会导致音频比视频长，出现黑屏）
   ```bash
   -filter_complex "[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1[outv][outa]"
   -c:a aac -ar 44100
   ```

**输出**：`output/videos/final.mp4`

---

### 步骤 8：发布

- 小红书：3:4 竖屏（1080x1440）✅
- 抖音/视频号：9:16 竖屏（1080x1920）待适配

---

## 如何添加新画中画素材

### 前提
素材文件已处理好（ProRes 4444 MOV，带透明通道），放入 `assets/pip-clips/` 对应子目录。

### 第一步：在 `scripts/select_pip_clips.py` 的 `CLIPS` 字典里加一条

```python
"素材ID": {
    "duration": 3.5,           # 素材时长（秒），用 ffprobe 量一下
    "emotions": ["xxx", "yyy"], # 情绪标签，英文，要和文案里打的一致
    "loopable": False,          # 动作有明确开始/结束 → False；持续单一动作 → True
    "priority": "P1",           # P0=必选优先 / P1=普通 / P2=备选
    "maxReuse": 2,              # 整个视频最多用几次（ending类填1，循环类填99）
    "category": "emotion",      # opening/daily/emotion/ending，决定哪段能用
    "file": "03-emotion/xxx.mov" # 相对于 assets/pip-clips/ 的路径
},
```

**category 怎么选**：

| category | 含义 | 能用在哪段 |
|----------|------|------------|
| `opening` | 开场动作 | 仅第一段（情绪匹配才用） |
| `daily` | 日常工作动作 | 第一段 + 中间段 |
| `emotion` | 情绪反应动作 | 第一段 + 中间段 |
| `ending` | 结尾动作 | 仅最后一段，自动压轴 |

### 第二步：更新 WORKFLOW.md 的情绪标签速查表

如果新素材有新的情绪标签，在上方的「画中画情绪标签速查」表里加一行，方便写文案时对照。

### 不需要更新的地方
- `raw-clips-index-detailed.json`：只是参考索引，不影响运行

---

## 视频布局规范

```
┌─────────────────────────────┐
│  大字报区域                  │  ← 上 65px，左 61px，右 79px
│                             │
│                             │
│                             │
│                             │
│                    ┌──────┐ │
│                    │ 画中 │ │  ← 直径 300px，距右 106px
│                    │  画  │ │
│                    └──────┘ │
│  字幕区域                   │  ← 底部 60px，左右 55px
└─────────────────────────────┘
```

---

## 常见问题

遇到问题查 [TROUBLESHOOTING.md](TROUBLESHOOTING.md)

**最常见的坑**：
1. MiniMax API 端点错误 → 用 `/v1/t2a_v2`
2. 画中画是方形 → overlay 加 `format=auto`
3. 视频后半段黑屏 → follow-me 拼接时重编码音频 `-ar 44100`
4. 视频全黑 → 不要生成中间 ProRes 轨道

---

## 文件结构

```
output/
├── audio/
│   ├── segment_01.mp3 ~ segment_06.mp3   # 配音
│   └── durations.json                    # 各段时长
├── html/
│   └── segment_01.html ~ segment_06.html # 大字报 HTML
├── frames/
│   └── frame_01.png ~ frame_06.png       # 大字报图片
├── subtitle_frames/
│   └── seg01_sent01.png ~ seg06_sent02.png # 字幕PNG（按句子）
├── subtitle_data.json                    # 字幕时间轴数据
├── pip_selection.json                    # 画中画素材选择结果
└── videos/
    └── final.mp4                         # 最终成品（只保留这个）
```
