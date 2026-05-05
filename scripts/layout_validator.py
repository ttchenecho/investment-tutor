#!/usr/bin/env python3
"""
布局验证器
确保所有布局都在安全区内，不会超出画面
"""

import json
from pathlib import Path


class LayoutValidator:
    def __init__(self):
        # 加载设计约束
        config_path = Path(__file__).parent.parent / "config" / "design-constraints.json"
        with open(config_path, 'r', encoding='utf-8') as f:
            self.constraints = json.load(f)

        self.safe_zone = self.constraints['safeZone']
        self.layout_rules = self.constraints['layoutRules']

    def validate_flow_layout(self, steps):
        """验证流程图布局"""
        num_steps = len(steps)

        # 计算横向布局需要的宽度
        rules = self.layout_rules['flow']
        step_width = rules['horizontal']['minStepWidth']
        gap = rules['horizontal']['gap']
        arrow_width = 60  # 箭头宽度估算

        total_width = (step_width * num_steps) + (arrow_width * (num_steps - 1)) + (gap * (num_steps * 2))

        # 判断是否需要切换为竖向布局
        if total_width > self.safe_zone['availableWidth']:
            return {
                'valid': False,
                'reason': f'横向布局需要{total_width}px，超出安全区{self.safe_zone["availableWidth"]}px',
                'suggestion': 'vertical',
                'estimated_width': total_width
            }

        return {
            'valid': True,
            'layout': 'horizontal',
            'estimated_width': total_width
        }

    def validate_comparison_layout(self, left_items, right_items):
        """验证对比布局"""
        max_items = max(len(left_items), len(right_items))

        # 如果任意一侧超过3项，建议使用竖向布局
        if max_items > self.layout_rules['comparison']['horizontal']['maxItemsPerSide']:
            return {
                'valid': False,
                'reason': f'单侧有{max_items}项，超过横向布局限制',
                'suggestion': 'vertical'
            }

        return {
            'valid': True,
            'layout': 'horizontal'
        }

    def calculate_text_width(self, text, font_size):
        """估算文字宽度（中文）"""
        # 中文字符宽度约等于字号
        # 英文字符宽度约为字号的0.6倍
        chinese_chars = sum(1 for c in text if ord(c) > 127)
        english_chars = len(text) - chinese_chars

        return (chinese_chars * font_size) + (english_chars * font_size * 0.6)


if __name__ == '__main__':
    # 测试
    validator = LayoutValidator()

    # 测试流程图
    steps = ['大白话提需求', '自动生成代码', '输出结论', '一键存档']
    result = validator.validate_flow_layout(steps)
    print(f"流程图验证结果: {result}")

    # 测试对比布局
    left = ['只能聊天', '生产力极低']
    right = ['零基础也能用', '不用写代码']
    result = validator.validate_comparison_layout(left, right)
    print(f"对比布局验证结果: {result}")
