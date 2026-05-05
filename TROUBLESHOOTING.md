# 常见问题排查指南

> 记录项目开发中遇到的问题和解决方案，避免重复踩坑

---

## MiniMax TTS API 问题

### 问题 1：`insufficient balance`（余额不足）

**错误信息**：
```json
{"base_resp":{"status_code":1008,"status_msg":"insufficient balance"}}
```

**可能原因**：
1. ❌ 使用了错误的 API 端点（`/v1/text_to_speech`）
2. ❌ 使用了错误的模型名称（`speech-02-turbo`）
3. ❌ Token Plan 配额用完或过期
4. ❌ API Key 无效或过期

**解决方案**：
1. ✅ 使用正确的端点：`/v1/t2a_v2`
2. ✅ 使用正确的模型：`speech-2.8-hd`
3. ✅ 检查 Token Plan 状态：https://platform.minimaxi.com/user-center/payment/token-plan
4. ✅ 重新生成 API Key

**正确的配置**：
```json
{
  "api_key": "sk-cp-xxxxxxxxxx",
  "endpoint": "https://api.minimax.chat",
  "model": "speech-2.8-hd"
}
```

---

### 问题 2：`your current token plan not support model`

**错误信息**：
```json
{"base_resp":{"status_code":2061,"status_msg":"your current token plan not support model, speech-2.8-turbo"}}
```

**原因**：
- Token Plan 不支持该模型名称

**解决方案**：
- ✅ 使用 `speech-2.8-hd`（Token Plan 支持）
- ❌ 不要使用 `speech-2.8-turbo`、`speech-02-turbo`

**Token Plan 支持的模型**：
- `speech-2.8-hd`（高清版）
- 查看最新支持列表：https://platform.minimaxi.com/docs/guides/pricing-token-plan

---

### 问题 3：音频文件是 JSON 格式，无法播放

**现象**：
- 生成的 MP3 文件只有 70-300 字节
- 用 `file` 命令查看显示 "JSON data"
- ffprobe 报错：`Header missing`

**原因**：
- MiniMax TTS API 返回的是 JSON 格式，音频数据是十六进制编码的

**解决方案**：
```python
import json
import binascii

# 读取响应
response = requests.post(...)
data = response.json()

# 解码十六进制音频数据
audio_hex = data['data']['audio']
audio_bytes = binascii.unhexlify(audio_hex)

# 保存为真正的 MP3
with open('output.mp3', 'wb') as f:
    f.write(audio_bytes)
```

**已修复**：
- `scripts/generate_audio.py` 已更新，自动解码音频数据

---

### 问题 4：Token Plan API Key 和普通 API Key 的区别

**Token Plan API Key**：
- 格式：`sk-cp-xxxxxxxxxx`（以 `sk-cp-` 开头）
- 用途：订阅用户专用
- 获取：https://platform.minimaxi.com/user-center/payment/token-plan
- 特点：有每日配额限制（如 4000 字符/日）

**按量付费 API Key**：
- 格式：不同的前缀
- 用途：按使用量计费
- 获取：https://platform.minimaxi.com/user-center/basic-information/interface-key
- 特点：无配额限制，按实际使用量扣费

**注意**：
- 两种 API Key 不互通
- 使用 Token Plan 时，必须用 `sk-cp-` 开头的 Key

---

## FFmpeg 问题

### 问题 1：无法获取音频时长

**错误信息**：
```
[mp3float @ 0x7f8edbd046c0] Header missing
N/A
```

**原因**：
- 音频文件格式不正确（可能是 JSON 格式）

**解决方案**：
1. 确保音频已正确解码（参考上面的"问题 3"）
2. 使用正确的 ffprobe 命令：
   ```bash
   ffprobe -v error -show_entries format=duration \
           -of default=noprint_wrappers=1:nokey=1 audio.mp3
   ```

---

## Playwright 问题

### 问题 1：HTML 转 PNG 失败

**可能原因**：
1. Playwright 浏览器未安装
2. HTML 文件路径错误
3. 字体缺失

**解决方案**：
```bash
# 安装 Playwright 浏览器
playwright install chromium

# 检查字体
ls ~/Library/Fonts/Xiaolai-Regular.ttf

# 使用绝对路径
python scripts/html_to_png.py
```

