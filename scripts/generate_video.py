#!/usr/bin/env python3
"""
视频生成主脚本
一键从预览文档生成完整视频

用法：
    python3 scripts/generate_video.py --preview "obsidian-docs/预览/xxx.md"
"""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path


def run(cmd, env):
    result = subprocess.run(cmd, capture_output=True, text=True, env=env)
    if result.returncode != 0:
        print(result.stdout)
        print(result.stderr)
    return result


def main():
    parser = argparse.ArgumentParser(description="从预览文档生成视频")
    parser.add_argument("--preview", required=True, help="预览文档路径")
    parser.add_argument("--output", default="output/videos/final.mp4", help="输出视频路径")
    args = parser.parse_args()

    preview_file = Path(args.preview).resolve()
    if not preview_file.exists():
        print(f"❌ 预览文档不存在：{preview_file}")
        sys.exit(1)

    # 将预览文档路径通过环境变量传给子脚本
    env = {**os.environ, "PREVIEW_FILE": str(preview_file)}

    print("=" * 60)
    print("陈踢踢视频自动化生成")
    print("=" * 60)
    print(f"预览文档：{preview_file}")
    print(f"输出路径：{args.output}")
    print("=" * 60)

    steps = [
        ("[1/7] 生成配音",        ["python3", "scripts/generate_audio.py",    "--preview", str(preview_file)]),
        ("[2/7] 生成大字报 HTML", ["python3", "scripts/generate_dazibao.py",  "--preview", str(preview_file)]),
        ("[3/7] HTML 转 PNG",     ["python3", "scripts/html_to_png.py"]),
        ("[4/7] 生成字幕图片",    ["python3", "scripts/generate_subtitle_images.py", "--preview", str(preview_file)]),
        ("[5/7] 选择画中画素材",  ["python3", "scripts/select_pip_clips.py",  "--preview", str(preview_file)]),
        ("[6/7] 合成视频",        ["python3", "scripts/compose_video.py"]),
    ]

    for label, cmd in steps:
        print(f"\n{label}...")
        result = run(cmd, env)
        if result.returncode != 0:
            print(f"❌ 失败")
            sys.exit(1)
        print(f"✅ 完成")

    # 检查输出文件
    output_file = Path(args.output)
    if output_file.exists():
        size_mb = output_file.stat().st_size / (1024 * 1024)
        print("\n" + "=" * 60)
        print(f"✅ 视频生成成功！")
        print(f"文件：{output_file}")
        print(f"大小：{size_mb:.2f} MB")
        print("=" * 60)

        # 读取时长信息
        try:
            with open('output/audio/durations.json') as f:
                durations_data = json.load(f)
                total_duration = durations_data['total_duration']
                print(f"时长：{total_duration:.2f} 秒")
        except:
            pass

        subprocess.run(["open", str(output_file)])
    else:
        print(f"\n❌ 输出文件不存在：{output_file}")
        sys.exit(1)


if __name__ == "__main__":
    main()
