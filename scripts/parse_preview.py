#!/usr/bin/env python3
"""
预览文档解析器
从标准格式的预览 Markdown 中提取各段落的口播稿、大字报内容、画中画情绪
"""

import re
from pathlib import Path


def parse_preview(preview_path):
    """
    解析预览文档，返回段落列表。
    每个段落包含：tts（口播稿）、dazibao_text（大字报纯文本）、pip_emotion、is_first
    """
    content = Path(preview_path).read_text(encoding='utf-8')

    # 按段落分割（### 段落 N：...）
    blocks = re.split(r'\n(?=### 段落 \d+)', content)
    segments = []

    for block in blocks:
        if not block.strip().startswith('### 段落'):
            continue

        seg = {'is_first': len(segments) == 0}

        # 口播稿
        m = re.search(r'\*\*口播稿：\*\*\n(.*?)(?=\n\*\*|\n---|\Z)', block, re.DOTALL)
        seg['tts'] = m.group(1).strip() if m else ''

        # 大字报内容（代码块内）
        m = re.search(r'\*\*大字报内容：\*\*\n```\n(.*?)```', block, re.DOTALL)
        seg['dazibao_text'] = m.group(1).strip() if m else ''

        # 画中画情绪
        m = re.search(r'\*\*画中画情绪：\*\*\s*(.*?)$', block, re.MULTILINE)
        seg['pip_emotion'] = m.group(1).strip() if m else ''

        if seg['tts']:
            segments.append(seg)

    return segments


def dazibao_text_to_html(text, is_first=False):
    """将大字报纯文本转换为 HTML 内容片段"""

    # 检测是否是对比布局
    if '[COMPARISON]' in text:
        return _parse_comparison_layout(text)

    # 检测是否是流程图
    if '[FLOW]' in text:
        return _parse_flow_layout(text)

    # 普通布局
    lines = text.split('\n')
    html_parts = []
    first_title_done = False

    for line in lines:
        line = line.strip()
        if not line:
            continue

        # 替换特殊符号为 HTML span
        def replace_symbols(s):
            s = s.replace('→', '<span class="arrow">→</span>')
            s = s.replace('✓', '<span class="checkmark">✓</span>')
            s = s.replace('✗', '<span class="cross">✗</span>')
            # 替换关键词标记
            s = s.replace('<keyword>', '<span class="keyword">')
            s = s.replace('</keyword>', '</span>')
            return s

        # 【...】开头 → section-title
        if line.startswith('【') and '】' in line:
            html_parts.append(f'<div class="section-title">{replace_symbols(line)}</div>')
        # emoji开头 → 作为标题
        elif line and (line[0] in '📋📝📁📊🛠️💻🚀⚡📱💡🎯'):
            html_parts.append(f'<div class="title">{replace_symbols(line)}</div>')
            first_title_done = True
        # →开头 → 说明文字（灰色小字）
        elif line.startswith('→'):
            html_parts.append(f'<div class="text-secondary">{replace_symbols(line)}</div>')
        # 第一行（非【】）→ title（仅第一次）
        elif not first_title_done and not line.startswith('✓') and not line.startswith('✗'):
            html_parts.append(f'<div class="title">{replace_symbols(line)}</div>')
            first_title_done = True
        else:
            html_parts.append(f'<div class="text">{replace_symbols(line)}</div>')

    return '\n'.join(html_parts)


def _parse_comparison_layout(text):
    """解析对比布局"""
    def replace_symbols(s):
        s = s.replace('→', '<span class="arrow">→</span>')
        s = s.replace('✓', '<span class="checkmark">✓</span>')
        s = s.replace('✗', '<span class="cross">✗</span>')
        s = s.replace('<keyword>', '<span class="keyword">')
        s = s.replace('</keyword>', '</span>')
        return s

    # 分割左右内容
    parts = text.split('[LEFT]')
    if len(parts) < 2:
        return text

    right_parts = parts[1].split('[RIGHT]')
    if len(right_parts) < 2:
        return text

    left_content = right_parts[0].strip()
    right_content = right_parts[1].strip()

    # 解析左侧内容
    left_lines = [line.strip() for line in left_content.split('\n') if line.strip()]
    left_html = []
    for i, line in enumerate(left_lines):
        if i == 0:
            left_html.append(f'<div class="comparison-title">{replace_symbols(line)}</div>')
        else:
            left_html.append(f'<div class="comparison-item">{replace_symbols(line)}</div>')

    # 解析右侧内容
    right_lines = [line.strip() for line in right_content.split('\n') if line.strip()]
    right_html = []
    for i, line in enumerate(right_lines):
        if i == 0:
            right_html.append(f'<div class="comparison-title">{replace_symbols(line)}</div>')
        else:
            right_html.append(f'<div class="comparison-item">{replace_symbols(line)}</div>')

    # 决定布局方向：根据内容量自动选择
    # 计算总字数（去掉HTML标签）
    left_text_length = sum(len(line) for line in left_lines)
    right_text_length = sum(len(line) for line in right_lines)
    total_length = left_text_length + right_text_length

    # 如果总字数超过50，或者任意一侧超过3行，使用上下布局
    use_vertical = total_length > 50 or len(left_lines) > 3 or len(right_lines) > 3

    layout_class = "comparison-vertical" if use_vertical else "comparison-horizontal"

    # 生成对比布局HTML
    html = f'''
<div class="comparison-container {layout_class}">
    <div class="comparison-left">
        {chr(10).join(left_html)}
    </div>
    <div class="comparison-divider">VS</div>
    <div class="comparison-right">
        {chr(10).join(right_html)}
    </div>
</div>
'''
    return html


def _parse_flow_layout(text):
    """解析流程图布局 - 简单的箭头流程"""
    def replace_symbols(s):
        s = s.replace('<keyword>', '<span class="keyword">')
        s = s.replace('</keyword>', '</span>')
        return s

    lines = [line.strip() for line in text.split('\n') if line.strip() and line.strip() != '[FLOW]']

    html_parts = []
    flow_line = None

    for line in lines:
        # 检测流程线（包含→）
        if '→' in line:
            flow_line = line
        # emoji开头的是标题
        elif line and line[0] in '📋📝📁📊🛠️💻🚀⚡📱💡🎯':
            html_parts.append(f'<div class="title">{replace_symbols(line)}</div>')
        else:
            html_parts.append(f'<div class="text">{replace_symbols(line)}</div>')

    # 如果有流程线，使用简单的箭头流程
    if flow_line:
        steps = [s.strip() for s in flow_line.split('→')]
        flow_html = '<div class="flow-container">'
        for i, step in enumerate(steps):
            flow_html += f'<div class="flow-step">{replace_symbols(step)}</div>'
            if i < len(steps) - 1:
                flow_html += '<div class="flow-arrow">→</div>'
        flow_html += '</div>'

        # 重新组织HTML
        result_parts = []
        for part in html_parts:
            result_parts.append(part)
        result_parts.append(flow_html)

        return '\n'.join(result_parts)

    return '\n'.join(html_parts)
