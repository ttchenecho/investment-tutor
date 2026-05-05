#!/usr/bin/env python3
"""
字幕生成脚本
生成 ASS 格式字幕文件
"""

import argparse
import json
import os
import sys
sys.path.insert(0, 'scripts')
from pathlib import Path
from parse_preview import parse_preview


class SubtitleGenerator:
    def __init__(self):
        self.canvas_width = 1080
        self.canvas_height = 1440

        # 字幕参数（从截图测量）
        self.subtitle_bottom = 60  # 距底部
        self.subtitle_margin = 55  # 左右边距

        # 字体参数
        self.font_name = "PingFang SC"  # 使用系统字体
        self.font_size = 32
        self.font_color = "&H00FFFFFF"  # 白色
        self.outline_color = "&H00000000"  # 黑色描边
        self.outline_width = 2

    def generate_ass(self, subtitles, output_file):
        """
        生成 ASS 字幕文件

        Args:
            subtitles: 字幕列表，格式：[{"start": 0.0, "end": 5.0, "text": "字幕内容"}, ...]
            output_file: 输出文件路径
        """

        # ASS 文件头
        ass_content = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {self.canvas_width}
PlayResY: {self.canvas_height}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{self.font_name},{self.font_size},{self.font_color},&H000000FF,{self.outline_color},&H00000000,0,0,0,0,100,100,0,0,1,{self.outline_width},0,2,{self.subtitle_margin},{self.subtitle_margin},{self.subtitle_bottom},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

        # 添加字幕事件
        for subtitle in subtitles:
            start_time = self._format_time(subtitle["start"])
            end_time = self._format_time(subtitle["end"])
            text = subtitle["text"].replace("\n", "\\N")  # ASS 换行符

            ass_content += f"Dialogue: 0,{start_time},{end_time},Default,,0,0,0,,{text}\n"

        # 保存文件
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(ass_content)

        print(f"✅ 生成字幕: {output_file}")
        return True

    def _format_time(self, seconds):
        """将秒数转换为 ASS 时间格式 (H:MM:SS.CC)"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        centisecs = int((seconds % 1) * 100)
        return f"{hours}:{minutes:02d}:{secs:02d}.{centisecs:02d}"


def generate_subtitles(preview_path=None):
    """生成完整视频的字幕"""
    generator = SubtitleGenerator()

    with open('output/audio/durations.json') as f:
        durations_data = json.load(f)

    if preview_path:
        segments_data = parse_preview(preview_path)
        subtitle_texts = [seg['tts'] for seg in segments_data]
    else:
        subtitle_texts = [seg.get('text', '') for seg in durations_data["segments"]]

    subtitles = []
    current_time = 0.0
    for i, segment in enumerate(durations_data["segments"]):
        duration = segment["duration"]
        subtitles.append({
            "start": current_time,
            "end": current_time + duration,
            "text": subtitle_texts[i] if i < len(subtitle_texts) else ""
        })
        current_time += duration

    output_file = "output/subtitles.ass"
    generator.generate_ass(subtitles, output_file)
    print(f"\n✅ 字幕生成完成！总时长：{current_time:.2f}秒")
    return output_file


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview", default=os.environ.get("PREVIEW_FILE"))
    args = parser.parse_args()
    generate_subtitles(args.preview)
