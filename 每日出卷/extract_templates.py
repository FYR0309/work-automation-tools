#!/usr/bin/env python3
"""
从已有 JSON 试卷中分析题目模式，辅助人工创建模板库。
运行后会输出各题型的统计信息，供参考。
用法: python extract_templates.py
"""

import json, os, glob, re
from collections import defaultdict

def analyze_papers():
    papers = sorted(glob.glob("*_07??.json"))

    grade_patterns = defaultdict(lambda: defaultdict(list))

    for paper_path in papers:
        grade = "grade1" if paper_path.startswith("一") else "grade3"

        with open(paper_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        for sec in data.get('secs', []):
            sec_title = sec.get('h', '')
            for q in sec.get('qs', []):
                tp = q.get('tp', '?')
                q_text = q.get('q', '')
                if isinstance(q_text, list):
                    q_text = ' | '.join(q_text)

                # 统计题型分布
                grade_patterns[grade][tp].append({
                    'file': paper_path,
                    'n': q.get('n', ''),
                    'q': q_text[:80],
                    'has_sub': 'sub' in q,
                    'has_opts': 'opts' in q,
                    'has_html': 'html' in q,
                })

    # 输出统计
    for grade in ['grade1', 'grade3']:
        label = "一年级" if grade == "grade1" else "三年级"
        print(f"\n{'='*60}")
        print(f"  {label}")
        print(f"{'='*60}")

        patterns = grade_patterns[grade]
        for tp in sorted(patterns.keys()):
            items = patterns[tp]
            print(f"\n  [{tp}] 共 {len(items)} 题")
            # 显示前3个样例
            for item in items[:3]:
                print(f"    {item['file']} #{item['n']}: {item['q']}")

if __name__ == '__main__':
    analyze_papers()
