#!/usr/bin/env python3
"""
MiniMax TTS 配音生成脚本
从预览文档提取口播文案，生成音频文件

⚠️ Token Plan 用户注意：
1. API 端点：/v1/t2a_v2（不是 /v1/text_to_speech）
2. 模型名称：speech-2.8-hd（不是 speech-02-turbo）
3. 响应格式：JSON 包含十六进制编码的音频，需要解码
4. API Key：以 sk-cp- 开头的 Token Plan 专用 Key
"""

import argparse
import json
import os
import requests
import binascii
import subprocess
from pathlib import Path
from parse_preview import parse_preview


class MinimaxTTS:
    def __init__(self, config_path="config/minimax.json"):
        with open(config_path) as f:
            self.config = json.load(f)

    def generate_audio(self, text, output_file):
        """生成单段音频"""
        response = requests.post(
            f"{self.config['endpoint']}/v1/t2a_v2",
            headers={
                "Authorization": f"Bearer {self.config['api_key']}",
                "Content-Type": "application/json"
            },
            json={
                "text": text,
                "model": self.config['model'],
                "voice_setting": {
                    "voice_id": self.config['voice_id'],
                    "speed": self.config.get('speed', 1.1)
                },
                "audio_setting": {
                    "sample_rate": 32000,
                    "bitrate": 128000,
                    "format": "mp3"
                }
            }
        )

        if response.status_code == 200:
            # 解码十六进制音频数据
            try:
                data = response.json()
                audio_hex = data['data']['audio']
                audio_bytes = binascii.unhexlify(audio_hex)

                with open(output_file, 'wb') as f:
                    f.write(audio_bytes)
                print(f"✅ 生成音频: {output_file}")
                return True
            except Exception as e:
                print(f"❌ 解码失败: {e}")
                return False
        else:
            print(f"❌ 生成失败: {response.text[:200]}")
            return False

    def generate_batch(self, texts, output_dir="output/audio"):
        """批量生成音频并计算时长"""
        Path(output_dir).mkdir(parents=True, exist_ok=True)

        segments_data = []
        for i, text in enumerate(texts, 1):
            output_file = f"{output_dir}/segment_{i:02d}.mp3"
            if self.generate_audio(text, output_file):
                # 计算音频时长
                duration = self._get_duration(output_file)
                segments_data.append({
                    "index": i,
                    "file": f"segment_{i:02d}.mp3",
                    "duration": duration
                })

        # 保存时长信息
        durations_file = f"{output_dir}/durations.json"
        total_duration = sum(seg["duration"] for seg in segments_data)
        with open(durations_file, 'w') as f:
            json.dump({
                "segments": segments_data,
                "total_duration": total_duration
            }, f, indent=2)

        print(f"\n✅ 所有音频生成完成！总时长：{total_duration:.2f}秒")
        return segments_data

    def _get_duration(self, audio_file):
        """使用ffprobe获取音频时长"""
        cmd = [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            audio_file
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        return float(result.stdout.strip())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview", default=os.environ.get("PREVIEW_FILE"), required=False)
    args = parser.parse_args()

    if not args.preview:
        print("❌ 请指定 --preview 预览文档路径")
        exit(1)

    segments = parse_preview(args.preview)
    tts = MinimaxTTS()
    texts = [seg['tts'] for seg in segments]
    tts.generate_batch(texts)