---

## 项目结构问题

### 问题 1：软链接失效

**现象**：
- `assets/` 或 `obsidian-docs/` 目录无法访问

**原因**：
- 软链接指向的目录不存在或路径错误

**解决方案**：
```bash
# 检查软链接
ls -la assets/
ls -la obsidian-docs/

# 重新创建软链接
ln -s ~/chentiti-video-assets assets
ln -s "~/Documents/Obsidian 库/05-自媒体视频" obsidian-docs
```

---

## 配置文件问题

### 问题 1：配置文件格式错误

**常见错误**：
- JSON 格式不正确（缺少逗号、引号）
- API Key 包含特殊字符未转义

**解决方案**：
```bash
# 验证 JSON 格式
python3 -m json.tool config/minimax.json

# 或使用 jq
jq . config/minimax.json
```

---

## 调试技巧

### 1. 测试 TTS API

```python
import requests
import json

config = json.load(open('config/minimax.json'))

response = requests.post(
    f"{config['endpoint']}/v1/t2a_v2",
    headers={
        "Authorization": f"Bearer {config['api_key']}",
        "Content-Type": "application/json"
    },
    json={
        "text": "测试",
        "model": config['model'],
        "voice_setting": {
            "voice_id": config['voice_id'],
            "speed": 1.1
        },
        "audio_setting": {
            "sample_rate": 32000,
            "bitrate": 128000,
            "format": "mp3"
        }
    }
)

print(f"状态码：{response.status_code}")
print(f"响应大小：{len(response.content)} 字节")
if response.status_code != 200:
    print(f"错误：{response.text}")
```

### 2. 检查 Token Plan 配额

访问：https://platform.minimaxi.com/user-center/payment/token-plan

查看：
- 今日已用配额
- 剩余配额
- 订阅状态

### 3. 查看详细错误日志

```bash
# 运行脚本时显示详细日志
python3 -u scripts/generate_audio.py 2>&1 | tee debug.log
```

---

## 更新记录

- **2026-05-04**：添加 MiniMax TTS API 问题排查（Token Plan 专用）
- **2026-05-04**：记录音频解码问题和解决方案

## FFmpeg 问题

### 问题 1：无法获取音频时长

**错误信息**：
```
[mp3float @ 0x7f8edbd046c0] Header missing
N/A
```

**原因**：
- 音频文件格式不正确（可能是 JSON 格式）

**解决方案**：
1. 确保音频已正确解码（参考上面的"问题 3"）
2. 使用正确的 ffprobe 命令：
   ```bash
   ffprobe -v error -show_entries format=duration \
           -of default=noprint_wrappers=1:nokey=1 audio.mp3
   ```

### 问题 2：FFmpeg 不支持 ASS 字幕滤镜

**错误信息**：
```
[AVFilterGraph @ 0x7fa429012e80] No option name near '/tmp/subtitles.ass'
Error parsing filterchain 'ass=/tmp/subtitles.ass'
```

**原因**：
- 你的 FFmpeg 没有编译 libass 支持
- `ass=` 和 `subtitles=` 滤镜不可用

**解决方案**：
使用嵌入字幕流的方式（不需要 libass）：
```bash
ffmpeg -y \
  -i video.mp4 \
  -i subtitles.ass \
  -c:v copy -c:a copy -c:s mov_text \
  output.mp4
```

**注意**：
- 这种方式字幕是作为独立流嵌入的，不是烧录到视频中
- 播放器需要支持字幕流才能显示
- 如果需要烧录字幕，需要重新编译 FFmpeg 并启用 libass

### 问题 3：视频拼接失败

**错误信息**：
```
Error opening input file output/videos/concat_list.txt.
No such file or directory
```

**原因**：
- concat_list.txt 中使用了相对路径
- FFmpeg 在不同的工作目录下找不到文件

**解决方案**：
在 concat_list.txt 中使用绝对路径：
```python
with open('concat_list.txt', 'w') as f:
    for video in segment_videos:
        abs_path = Path(video).absolute()
        f.write(f"file '{abs_path}'\n")
```

---

