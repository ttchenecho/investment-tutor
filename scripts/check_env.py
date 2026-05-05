#!/usr/bin/env python3
"""
环境检查脚本
检查所有依赖和配置是否正确
"""

import json
import subprocess
import sys
from pathlib import Path


def check_python():
    """检查 Python 版本"""
    version = sys.version_info
    if version.major >= 3 and version.minor >= 8:
        print(f"✅ Python {version.major}.{version.minor}.{version.micro}")
        return True
    else:
        print(f"❌ Python 版本过低：{version.major}.{version.minor}.{version.micro}（需要 3.8+）")
        return False


def check_ffmpeg():
    """检查 FFmpeg"""
    try:
        result = subprocess.run(
            ["ffmpeg", "-version"],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            version_line = result.stdout.split('\n')[0]
            print(f"✅ FFmpeg: {version_line}")
            return True
    except:
        pass

    print("❌ FFmpeg 未安装或不在 PATH 中")
    print("   安装方法：brew install ffmpeg")
    return False


def check_playwright():
    """检查 Playwright"""
    try:
        import playwright
        print(f"✅ Playwright 已安装")

        # 检查浏览器
        try:
            result = subprocess.run(
                ["playwright", "install", "--dry-run", "chromium"],
                capture_output=True,
                text=True,
                timeout=5
            )
            if "chromium" in result.stdout.lower():
                print("   ✅ Chromium 浏览器已安装")
            return True
        except:
            print("   ⚠️  Chromium 浏览器可能未安装")
            print("   安装方法：playwright install chromium")
            return True
    except ImportError:
        print("❌ Playwright 未安装")
        print("   安装方法：pip install playwright")
        return False


def check_config():
    """检查配置文件"""
    config_file = Path("config/minimax.json")

    if not config_file.exists():
        print("❌ 配置文件不存在：config/minimax.json")
        print("   创建方法：cp config/minimax.json.example config/minimax.json")
        return False

    try:
        with open(config_file) as f:
            config = json.load(f)

        # 检查必需字段
        required_fields = ["api_key", "voice_id", "endpoint", "model"]
        missing_fields = [f for f in required_fields if f not in config]

        if missing_fields:
            print(f"❌ 配置文件缺少字段：{', '.join(missing_fields)}")
            return False

        # 检查 API Key 格式
        if not config["api_key"].startswith("sk-cp-"):
            print("⚠️  API Key 格式可能不正确（Token Plan 应以 sk-cp- 开头）")

        # 检查端点
        if config["endpoint"] not in ["https://api.minimax.chat", "https://api.minimaxi.com"]:
            print(f"⚠️  端点可能不正确：{config['endpoint']}")

        # 检查模型
        if config["model"] != "speech-2.8-hd":
            print(f"⚠️  模型名称可能不正确：{config['model']}（推荐：speech-2.8-hd）")

        print("✅ 配置文件格式正确")
        return True

    except json.JSONDecodeError:
        print("❌ 配置文件 JSON 格式错误")
        return False
    except Exception as e:
        print(f"❌ 读取配置文件失败：{e}")
        return False


def check_font():
    """检查字体"""
    font_file = Path.home() / "Library/Fonts/Kosefont-JP.ttf"

    if font_file.exists():
        print(f"✅ 字体已安装：{font_file}")
        return True
    else:
        print(f"⚠️  字体未安装：{font_file}")
        print("   下载地址：https://github.com/lxgw/kose-font")
        return False


def check_assets():
    """检查素材目录"""
    assets_dir = Path("assets")

    if not assets_dir.exists():
        print("❌ 素材目录不存在：assets/")
        print("   创建软链接：ln -s ~/chentiti-video-assets assets")
        return False

    if not assets_dir.is_symlink():
        print("⚠️  assets/ 不是软链接")

    # 检查画中画素材
    pip_dir = assets_dir / "pip-clips"
    if not pip_dir.exists():
        print("❌ 画中画素材目录不存在：assets/pip-clips/")
        return False

    print("✅ 素材目录正常")
    return True


def check_obsidian():
    """检查 Obsidian 文档目录"""
    obsidian_dir = Path("obsidian-docs")

    if not obsidian_dir.exists():
        print("⚠️  Obsidian 文档目录不存在：obsidian-docs/")
        print("   创建软链接：ln -s '~/Documents/Obsidian 库/05-自媒体视频' obsidian-docs")
        return False

    print("✅ Obsidian 文档目录正常")
    return True


def main():
    print("=" * 60)
    print("环境检查")
    print("=" * 60)

    checks = [
        ("Python", check_python),
        ("FFmpeg", check_ffmpeg),
        ("Playwright", check_playwright),
        ("配置文件", check_config),
        ("字体", check_font),
        ("素材目录", check_assets),
        ("Obsidian 文档", check_obsidian),
    ]

    results = []
    for name, check_func in checks:
        print(f"\n检查 {name}...")
        results.append(check_func())

    print("\n" + "=" * 60)
    passed = sum(results)
    total = len(results)

    if passed == total:
        print(f"✅ 所有检查通过（{passed}/{total}）")
        print("可以开始生成视频了！")
    else:
        print(f"⚠️  部分检查未通过（{passed}/{total}）")
        print("请根据上面的提示修复问题")

    print("=" * 60)


if __name__ == "__main__":
    main()
