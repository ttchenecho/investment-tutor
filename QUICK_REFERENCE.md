# 快速参考手册

> 常用命令、关键参数、排查步骤的速查表

---

## 一键生成视频

```bash
python3 scripts/generate_video.py --preview "obsidian-docs/预览/xxx.md"
```

**输出**：`output/videos/final.mp4`

---

## 关键配置文件

### MiniMax TTS 配置
**文件**：`config/minimax.json`

```json
{
  "api_key": "sk-cp-xxxxxxxxxx",
  "endpoint": "https://api.minimax.chat",
  "model": "speech-2.8-hd",
  "speed": 1.3,
  "voice_id": "ab7cc7d5ad068cd2fdebfdf616b0c241"
}
```

**关键参数**：
- `speed`: 语速倍数（推荐1.3，不要超过1.5）
- `endpoint`: 必须是 `https://api.minimax.chat`（不是其他域名）
- `model`: 必须是 `speech-2.8-hd`（Token Plan专用）

---

## 大字报布局参数

**文件**：`scripts/generate_dazibao.py`

### 画布尺寸
- 宽度：1080px
- 高度：1440px（3:4竖屏）

### 字体大小
| 类型 | 首帧 | 普通帧 |
|------|------|--------|
| 标题 | 68px | 56px |
| 正文 | 40px | 36px |

### 布局区域
- 上边距：65px
- 左边距：61px
- 右边距：79px
- 底部安全距离：40px

### 画中画位置
- 直径：300px
- 距右边：106px
- 距底部：222px

### 字幕区域
- 距底部：60px
- 左右边距：55px
- 字体：PingFang SC，32px
- 最大宽度：970px（约30个中文字符）

---

## 常用排查命令

### 检查音频时长
```bash
ffprobe -v error -show_entries format=duration \
  -of default=noprint_wrappers=1:nokey=1 output/audio/segment_01.mp3
```

### 检查视频时长
```bash
ffprobe -v error -show_entries format=duration \
  -of default=noprint_wrappers=1:nokey=1 output/videos/final.mp4
```

### 检查PNG格式（是否透明）
```bash
ffprobe -v error -select_streams v:0 -show_entries stream=pix_fmt \
  -of default=noprint_wrappers=1:nokey=1 output/subtitle_frames/seg01_sent01.png
```
- 输出 `rgba` → 有透明通道 ✅
- 输出 `rgb24` → 无透明通道 ❌

### 提取视频第一帧
```bash
ffmpeg -i output/videos/segment_01.mp4 -vframes 1 -f image2 /tmp/test_frame.png
open /tmp/test_frame.png
```

### 查看字幕时间轴
```bash
cat output/subtitle_data.json | python3 -m json.tool | less
```

### 查看画中画选择结果
```bash
cat output/pip_selection.json | python3 -m json.tool | less
```

---

## 分步测试（排查白屏问题）

### 测试1：大字报 + 音频
```bash
ffmpeg -y -loop 1 -t 2 -i output/frames/frame_01.png \
  -i output/audio/segment_01.mp3 \
  -c:v libx264 -preset fast -crf 23 -pix_fmt yuv420p -c:a aac -t 2 \
  /tmp/test_simple.mp4 && open /tmp/test_simple.mp4
```

### 测试2：大字报 + 画中画 + 音频
```bash
ffmpeg -y \
  -loop 1 -t 3.89 -i output/frames/frame_01.png \
  -i assets/pip-clips/03-emotion/shocked-look-up.mov \
  -stream_loop -1 -t 3.05 -i assets/pip-clips/02-daily/typing-front.mov \
  -i output/audio/segment_01.mp3 \
  -filter_complex "[1:v]setpts=PTS-STARTPTS[pip0];[2:v]trim=duration=3.05,setpts=PTS-STARTPTS[pip1];[pip0][pip1]concat=n=2:v=1:a=0,scale=300:300[pip_final];[0:v][pip_final]overlay=674:918:format=auto[outv]" \
  -map "[outv]" -map 3:a \
  -c:v libx264 -preset fast -crf 23 -pix_fmt yuv420p -c:a aac -t 3.89 \
  /tmp/test_with_pip.mp4 && open /tmp/test_with_pip.mp4
```