## 更新记录

- **2026-05-05**：添加 FFmpeg 字幕和拼接问题
- **2026-05-04**：添加 MiniMax TTS API 问题排查（Token Plan 专用）
- **2026-05-04**：记录音频解码问题和解决方案

---

## 视频合成问题（2026-05-05）

### 问题 1：视频后半段黑屏

**现象**：
- 视频内容在 1:07 结束，但总时长显示 1:30，后面全是黑屏

**根本原因**：
- 主视频音频采样率是 32000Hz（MiniMax TTS 输出）
- follow-me.mp4 采样率不同
- 用 `concat -c copy` 方式拼接时，FFmpeg 音频时长计算出错，音频流比视频流长了 25 秒

**解决方案**：
拼接 follow-me 时必须重新编码音频，统一采样率：
```bash
ffmpeg -y \
  -i main_video.mp4 \
  -i follow-me.mp4 \
  -filter_complex "[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1[outv][outa]" \
  -map "[outv]" -map "[outa]" \
  -c:v libx264 -preset fast -crf 23 \
  -c:a aac -b:a 192k -ar 44100 \
  output.mp4
```

**关键**：`-ar 44100` 统一采样率，不能用 `-c copy`

---

### 问题 2：画中画是方形，不是圆形

**根本原因**：
- ProRes 4444 素材有 alpha 透明通道（yuva444p12le）
- overlay 滤镜需要 `format=auto` 才能正确处理 alpha

**解决方案**：
```bash
# 正确写法
[0:v][pip]overlay=x:y:format=auto:shortest=1[outv]

# 错误写法（alpha 通道被忽略，显示方形）
[0:v][pip]overlay=x:y:shortest=1[outv]
```

---

### 问题 3：生成中间 ProRes 轨道导致黑屏

**现象**：
- 先生成画中画轨道（ProRes 格式），再叠加到大字报，最终视频全黑

**解决方案**：
不要生成中间文件，直接在一个 filter_complex 里完成所有操作：
```python
# 正确：一步完成拼接 + 叠加
filter_complex = (
    "[1:v]trim=duration=X,setpts=PTS-STARTPTS[pip0];"
    "[2:v]trim=duration=Y,setpts=PTS-STARTPTS[pip1];"
    "[pip0][pip1]concat=n=2:v=1:a=0,scale=300:300[pip_final];"
    "[0:v][pip_final]overlay=x:y:format=auto:shortest=1[outv]"
)
```

---

## 画中画素材使用规则（2026-05-05 确认）

### 可循环素材（持续单一动作）
- `typing-front`（正面打字）
- `typing-left-side`（左侧打字）
- `typing-right-side`（右侧打字）
- `daze`（发呆）

### 不可循环素材（一次性动作或有动作变化的序列）
- 所有其他素材，包括：
  - 喝咖啡（有完整流程：拿起→喝→放下）
  - 点赞（一次性动作）
  - 挥手再见（一次性动作）
  - 打字-托腮思考-打字（有动作变化）
  - 打字-停止-发呆（有动作变化）
  - 震惊抬头、惊讶捂嘴（一次性反应）

### 拼接逻辑
```
每个段落 = 瞬间动作（情绪匹配，播放一次）+ 可循环动作（填充剩余时间）
```

**例子**：9秒开头段落
- 前 5 秒：`greet-point-up`（打招呼，情绪匹配）
- 后 4 秒：`typing-front`（循环填充）

### follow-me CTA
- 独立全屏素材，自动拼接到每个视频末尾
- 路径：`assets/raw-clips/结尾关注.mp4`
- 不需要画中画处理

---

## 字幕相关问题

### 问题 1：视频画面全白，只能看到字幕 ⭐⭐⭐

**现象**：
- 视频生成成功，但播放时画面全白
- 只能看到字幕文字，大字报和画中画都被遮挡

**排查步骤**：
1. 检查字幕PNG格式：
   ```bash
   ffprobe -v error -select_streams v:0 -show_entries stream=pix_fmt \
     -of default=noprint_wrappers=1:nokey=1 output/subtitle_frames/seg01_sent01.png
   ```
   - 如果输出 `rgb24` → 问题确认，PNG没有透明通道
   - 如果输出 `rgba` → PNG正常，问题在其他地方

