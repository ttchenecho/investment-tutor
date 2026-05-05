#!/usr/bin/env python3
"""
视频合成脚本
使用 FFmpeg 合成完整视频：大字报 + 配音 + 画中画 + 字幕 + follow-me CTA

画中画处理：
  - ProRes 4444 MOV 带透明通道（圆形遮罩）
  - overlay 使用 format=auto 正确处理 alpha 通道
  - 每段 = 瞬间动作（播放一次）+ 可循环动作（填充剩余时间）

结尾：
  - 自动拼接 follow-me.mp4（全屏 CTA，无需画中画）
"""

import json
import subprocess
from pathlib import Path


class VideoComposer:
    def __init__(self):
        self.canvas_width = 1080
        self.canvas_height = 1440
        self.fps = 30

        # 画中画参数（从截图测量，实际尺寸 = 参考图 × 2）
        self.pip_diameter = 300
        self.pip_right = 106   # 53 × 2
        self.pip_bottom = 222  # 111 × 2

        # 画中画左上角坐标
        self.pip_x = self.canvas_width - self.pip_right - self.pip_diameter
        self.pip_y = self.canvas_height - self.pip_bottom - self.pip_diameter

        # follow-me CTA 素材路径
        self.follow_me_file = "assets/raw-clips/结尾关注.mp4"

    def compose_video(self):
        print("开始合成视频...")
        print("=" * 60)

        with open("output/audio/durations.json") as f:
            durations_data = json.load(f)
        with open("output/pip_selection.json") as f:
            pip_data = json.load(f)

        # 1. 合成每个段落
        segment_videos = []
        for i in range(1, 7):
            v = self._compose_segment(i, durations_data, pip_data)
            if v:
                segment_videos.append(v)

        # 2. 拼接所有段落
        print("\n" + "=" * 60)
        print("拼接所有段落...")
        merged = self._concat_videos(segment_videos, "output/videos/merged.mp4")
        if not merged:
            return None

        # 3. 拼接 follow-me CTA
        print("拼接 follow-me CTA...")
        with_cta = self._append_follow_me(merged)

        # 字幕已在段落合成时烧录，无需单独处理
        final = with_cta

        print("=" * 60)
        print(f"✅ 视频合成完成！")
        print(f"输出文件：{final}")
        return final

    # ── 段落合成 ────────────────────────────────────────────────────────────

    def _compose_segment(self, segment_num, durations_data, pip_data):
        print(f"\n处理段落 {segment_num}...")

        duration = durations_data["segments"][segment_num - 1]["duration"]
        frame_file = f"output/frames/frame_{segment_num:02d}.png"
        audio_file = f"output/audio/segment_{segment_num:02d}.mp3"
        output_file = f"output/videos/segment_{segment_num:02d}.mp4"
        Path(output_file).parent.mkdir(parents=True, exist_ok=True)

        clips = pip_data[segment_num - 1].get("clips", [])

        if not clips:
            return self._compose_no_pip(frame_file, audio_file, duration, output_file)

        # 一次性在 FFmpeg 里完成：拼接画中画素材 + 叠加到大字报 + 叠加字幕
        return self._compose_with_pip(frame_file, audio_file, duration, clips, output_file, segment_num)

    def _compose_with_pip(self, frame_file, audio_file, duration, clips, output_file, segment_num):
        """
        一步合成：大字报 + 多个画中画素材（拼接后叠加）+ 音频 + 字幕PNG
        不生成中间文件，直接在 filter_complex 里完成所有操作
        """
        # 读取字幕数据
        segment_subtitles = None
        subtitle_data_file = Path("output/subtitle_data.json")
        if subtitle_data_file.exists():
            with open(subtitle_data_file) as f:
                subtitle_data = json.load(f)
            for seg in subtitle_data["segments"]:
                if seg["segment_index"] == segment_num:
                    segment_subtitles = seg["sentences"]
                    break

        cmd = ["ffmpeg", "-y"]

        # 输入 0：大字报图片
        cmd += ["-loop", "1", "-t", str(duration), "-i", frame_file]

        # 输入 1..n：画中画素材
        for clip in clips:
            if clip["loopable"]:
                # 可循环素材：循环播放到目标时长
                cmd += ["-stream_loop", "-1",
                        "-t", str(clip["target_duration"]),
                        "-i", clip["file"]]
            else:
                # 一次性动作：不裁剪，播放完整动作
                cmd += ["-i", clip["file"]]

        # 输入 n+1：音频
        audio_idx = len(clips) + 1
        cmd += ["-i", audio_file]

        # 输入 n+2..m：字幕PNG
        subtitle_start_idx = len(clips) + 2
        if segment_subtitles:
            for sent in segment_subtitles:
                cmd += ["-loop", "1", "-i", sent["png_file"]]

        # filter_complex：先拼接所有画中画素材，再缩放，再叠加，最后叠加字幕
        n = len(clips)
        filter_parts = []

        # 每个画中画素材处理
        for i, clip in enumerate(clips):
            if clip["loopable"]:
                # 可循环素材：裁剪到目标时长
                filter_parts.append(
                    f"[{i+1}:v]trim=duration={clip['target_duration']},setpts=PTS-STARTPTS[pip{i}]"
                )
            else:
                # 一次性动作：不裁剪，保持完整
                filter_parts.append(
                    f"[{i+1}:v]setpts=PTS-STARTPTS[pip{i}]"
                )

        # 拼接所有画中画素材
        concat_inputs = "".join(f"[pip{i}]" for i in range(n))
        filter_parts.append(
            f"{concat_inputs}concat=n={n}:v=1:a=0,scale={self.pip_diameter}:{self.pip_diameter}[pip_final]"
        )

        # 叠加到大字报（format=auto 处理 alpha 透明通道）
        filter_parts.append(
            f"[0:v][pip_final]overlay={self.pip_x}:{self.pip_y}:format=auto:shortest=1[with_pip]"
        )

        # 叠加字幕PNG（按时间轴，无淡入淡出）
        if segment_subtitles:
            current_layer = "with_pip"
            for i, sent in enumerate(segment_subtitles):
                sub_idx = subtitle_start_idx + i
                start_time = sent["start_time"]
                end_time = sent["end_time"]

                # 直接叠加字幕，用enable控制显示时间
                next_layer = f"tmp{i}" if i < len(segment_subtitles)-1 else "outv"
                filter_parts.append(
                    f"[{current_layer}][{sub_idx}:v]overlay=0:0:enable='between(t,{start_time},{end_time})'[{next_layer}]"
                )
                current_layer = next_layer
        else:
            # 没有字幕，直接输出
            filter_parts.append(f"[with_pip]copy[outv]")

        filter_complex = ";".join(filter_parts)

        cmd += [
            "-filter_complex", filter_complex,
            "-map", "[outv]",
            "-map", f"{audio_idx}:a",
            "-c:v", "libx264", "-preset", "medium", "-crf", "23",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k",
            "-t", str(duration), "-r", str(self.fps),
            output_file
        ]

        # 调试：打印FFmpeg命令
        print(f"\n[DEBUG] 段落{segment_num} FFmpeg命令：")
        print(" ".join(cmd[:20]))  # 只打印前20个参数
        print(f"[DEBUG] filter_complex: {filter_complex[:200]}...")
        print()

        try:
            result = subprocess.run(cmd, check=True, capture_output=True)
            print(f"  ✅ 生成：{output_file}")
            return output_file
        except subprocess.CalledProcessError as e:
            print(f"  ❌ 失败：{e.stderr.decode()[:400]}")
            # 降级：不带画中画
            return self._compose_no_pip(frame_file, audio_file, duration, output_file)

    def _compose_no_pip(self, frame_file, audio_file, duration, output_file):
        cmd = [
            "ffmpeg", "-y",
            "-loop", "1", "-t", str(duration), "-i", frame_file,
            "-i", audio_file,
            "-c:v", "libx264", "-preset", "medium", "-crf", "23",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
            "-t", str(duration), "-r", str(self.fps),
            "-shortest", output_file
        ]
        try:
            subprocess.run(cmd, check=True, capture_output=True)
            print(f"  ✅ 生成（无画中画）：{output_file}")
            return output_file
        except subprocess.CalledProcessError as e:
            print(f"  ❌ 失败：{e.stderr.decode()[:200]}")
            return None

    # ── 拼接 ────────────────────────────────────────────────────────────────

    def _concat_videos(self, videos, output_file):
        concat_file = Path("output/videos/concat_list.txt").absolute()
        with open(concat_file, "w") as f:
            for v in videos:
                f.write(f"file '{Path(v).absolute()}'\n")

        cmd = [
            "ffmpeg", "-y",
            "-f", "concat", "-safe", "0",
            "-i", str(concat_file),
            "-c", "copy",
            output_file
        ]
        try:
            subprocess.run(cmd, check=True, capture_output=True)
            print(f"✅ 拼接完成：{output_file}")
            return output_file
        except subprocess.CalledProcessError as e:
            print(f"❌ 拼接失败：{e.stderr.decode()[:200]}")
            return None

    def _append_follow_me(self, video_file):
        """在视频末尾拼接 follow-me CTA（全屏素材）

        注意：必须重新编码音频，统一采样率。
        主视频音频是 32000Hz（MiniMax TTS），follow-me 可能不同，
        用 copy 方式 concat 会导致音频时长计算错误，出现黑屏。
        """
        follow_me = Path(self.follow_me_file)
        if not follow_me.exists():
            print(f"⚠️  follow-me 素材不存在：{follow_me}，跳过")
            return video_file

        output_file = "output/videos/with_cta.mp4"

        cmd = [
            "ffmpeg", "-y",
            "-i", video_file,
            "-i", str(follow_me),
            "-filter_complex",
            "[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1[outv][outa]",
            "-map", "[outv]", "-map", "[outa]",
            "-c:v", "libx264", "-preset", "fast", "-crf", "23",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "44100",  # 统一采样率
            output_file
        ]

        try:
            subprocess.run(cmd, check=True, capture_output=True)
            print(f"✅ follow-me CTA 拼接完成：{output_file}")
            return output_file
        except subprocess.CalledProcessError as e:
            print(f"⚠️  follow-me 拼接失败：{e.stderr.decode()[:200]}，跳过")
            return video_file

    def _add_subtitles(self, video_file):
        """添加字幕（先尝试烧录，降级为嵌入流）"""

        subtitle_file = Path("output/subtitles.ass").absolute()
        output_file = "output/videos/final.mp4"

        # 先尝试烧录（需要 libass）
        try:
            subprocess.run([
                "ffmpeg", "-y", "-i", video_file,
                "-vf", f"subtitles={subtitle_file}",
                "-c:a", "copy", output_file
            ], check=True, capture_output=True)
            print(f"✅ 字幕烧录完成：{output_file}")
            return output_file
        except subprocess.CalledProcessError:
            pass

        # 降级：嵌入字幕流
        try:
            subprocess.run([
                "ffmpeg", "-y",
                "-i", video_file, "-i", str(subtitle_file),
                "-c:v", "copy", "-c:a", "copy", "-c:s", "mov_text",
                output_file
            ], check=True, capture_output=True)
            print(f"✅ 字幕嵌入完成（流方式，用 IINA/VLC 播放可见）：{output_file}")
            return output_file
        except subprocess.CalledProcessError as e:
            print(f"❌ 字幕添加失败，返回无字幕版本")
            return video_file


if __name__ == "__main__":
    composer = VideoComposer()
    composer.compose_video()
