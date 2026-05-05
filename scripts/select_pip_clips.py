#!/usr/bin/env python3
"""
画中画素材选择脚本

段落位置规则：
  - 第一段（first）：可用 opening + daily + emotion，禁用 ending
  - 最后一段（last）：先用 daily + emotion 填充，最后强制加 ending 素材
  - 中间段落（middle）：只用 daily + emotion，禁用 opening 和 ending

拼接逻辑：
  普通段落 = 瞬间动作（情绪匹配，播放一次）+ 可循环动作（填充剩余时间）
  无情绪匹配时 = 导演式组合（日常素材随机搭配）+ 可循环填充
  最后一段 = 普通逻辑（不含ending）+ ending素材（强制放最后）

可循环素材（持续单一动作，无明确开始/结束）：
  - typing-front, typing-left-side, typing-right-side, daze
"""

import argparse
import json
import os
import random
import sys
sys.path.insert(0, 'scripts')
from parse_preview import parse_preview


# ── 素材库定义 ──────────────────────────────────────────────────────────────

CLIPS = {
    # Opening
    "greet-point-up": {
        "duration": 5.04,
        "emotions": ["friendly", "welcoming", "opening"],
        "loopable": False,
        "priority": "P0",
        "maxReuse": 1,
        "category": "opening",
        "file": "01-opening/greet-point-up.mov"
    },

    # Daily - 可循环
    "typing-front": {
        "duration": 5.04,
        "emotions": ["focused", "working", "neutral"],
        "loopable": True,
        "priority": "P1",
        "maxReuse": 99,  # 循环填充用，不限次数
        "category": "daily",
        "file": "02-daily/typing-front.mov"
    },
    "typing-left-side": {
        "duration": 5.04,
        "emotions": ["focused", "working", "neutral"],
        "loopable": True,
        "priority": "P1",
        "maxReuse": 99,
        "category": "daily",
        "file": "02-daily/typing-left-side.mov"
    },
    "typing-right-side": {
        "duration": 5.04,
        "emotions": ["focused", "working", "neutral"],
        "loopable": True,
        "priority": "P1",
        "maxReuse": 99,
        "category": "daily",
        "file": "02-daily/typing-right-side.mov"
    },

    # Daily - 不可循环
    "typing-think-type": {
        "duration": 5.04,
        "emotions": ["thinking", "confused"],
        "loopable": False,
        "priority": "P1",
        "maxReuse": 2,
        "category": "daily",
        "file": "02-daily/typing-think-type.mov"
    },
    "drinking-coffee": {
        "duration": 5.04,
        "emotions": ["relaxed", "casual"],
        "loopable": False,
        "priority": "P1",
        "maxReuse": 1,
        "category": "daily",
        "file": "02-daily/drinking-coffee.mov"
    },
    "quote-action": {
        "duration": 2.37,
        "emotions": ["citing", "referencing"],
        "loopable": False,
        "priority": "P1",
        "maxReuse": 2,
        "category": "daily",
        "file": "02-daily/quote-action.mov"
    },
    "point-top-left": {
        "duration": 1.74,
        "emotions": ["guiding", "pointing"],
        "loopable": False,
        "priority": "P0",
        "maxReuse": 2,
        "category": "daily",
        "file": "02-daily/point-top-left.mov"
    },

    # Emotion - 不可循环
    "shocked-look-up": {
        "duration": 0.84,
        "emotions": ["shocked", "surprised"],
        "loopable": False,
        "priority": "P1",
        "maxReuse": 2,
        "category": "emotion",
        "file": "03-emotion/shocked-look-up.mov"
    },
    "surprised-cover-mouth": {
        "duration": 1.21,
        "emotions": ["surprised", "shocked"],
        "loopable": False,
        "priority": "P1",
        "maxReuse": 2,
        "category": "emotion",
        "file": "03-emotion/surprised-cover-mouth.mov"
    },
    "thumbs-up": {
        "duration": 1.79,
        "emotions": ["positive", "approving"],
        "loopable": False,
        "priority": "P0",
        "maxReuse": 2,
        "category": "emotion",
        "file": "03-emotion/thumbs-up.mov"
    },
    "think-confused": {
        "duration": 5.04,
        "emotions": ["thinking", "confused"],
        "loopable": False,  # 看镜头→低头，有动作变化
        "priority": "P1",
        "maxReuse": 2,
        "category": "emotion",
        "file": "03-emotion/think-confused.mov"
    },
    "scratch-head-awkward": {
        "duration": 5.02,
        "emotions": ["awkward", "embarrassed"],
        "loopable": False,
        "priority": "P1",
        "maxReuse": 2,
        "category": "emotion",
        "file": "03-emotion/scratch-head-awkward.mov"
    },
    "careful-nod": {
        "duration": 2.51,
        "emotions": ["careful", "hesitant"],
        "loopable": False,
        "priority": "P1",
        "maxReuse": 2,
        "category": "emotion",
        "file": "03-emotion/careful-nod.mov"
    },
    "typing-stop-daze": {
        "duration": 3.67,
        "emotions": ["confused", "lost"],
        "loopable": False,  # 打字→停→发呆，有动作变化
        "priority": "P1",
        "maxReuse": 2,
        "category": "emotion",
        "file": "03-emotion/typing-stop-daze.mov"
    },
    "daze": {
        "duration": 2.72,
        "emotions": ["blank", "zoned-out"],
        "loopable": True,  # 持续发呆，可循环
        "priority": "P2",
        "maxReuse": 99,
        "category": "emotion",
        "file": "03-emotion/daze.mov"
    },
    "refuse-action": {
        "duration": 1.14,
        "emotions": ["refusing", "negative"],
        "loopable": False,
        "priority": "P1",
        "maxReuse": 2,
        "category": "emotion",
        "file": "03-emotion/refuse-action.mov"
    },
    "play-lobster-doll": {
        "duration": 2.58,
        "emotions": ["playful", "casual"],
        "loopable": False,
        "priority": "P2",
        "maxReuse": 1,
        "category": "emotion",
        "file": "03-emotion/play-lobster-doll.mov"
    },

    # Ending - 不可循环（只用于最后一段，且必须放在最后）
    "wave-goodbye": {
        "duration": 1.81,
        "emotions": ["friendly", "casual", "ending"],
        "loopable": False,
        "priority": "P0",
        "maxReuse": 1,
        "category": "ending",
        "file": "04-ending/wave-goodbye.mov"
    },
    "wave-goodbye-2": {
        "duration": 1.72,
        "emotions": ["friendly", "casual", "ending"],
        "loopable": False,
        "priority": "P0",
        "maxReuse": 1,
        "category": "ending",
        "file": "04-ending/wave-goodbye-2.mov"
    },
    "typing-look-up-wave": {
        "duration": 3.72,
        "emotions": ["friendly", "casual", "ending"],
        "loopable": False,
        "priority": "P0",
        "maxReuse": 1,
        "category": "ending",
        "file": "04-ending/typing-look-up-wave.mov"
    },
    "close-laptop": {
        "duration": 2.95,
        "emotions": ["satisfied", "done", "ending"],
        "loopable": False,
        "priority": "P1",
        "maxReuse": 1,
        "category": "ending",
        "file": "04-ending/close-laptop.mov"
    },
}

