#!/usr/bin/env python3
"""
字幕PNG生成脚本
按句子分段生成字幕图片，支持时长估算和长度检查

输入：
  - output/audio/durations.json - 段落总时长
  - 预览文档（--preview参数）- 口播稿文本

输出：
  - output/subtitle_frames/seg01_sent01.png ...
  - output/subtitle_data.json - 时间轴数据
"""

import argparse
import json
import os
import re
import sys
sys.path.insert(0, 'scripts')
from pathlib import Path
from playwright.sync_api import sync_playwright
from parse_preview import parse_preview


# ── 配置参数 ────────────────────────────────────────────────────────────────

CANVAS_WIDTH = 1080
CANVAS_HEIGHT = 1440
SUBTITLE_MARGIN = 55  # 左右边距
FONT_SIZE = 32
CHAR_WIDTH = 32  # 中文字符约等宽

MAX_WIDTH = CANVAS_WIDTH - 2 * SUBTITLE_MARGIN  # 970px
MAX_CHARS_PER_LINE = MAX_WIDTH // CHAR_WIDTH    # 30字

HTML_TEMPLATE = """<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        body {
            width: 1080px;
            height: 1440px;
            background: transparent;
            position: relative;
        }
        .subtitle {
            position: absolute;
            bottom: 60px;
            left: 55px;
            right: 55px;
            font-family: 'PingFang SC', 'Microsoft YaHei', sans-serif;
            font-size: 32px;
            font-weight: 500;
            color: white;
            text-align: center;
            line-height: 1.5;
            text-shadow:
                -2px -2px 0 #000, 2px -2px 0 #000,
                -2px  2px 0 #000, 2px  2px 0 #000,
                -2px  0   0 #000, 2px  0   0 #000,
                 0   -2px 0 #000, 0    2px 0 #000;
            white-space: pre-line;
        }
    </style>
</head>
<body>
    <div class="subtitle">{subtitle_text}</div>
</body>
</html>"""


# ── 分句与时长估算 ──────────────────────────────────────────────────────────

def split_sentences(text):
    """按标点符号分句"""
    sentences = re.split(r'([。！？；])', text)
    result = []
    for i in range(0, len(sentences)-1, 2):
        sentence = sentences[i] + sentences[i+1]
        sentence = sentence.strip()
        if sentence:
            result.append(sentence)
    if len(sentences) % 2 == 1 and sentences[-1].strip():
        result.append(sentences[-1].strip())
    return result if result else [text]


def estimate_sentence_durations(sentences, total_duration):
    """按字数比例估算每个句子的时长"""
    total_chars = sum(len(s) for s in sentences)
    durations = []
    cumulative_time = 0.0

    for sentence in sentences:
        char_count = len(sentence)
        duration = (char_count / total_chars) * total_duration
        durations.append({
            'text': sentence,
            'duration': duration,
            'start_time': cumulative_time,
            'end_time': cumulative_time + duration
        })
        cumulative_time += duration

    return durations


def process_long_sentence(sentence, max_chars=MAX_CHARS_PER_LINE):
    """处理超长句子：插入换行或截断"""
    if len(sentence) <= max_chars:
        return sentence

    if '\n' in sentence:
        lines = sentence.split('\n')
        processed_lines = []
        for line in lines:
            if len(line) <= max_chars:
                processed_lines.append(line)
            else:
                processed_lines.append(line[:max_chars] + '...')
        return '\n'.join(processed_lines)

    comma_positions = [i for i, c in enumerate(sentence) if c in '，、']
    target_pos = len(sentence) // 2
    best_comma = None
    min_distance = float('inf')

    for pos in comma_positions:
        if 15 <= pos <= 25:
            distance = abs(pos - target_pos)
            if distance < min_distance:
                min_distance = distance
                best_comma = pos

    if best_comma:
        return sentence[:best_comma+1] + '\n' + sentence[best_comma+1:]

    return sentence[:max_chars] + '...'


# ── PNG渲染 ─────────────────────────────────────────────────────────────────

def render_subtitle_png(text, output_file):
    """使用Playwright渲染字幕PNG"""
    html = HTML_TEMPLATE.replace('{subtitle_text}', text)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={'width': CANVAS_WIDTH, 'height': CANVAS_HEIGHT})
        page.set_content(html)
        page.screenshot(path=output_file, full_page=True, omit_background=True)
        browser.close()


# ── 主函数 ──────────────────────────────────────────────────────────────────

def generate_subtitle_images(preview_path):
    """生成所有字幕PNG和时间轴数据"""
    with open('output/audio/durations.json') as f:
        durations_data = json.load(f)

    segments_data = parse_preview(preview_path)
    output_dir = Path("output/subtitle_frames")
    output_dir.mkdir(parents=True, exist_ok=True)

    subtitle_data = {"segments": []}

    for i, seg_data in enumerate(segments_data, 1):
        tts_text = seg_data['tts']
        total_duration = durations_data["segments"][i-1]["duration"]

        sentences = split_sentences(tts_text)
        sentence_durations = estimate_sentence_durations(sentences, total_duration)

        segment_info = {
            "segment_index": i,
            "total_duration": total_duration,
            "sentences": []
        }

        for j, sent_info in enumerate(sentence_durations, 1):
            processed_text = process_long_sentence(sent_info['text'])
            png_file = f"output/subtitle_frames/seg{i:02d}_sent{j:02d}.png"

            render_subtitle_png(processed_text, png_file)

            segment_info["sentences"].append({
                "text": processed_text,
                "duration": sent_info['duration'],
                "start_time": sent_info['start_time'],
                "end_time": sent_info['end_time'],
                "png_file": png_file
            })

            print(f"✅ 生成字幕: seg{i:02d}_sent{j:02d} ({sent_info['duration']:.2f}s)")

        subtitle_data["segments"].append(segment_info)

    with open("output/subtitle_data.json", 'w', encoding='utf-8') as f:
        json.dump(subtitle_data, f, indent=2, ensure_ascii=False)

    print(f"\n✅ 所有字幕PNG生成完成！")
    print(f"输出目录：output/subtitle_frames/")
    print(f"时间轴数据：output/subtitle_data.json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview", default=os.environ.get("PREVIEW_FILE"))
    args = parser.parse_args()

    if not args.preview:
        print("❌ 请指定 --preview 预览文档路径")
        exit(1)

    generate_subtitle_images(args.preview)