### 测试3：完整版本（加字幕）
```bash
ffmpeg -y \
  -loop 1 -t 3.89 -i output/frames/frame_01.png \
  -i assets/pip-clips/03-emotion/shocked-look-up.mov \
  -stream_loop -1 -t 3.05 -i assets/pip-clips/02-daily/typing-front.mov \
  -i output/audio/segment_01.mp3 \
  -loop 1 -i output/subtitle_frames/seg01_sent01.png \
  -filter_complex "[1:v]setpts=PTS-STARTPTS[pip0];[2:v]trim=duration=3.05,setpts=PTS-STARTPTS[pip1];[pip0][pip1]concat=n=2:v=1:a=0,scale=300:300[pip_final];[0:v][pip_final]overlay=674:918:format=auto[with_pip];[with_pip][4:v]overlay=0:0:enable='between(t,0,3.89)'[outv]" \
  -map "[outv]" -map 3:a \
  -c:v libx264 -preset fast -crf 23 -pix_fmt yuv420p -c:a aac -t 3.89 \
  /tmp/test_with_subtitle.mp4 && open /tmp/test_with_subtitle.mp4
```

**如果测试3白屏** → 问题在字幕PNG，检查透明度

---

## 常见问题快速修复

### 问题：视频画面全白
**原因**：字幕PNG背景不透明

**修复**：
```python
# 在 scripts/generate_subtitle_images.py 中
page.screenshot(path=output_file, full_page=True, omit_background=True)
# 确保有 omit_background=True
```

### 问题：音频有空白段
**原因**：durations.json数据不准确

**修复**：
```bash
# 重新生成音频（会自动计算时长）
python3 scripts/generate_audio.py --preview "obsidian-docs/预览/xxx.md"
```

### 问题：FFmpeg找不到
**原因**：Homebrew没有链接

**修复**：
```bash
brew link ffmpeg
```

### 问题：字幕淡入淡出影响画面
**原因**：fade滤镜作用在透明PNG上

**修复**：
```python
# 移除fade滤镜，只用enable控制显示时间
filter_parts.append(
    f"[{current_layer}][{sub_idx}:v]overlay=0:0:enable='between(t,{start_time},{end_time})'[{next_layer}]"
)
```

---

## 文件结构速查

```
output/
├── audio/
│   ├── segment_01.mp3 ~ segment_06.mp3   # 配音
│   └── durations.json                    # 各段时长（关键）
├── html/
│   └── segment_01.html ~ segment_06.html # 大字报HTML
├── frames/
│   └── frame_01.png ~ frame_06.png       # 大字报PNG
├── subtitle_frames/
│   └── seg01_sent01.png ~ seg06_sent02.png # 字幕PNG（必须是rgba）
├── subtitle_data.json                    # 字幕时间轴（关键）
├── pip_selection.json                    # 画中画选择结果
└── videos/
    ├── segment_01.mp4 ~ segment_06.mp4   # 各段落视频
    ├── merged.mp4                        # 拼接后的视频
    ├── with_cta.mp4                      # 加CTA的视频
    └── final.mp4                         # 最终成品 ⭐
```

---

## 关键教训

### ⭐⭐⭐ 必须记住的
1. **Playwright截图必须加 `omit_background=True`** 才能保留透明背景
2. **durations.json 必须准确**，不要用旧数据
3. **分步测试很重要**：先测简单版本，再逐步加功能
4. **检查PNG格式**：`ffprobe` 查看是否是 `rgba`

### ⭐⭐ 很重要的
1. TTS速度不要超过1.5倍，推荐1.3倍
2. 字幕不要用fade滤镜，直接切换
3. FFmpeg命令要在一个filter_complex里完成，不要生成中间文件
4. 画中画overlay要加 `format=auto` 处理透明通道

### ⭐ 需要注意的
1. Homebrew安装后检查是否链接
2. 字幕最多30个字符一行
3. 情绪标签要去掉中文注释再解析
4. 视频拼接时音频要重新编码（-ar 44100）

---

## 性能参考

**完整生成流程耗时**（6段视频）：
- 生成配音：~15秒
- 生成大字报HTML：<1秒
- HTML转PNG：~10秒
- 生成字幕PNG：~15秒
- 选择画中画素材：<1秒
- 合成视频：~30秒
- **总计：~70秒**

**输出文件大小**：
- 视频：1-2 MB（38秒）
- 音频：每段约100-200 KB
- 大字报PNG：每张约40-60 KB
- 字幕PNG：每张约20-40 KB