2. 打开字幕PNG查看：
   ```bash
   open output/subtitle_frames/seg01_sent01.png
   ```
   - 如果背景是白色 → 问题确认
   - 如果背景是透明的（棋盘格） → PNG正常

3. 分步测试定位问题：
   ```bash
   # 测试1：只有大字报+音频
   ffmpeg -y -loop 1 -t 2 -i output/frames/frame_01.png \
     -i output/audio/segment_01.mp3 \
     -c:v libx264 -preset fast -crf 23 -pix_fmt yuv420p -c:a aac -t 2 \
     /tmp/test_simple.mp4
   
   # 测试2：大字报+画中画+音频
   # （使用完整的filter_complex，但不加字幕）
   
   # 测试3：完整版本（加字幕）
   # 如果这一步白屏，问题就在字幕PNG
   ```

**根本原因**：
- Playwright截图时，默认不保留透明背景
- 需要显式指定 `omit_background=True` 参数

**解决方案**：
修改 `scripts/generate_subtitle_images.py`：
```python
def render_subtitle_png(text, output_file):
    html = HTML_TEMPLATE.replace('{subtitle_text}', text)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={'width': CANVAS_WIDTH, 'height': CANVAS_HEIGHT})
        page.set_content(html)
        # 关键：添加 omit_background=True
        page.screenshot(path=output_file, full_page=True, omit_background=True)
        browser.close()
```

**验证修复**：
```bash
# 重新生成字幕PNG
python3 scripts/generate_subtitle_images.py --preview "obsidian-docs/预览/xxx.md"

# 检查格式
ffprobe -v error -select_streams v:0 -show_entries stream=pix_fmt \
  -of default=noprint_wrappers=1:nokey=1 output/subtitle_frames/seg01_sent01.png
# 应该输出：rgba

# 重新生成视频
python3 scripts/compose_video.py
```

**教训**：
- ⚠️ **Playwright截图默认不保留透明背景**
- ⚠️ 遇到白屏问题，优先检查PNG透明度
- ⚠️ 分步测试很重要：逐步添加功能，快速定位问题

---

### 问题 2：字幕与音频不同步

**现象**：
- 字幕切换时间与音频内容不匹配
- 字幕提前或延后显示

**可能原因**：
1. `durations.json` 数据不准确
2. 字幕时长估算有误差
3. 视频拼接时时间轴错位

**排查步骤**：
1. 检查 `durations.json`：
   ```bash
   cat output/audio/durations.json
   ```
   - 确认总时长是否与实际音频一致
   - 确认每段时长是否合理

2. 检查 `subtitle_data.json`：
   ```bash
   cat output/subtitle_data.json
   ```
   - 确认每句的 start_time 和 end_time 是否连续
   - 确认总时长是否与 durations.json 一致

3. 播放单个段落视频：
   ```bash
   open output/videos/segment_01.mp4
   ```
   - 检查单个段落内字幕是否同步
   - 如果单个段落同步，问题在拼接环节
   - 如果单个段落不同步，问题在字幕生成环节

**解决方案**：
- 如果 durations.json 不准确：重新生成音频
  ```bash
  python3 scripts/generate_audio.py --preview "obsidian-docs/预览/xxx.md"
  ```
- 如果字幕时长估算有误差：这是正常的（±0.5秒），可以接受
- 如果拼接时时间轴错位：检查 compose_video.py 的拼接逻辑

---

### 问题 3：字幕文字太长，超出屏幕

**现象**：
- 字幕文字被截断
- 字幕超出画面边界

**原因**：
- 句子超过30个字符（单行最大宽度）
- 换行逻辑没有正确处理

**解决方案**：
1. 在预览文档编写时，控制句子长度
2. 检查 `generate_subtitle_images.py` 的换行逻辑：
   ```python
   def process_long_sentence(sentence, max_chars=30):
       # 优先在逗号处插入换行
       # 如果没有合适的逗号，强制截断
   ```

3. 如果需要调整最大字符数：
   ```python
   MAX_CHARS_PER_LINE = 30  # 可以调整这个值
   ```

---
