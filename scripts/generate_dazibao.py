#!/usr/bin/env python3
"""
大字报 HTML 生成脚本
根据预览文档生成大字报 HTML 文件

布局参数（基于实际截图测量）：
- 画布：1080 x 1440（3:4 竖屏）
- 大字报区域：上方 65px，左 61px，右 79px
- 画中画：直径 300px，距右 53px，距底 111px
- 字幕区域：高 60px，距底 60px，左右 55px
- 字体：Kosefont-JP（小濑字体）
- 字体大小：标题 56px，正文 36px
- 背景：纯白色 #FFFFFF
"""

import argparse
import os
import json
from pathlib import Path
from parse_preview import parse_preview, dazibao_text_to_html
from layout_validator import LayoutValidator


class DazibaGenerator:
    def __init__(self):
        self.canvas_width = 1080
        self.canvas_height = 1440

        # 加载设计约束
        config_path = Path(__file__).parent.parent / "config" / "design-constraints.json"
        with open(config_path, 'r', encoding='utf-8') as f:
            self.constraints = json.load(f)

        # 初始化验证器
        self.validator = LayoutValidator()

        # 布局参数（从截图测量）
        self.dazibao_top = 65
        self.dazibao_left = 61
        self.dazibao_right = 79

        # 画中画参数
        self.pip_diameter = 300
        self.pip_right = 53
        self.pip_bottom = 111  # 字幕上方

        # 字幕参数
        self.subtitle_height = 60
        self.subtitle_bottom = 60
        self.subtitle_margin = 55

        # 字体参数
        self.font_family = "Kosefont-JP"
        self.title_size = 68  # 从56增大到68
        self.text_size = 44   # 从36增大到44
        self.line_height = 1.6

        # 颜色
        self.bg_color = "#FFFFFF"
        self.text_color = "#000000"
        self.accent_color = "#FF6B35"  # 橙色强调

    def generate_html(self, content, output_file, is_first=False):
        """生成单张大字报 HTML"""

        # 计算大字报可用区域
        dazibao_width = self.canvas_width - self.dazibao_left - self.dazibao_right

        # 计算底部安全区（字幕 + 画中画）
        pip_top = self.canvas_height - self.pip_bottom - self.pip_diameter
        subtitle_top = self.canvas_height - self.subtitle_bottom - self.subtitle_height
        safe_bottom = min(pip_top, subtitle_top) - 40  # 额外 40px 间距

        dazibao_height = safe_bottom - self.dazibao_top

        # 第一帧（封面）特殊处理
        if is_first:
            title_size = 127  # 超大标题，吸引注意力
            text_size = 53    # 副标题
            padding = "200px 80px"  # 适中位置，为画中画和字幕留空间
        else:
            title_size = self.title_size
            text_size = self.text_size
            padding = "200px 80px"  # 统一从顶部200px开始

        html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width={self.canvas_width}, height={self.canvas_height}">
    <title>大字报</title>
    <style>
        @font-face {{
            font-family: '{self.font_family}';
            src: url('file:///Users/admin/Library/Fonts/Kosefont-JP.ttf');
        }}

        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}

        body {{
            width: {self.canvas_width}px;
            height: {self.canvas_height}px;
            background: {self.bg_color};
            font-family: '{self.font_family}', 'PingFang SC', 'Microsoft YaHei', sans-serif;
            color: {self.text_color};
            overflow: hidden;
        }}

        .container {{
            width: 100%;
            height: 100%;
            padding: {padding};
            display: flex;
            flex-direction: column;
            justify-content: flex-start;
            align-items: center;
        }}

        .title {{
            font-size: {title_size}px;
            font-weight: 700;
            line-height: 1.2;
            margin-bottom: 30px;
            text-align: center;
            word-wrap: break-word;
        }}

        .title .highlight {{
            color: {self.accent_color};
        }}

        .keyword {{
            background: {self.accent_color};
            color: #FFFFFF;
            padding: 4px 16px;
            border-radius: 8px;
            display: inline-block;
            margin: 0 4px;
        }}

        .section {{
            margin-bottom: 25px;
        }}

        .section-title {{
            font-size: {text_size}px;
            font-weight: bold;
            margin-bottom: 15px;
            color: {self.accent_color};
        }}

        .text {{
            font-size: {text_size}px;
            line-height: {self.line_height};
            margin-bottom: 12px;
        }}

        .text-secondary {{
            font-size: {text_size - 6}px;
            line-height: {self.line_height};
            margin-bottom: 12px;
            color: #666666;
            margin-left: 20px;
        }}

        /* 封面特殊样式 */
        body.cover .text {{
            text-align: center;
        }}

        .text.small {{
            font-size: {text_size - 4}px;
        }}

        .arrow {{
            color: {self.accent_color};
            font-weight: bold;
        }}

        .checkmark {{
            color: #4CAF50;
        }}

        .cross {{
            color: #F44336;
        }}

        /* 对比布局样式 */
        .comparison-container {{
            width: 100%;
            max-width: 900px;
        }}

        /* 左右布局 */
        .comparison-horizontal {{
            display: flex;
            gap: 32px;
            align-items: stretch;
        }}

        .comparison-horizontal .comparison-left,
        .comparison-horizontal .comparison-right {{
            flex: 1;
        }}

        .comparison-horizontal .comparison-divider {{
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 48px;
            font-weight: 900;
            color: {self.accent_color};
            min-width: 80px;
        }}

        /* 上下布局 */
        .comparison-vertical {{
            display: flex;
            flex-direction: column;
            gap: 24px;
        }}

        .comparison-vertical .comparison-left,
        .comparison-vertical .comparison-right {{
            width: 100%;
        }}

        .comparison-vertical .comparison-divider {{
            text-align: center;
            font-size: 48px;
            font-weight: 900;
            color: {self.accent_color};
            padding: 16px 0;
        }}

        .comparison-left {{
            background: #F5F5F5;
            padding: 32px;
            border-radius: 16px;
        }}

        .comparison-right {{
            background: #E8F5E9;
            padding: 32px;
            border-radius: 16px;
        }}

        .comparison-title {{
            font-size: {text_size + 8}px;
            font-weight: 700;
            margin-bottom: 24px;
            text-align: center;
        }}

        .comparison-item {{
            font-size: {text_size}px;
            line-height: 1.6;
            margin-bottom: 16px;
        }}

        /* 流程图样式 - 竖向布局，确保不超出安全区 */
        .flow-container {{
            display: flex;
            flex-direction: column;
            align-items: center;
            gap: 16px;
            margin: 40px auto;
            max-width: 700px;
        }}

        .flow-step {{
            background: #FFF3E0;
            padding: 16px 32px;
            border-radius: 8px;
            font-size: {text_size}px;
            font-weight: 600;
            text-align: center;
            border: 2px solid {self.accent_color};
            width: 100%;
        }}

        .flow-step-circle {{
            display: none;
        }}

        .flow-step-text {{
            display: inline;
        }}

        .flow-arrow {{
            font-size: 36px;
            color: {self.accent_color};
            font-weight: 900;
            transform: rotate(90deg);
        }}

        .flow-step::before {{
            display: none;
        }}
    </style>
</head>
<body{"" if not is_first else ' class="cover"'}>
    <div class="container">
        {content}
    </div>
</body>
</html>"""

        # 保存文件
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html)

        print(f"✅ 生成 HTML: {output_file}")
        return True


def generate_all_dazibaos(preview_path):
    """从预览文档动态生成所有大字报 HTML"""
    generator = DazibaGenerator()
    segments = parse_preview(preview_path)

    for i, seg in enumerate(segments, 1):
        html_content = dazibao_text_to_html(seg['dazibao_text'], seg['is_first'])
        output_file = f"output/html/segment_{i:02d}.html"
        generator.generate_html(
            content=html_content,
            output_file=output_file,
            is_first=seg['is_first']
        )

    print(f"\n✅ 所有大字报 HTML 生成完成！共 {len(segments)} 张")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview", default=os.environ.get("PREVIEW_FILE"), required=False)
    args = parser.parse_args()

    if not args.preview:
        print("❌ 请指定 --preview 预览文档路径")
        exit(1)

    generate_all_dazibaos(args.preview)
