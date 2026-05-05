#!/usr/bin/env python3
"""
HTML 转 PNG 脚本
使用 Playwright 渲染 HTML 并截图
"""

import asyncio
from pathlib import Path
from playwright.async_api import async_playwright


async def html_to_png(html_files, output_dir="output/frames", width=1080, height=1440):
    """
    将 HTML 文件转换为 PNG 图片

    Args:
        html_files: HTML 文件路径列表
        output_dir: 输出目录
        width: 画布宽度
        height: 画布高度
    """
    Path(output_dir).mkdir(parents=True, exist_ok=True)

    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={'width': width, 'height': height})

        for i, html_file in enumerate(html_files, 1):
            output_file = f"{output_dir}/frame_{i:02d}.png"

            # 加载 HTML
            await page.goto(f"file://{Path(html_file).absolute()}")
            await page.wait_for_load_state('networkidle')

            # 截图
            await page.screenshot(path=output_file, full_page=False)
            print(f"✅ 生成图片: {output_file}")

        await browser.close()


if __name__ == "__main__":
    # 生成所有 6 张大字报
    html_files = [
        "output/html/segment_01.html",
        "output/html/segment_02.html",
        "output/html/segment_03.html",
        "output/html/segment_04.html",
        "output/html/segment_05.html",
        "output/html/segment_06.html",
    ]

    asyncio.run(html_to_png(html_files))