# 可循环素材的轮换顺序（用于填充剩余时间，三个打字角度轮换）
LOOPABLE_ROTATION = ["typing-front", "typing-left-side", "typing-right-side"]

# 无情绪匹配时导演式组合的候选日常素材（不可循环的日常/情绪素材）
DIRECTOR_PICKS = ["drinking-coffee", "typing-think-type", "quote-action"]


# ── 选择逻辑 ────────────────────────────────────────────────────────────────

class PipSelector:
    def __init__(self):
        self.used_counts = {}
        self._loopable_rotation_index = 0  # 轮换游标

    def select(self, emotions, duration, segment_name="", position="middle"):
        """
        为一个段落选择画中画素材序列。

        position: "first" | "last" | "middle"
          - first:  可用 opening + daily + emotion，禁用 ending
          - last:   先用 daily + emotion 填充，最后强制加 ending 素材
          - middle: 只用 daily + emotion，禁用 opening 和 ending

        返回：[
            {"id": ..., "file": ..., "clip_duration": ..., "target_duration": ..., "loopable": ...},
            ...
        ]
        """
        result = []

        if position == "last":
            result = self._select_last(emotions, duration, segment_name)
        else:
            result = self._select_normal(emotions, duration, segment_name, position)

        # 日志
        ids = " + ".join(
            f"{r['id']}({r['target_duration']:.1f}s)" for r in result
        )
        print(f"  ✅ {segment_name}[{position}]: {ids}")

        return result

    def _select_normal(self, emotions, duration, segment_name, position):
        """普通段落（first/middle）的选择逻辑"""
        result = []
        remaining = duration

        # 确定允许的 category
        if position == "first":
            allowed_categories = ["opening", "daily", "emotion"]
        else:
            allowed_categories = ["daily", "emotion"]

        # 1. 先选一个情绪匹配的不可循环素材
        onetime = self._pick_onetime(emotions, allowed_categories)
        if onetime:
            clip_id, clip = onetime
            play_duration = min(clip["duration"], remaining)
            result.append(self._make_clip_entry(clip_id, clip, play_duration, loopable=False))
            self.used_counts[clip_id] = self.used_counts.get(clip_id, 0) + 1
            remaining -= play_duration
        else:
            # 无情绪匹配时：导演式组合，主动选一个日常素材
            director_pick = self._pick_director(allowed_categories)
            if director_pick and remaining > 1.0:
                clip_id, clip = director_pick
                play_duration = min(clip["duration"], remaining)
                result.append(self._make_clip_entry(clip_id, clip, play_duration, loopable=False))
                self.used_counts[clip_id] = self.used_counts.get(clip_id, 0) + 1
                remaining -= play_duration

        # 2. 用可循环素材填充剩余时间（轮换角度）
        if remaining > 0.1:
            loop_clip = self._pick_loopable_rotate()
            if loop_clip:
                clip_id, clip = loop_clip
                result.append(self._make_clip_entry(clip_id, clip, remaining, loopable=True))

        return result

    def _select_last(self, emotions, duration, segment_name):
        """最后一段的选择逻辑：先填充日常/情绪素材，最后强制追加 ending 素材"""
        result = []

        # 先挑选 ending 素材（确定其时长）
        ending = self._pick_ending()
        if not ending:
            print(f"  ⚠️  {segment_name}: 没有可用的 ending 素材，降级为普通选择")
            return self._select_normal(emotions, duration, segment_name, "middle")

        ending_id, ending_clip = ending
        ending_duration = ending_clip["duration"]

        # 中间填充时长 = 总时长 - ending 素材时长
        fill_duration = duration - ending_duration

        if fill_duration > 0.5:
            # 先按普通逻辑填充中间（禁用 opening 和 ending）
            fill_result = self._select_normal(emotions, fill_duration, segment_name, "middle")
            result.extend(fill_result)

        # 最后强制追加 ending 素材
        result.append(self._make_clip_entry(ending_id, ending_clip, ending_duration, loopable=False))
        self.used_counts[ending_id] = self.used_counts.get(ending_id, 0) + 1

        return result

    def _pick_onetime(self, emotions, allowed_categories):
        """选一个情绪匹配的不可循环素材（受 category 限制）"""
        candidates = []
        for clip_id, clip in CLIPS.items():
            if clip["loopable"]:
                continue
            if clip.get("category") not in allowed_categories:
                continue
            used = self.used_counts.get(clip_id, 0)
            if used >= clip["maxReuse"]:
                continue
            score = sum(1 for e in emotions if e in clip["emotions"])
            if score > 0:
                candidates.append((clip_id, clip, score))

        if not candidates:
            return None

        priority_order = {"P0": 0, "P1": 1, "P2": 2}
        candidates.sort(key=lambda x: (priority_order.get(x[1]["priority"], 3), -x[2]))
        clip_id, clip, _ = candidates[0]
        return clip_id, clip

    def _pick_director(self, allowed_categories):
        """无情绪匹配时，导演式主动选一个日常素材（从候选池随机，但尊重 maxReuse）"""
        candidates = []
        for clip_id in DIRECTOR_PICKS:
            clip = CLIPS.get(clip_id)
            if not clip:
                continue
            if clip.get("category") not in allowed_categories:
                continue
            used = self.used_counts.get(clip_id, 0)
            if used >= clip["maxReuse"]:
                continue
            candidates.append((clip_id, clip))

        if not candidates:
            return None

        # 随机选一个，增加多样性
        return random.choice(candidates)

    def _pick_loopable_rotate(self):
        """轮换选择可循环素材（三个打字角度依次轮换）"""
        for _ in range(len(LOOPABLE_ROTATION)):
            clip_id = LOOPABLE_ROTATION[self._loopable_rotation_index % len(LOOPABLE_ROTATION)]
            self._loopable_rotation_index += 1
            clip = CLIPS.get(clip_id)
            if clip:
                return clip_id, clip
        # fallback 到 daze
        clip_id = "daze"
        return clip_id, CLIPS[clip_id]

    def _pick_ending(self):
        """选一个 ending 素材（按优先级，每个只用1次）"""
        ending_order = ["wave-goodbye", "wave-goodbye-2", "typing-look-up-wave", "close-laptop"]
        for clip_id in ending_order:
            clip = CLIPS.get(clip_id)
            if not clip:
                continue
            used = self.used_counts.get(clip_id, 0)
            if used < clip["maxReuse"]:
                return clip_id, clip
        return None

    def _make_clip_entry(self, clip_id, clip, target_duration, loopable):
        return {
            "id": clip_id,
            "file": f"assets/pip-clips/{clip['file']}",
            "clip_duration": clip["duration"],
            "target_duration": target_duration,
            "loopable": loopable
        }


# ── 主函数 ──────────────────────────────────────────────────────────────────

def select_all_pip_clips(preview_path=None):
    with open("output/audio/durations.json") as f:
        durations_data = json.load(f)
    durations = [seg["duration"] for seg in durations_data["segments"]]

    if preview_path:
        preview_segments = parse_preview(preview_path)
        segments = []
        for i, seg in enumerate(preview_segments):
            # 提取情绪标签：shocked, surprised（震惊、好奇）→ ["shocked", "surprised"]
            emotion_str = seg['pip_emotion'].split('（')[0]  # 去掉中文注释
            emotions = [e.strip() for e in emotion_str.split(',') if e.strip()]
            segments.append({
                "name": f"段落{i+1}",
                "emotions": emotions,
                "duration": durations[i]
            })
    else:
        segments = [
            {"name": f"段落{i+1}", "emotions": ["friendly"], "duration": durations[i]}
            for i in range(len(durations))
        ]

    selector = PipSelector()
    print("开始选择画中画素材...")
    print("=" * 60)

    total = len(segments)
    selected = []
    for i, seg in enumerate(segments, 1):
        # 判断段落位置
        if i == 1:
            position = "first"
        elif i == total:
            position = "last"
        else:
            position = "middle"

        clips = selector.select(
            emotions=seg["emotions"],
            duration=seg["duration"],
            segment_name=seg["name"],
            position=position
        )
        selected.append({
            "segment": i,
            "name": seg["name"],
            "position": position,
            "duration": seg["duration"],
            "clips": clips
        })

    print("=" * 60)
    print("✅ 画中画素材选择完成！")

    with open("output/pip_selection.json", "w", encoding="utf-8") as f:
        json.dump(selected, f, indent=2, ensure_ascii=False)

    return selected


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview", default=os.environ.get("PREVIEW_FILE"))
    args = parser.parse_args()
    select_all_pip_clips(args.preview)
