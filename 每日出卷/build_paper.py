#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
出卷构建脚本 —— 将紧凑 JSON 题目数据渲染为真正的 .docx 文件。
用法: python build_paper.py <json文件路径>
输出: <json文件同目录>/<filename>_MMDD.docx
"""

import json, sys, os, re, random, copy, io
# Windows控制台编码修复
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')
from datetime import datetime
from docx import Document
from docx.shared import Pt, Cm, Inches, RGBColor, Emu
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

# ============================================================
# 颜色映射
# ============================================================
COLORS = {
    'r': RGBColor(0xE7, 0x4C, 0x3C), 'b': RGBColor(0x29, 0x80, 0xB9),
    'g': RGBColor(0x27, 0xAE, 0x60), 'y': RGBColor(0xF1, 0xC4, 0x0F),
    'o': RGBColor(0xE6, 0x7E, 0x22), 'p': RGBColor(0x8E, 0x44, 0xAD),
}

# ============================================================
# 模板系统
# ============================================================

# 全局模板缓存
_TEMPLATES = None

def load_templates():
    """加载题目模板库"""
    global _TEMPLATES
    if _TEMPLATES is not None:
        return _TEMPLATES
    tpl_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'question_templates.json')
    if os.path.exists(tpl_path):
        with open(tpl_path, 'r', encoding='utf-8') as f:
            _TEMPLATES = json.load(f)
    else:
        _TEMPLATES = {}
    return _TEMPLATES


def _fill(text, params):
    """替换文本中的 {key} 占位符为参数值。
    只替换简单的 {key} 格式，不动 {r:text} {hl:text} 等颜色标记。
    """
    if not isinstance(text, str):
        return text
    result = text
    for key, value in params.items():
        result = result.replace('{' + key + '}', str(value))
    return result


def expand_template(tpl_id, params):
    """
    展开单个模板引用，返回完整的 qdata dict。
    params 中的值会替换模板中的 {key} 占位符（精确匹配，不动颜色标记）。
    """
    tpls = load_templates()
    tpl = tpls.get(tpl_id)
    if not tpl:
        raise ValueError(f"模板 {tpl_id} 不存在，请检查 question_templates.json")

    result = {}

    # 展开字符串字段中的占位符
    str_fields = ['q', 'a', 'tr', 'html']
    for field in str_fields:
        if field in tpl:
            text = tpl[field]
            if isinstance(text, str):
                result[field] = _fill(text, params)
            elif isinstance(text, list):
                result[field] = [_fill(line, params) if isinstance(line, str) else line for line in text]

    # 展开 opts 数组
    if 'opts' in tpl:
        result['opts'] = [_fill(opt, params) for opt in tpl['opts']]

    # 展开 sub 子题
    if 'sub' in tpl:
        result['sub'] = []
        for sub in tpl['sub']:
            expanded_sub = {}
            for k, v in sub.items():
                expanded_sub[k] = _fill(v, params) if isinstance(v, str) else v
            result['sub'].append(expanded_sub)

    # 复制非文本字段（tp 等）
    for field in ['tp']:
        if field in tpl:
            result[field] = tpl[field]

    return result


def generate_oral_calc(grade, params):
    """
    生成口算题。
    grade=1: 20以内退位减法 + 整十数加减 + 两位数±一位数 + 进位/退位
    grade=3: 乘法口算 + 除法口算 + 小数加减
    返回完整的 qdata dict（含 sub 数组 + 答案）。
    """
    rng = random.Random(params.get('seed', 717))

    if grade == 1:
        problems = []
        seen = set()

        def add(expr, ans):
            """同一份卷内去重：算式重复就丢掉，让调用方重摇"""
            if expr in seen:
                return False
            seen.add(expr)
            problems.append((expr, ans))
            return True

        # 20以内退位减法
        sub20 = params.get('sub20_count', 4)
        for _ in range(sub20):
            for _try in range(200):
                a = rng.randint(11, 18)
                b = rng.randint(2, 9)
                if a - b < 0 or a - b > 9:
                    continue
                if add(f"{a} - {b}", a - b):
                    break

        # 整十数加减
        round_n = params.get('round_count', 4)
        for _ in range(round_n):
            for _try in range(200):
                if rng.random() < 0.5:
                    a = rng.randint(2, 9) * 10
                    b = rng.randint(1, 5) * 10
                    if add(f"{a} + {b}", a + b):
                        break
                else:
                    a = rng.randint(3, 9) * 10
                    b = rng.randint(1, 3) * 10
                    if add(f"{a} - {b}", a - b):
                        break

        # 两位数 ± 一位数/整十数
        mix_n = params.get('add_sub_2digit_count', 4)
        for _ in range(mix_n):
            for _try in range(200):
                if rng.random() < 0.5:
                    a = rng.randint(20, 60)
                    b = rng.randint(3, 9)
                    if add(f"{a} + {b}", a + b):
                        break
                else:
                    a = rng.randint(30, 70)
                    b = rng.randint(2, 7)
                    if add(f"{a} - {b}", a - b):
                        break

        # 进位加/退位减
        cb_n = params.get('carry_borrow_count', 4)
        for _ in range(cb_n):
            for _try in range(200):
                if rng.random() < 0.5:
                    # 进位加法：个位之和 >= 10
                    a = rng.randint(25, 80)
                    b = rng.randint(3, 9)
                    if (a % 10) + b < 10:
                        continue
                    if add(f"{a} + {b}", a + b):
                        break
                else:
                    # 退位减法：个位不够减
                    a = rng.randint(30, 90)
                    b = rng.randint(3, 9)
                    if (a % 10) >= b:
                        continue
                    if add(f"{a} - {b}", a - b):
                        break

        # 构建 sub 数组（每行4题）
        lines = []
        answers = []
        for i in range(0, len(problems), 4):
            chunk = problems[i:i+4]
            line_parts = []
            for expr, ans in chunk:
                line_parts.append(f"{expr} = __")
                answers.append(str(ans))
            lines.append(" &nbsp; ".join(line_parts))

        return {
            "tp": "calc",
            "q": "口算。",
            "sub": [{"q": line} for line in lines],
            "a": "，".join(answers),
            "tr": "退位减法最易错：个位不够减要向十位借1。进位加法别忘加进位1"
        }

    elif grade == 3:
        problems = []

        # 乘法口算
        mult_n = params.get('multiply_count', 4)
        for _ in range(mult_n):
            a = rng.choice([15, 18, 24, 26, 30, 40, 50, 60, 70, 80])
            b = rng.choice([3, 4, 5, 6, 7, 8, 9])
            problems.append((f"{a} × {b}", a * b))

        # 除法口算
        div_n = params.get('divide_count', 3)
        for _ in range(div_n):
            b = rng.choice([2, 3, 4, 5, 6])
            ans = rng.randint(10, 99)
            a = ans * b
            problems.append((f"{a} ÷ {b}", ans))

        # 小数加减
        dec_n = params.get('decimal_count', 3)
        for _ in range(dec_n):
            if rng.random() < 0.5:
                a = round(rng.uniform(1.0, 9.9), 1)
                b = round(rng.uniform(0.1, 5.0), 1)
                problems.append((f"{a} + {b}", round(a + b, 1)))
            else:
                a = round(rng.uniform(3.0, 9.9), 1)
                b = round(rng.uniform(0.1, a - 0.5), 1)
                problems.append((f"{a} - {b}", round(a - b, 1)))

        # 构建 sub（每行5题）
        lines = []
        answers = []
        for i in range(0, len(problems), 5):
            chunk = problems[i:i+5]
            line_parts = []
            for expr, ans in chunk:
                # 格式化小数：去掉末尾多余的0
                ans_str = str(int(ans)) if ans == int(ans) else str(ans)
                line_parts.append(f"{expr} = __")
                answers.append(ans_str)
            lines.append(" &nbsp; ".join(line_parts))

        return {
            "tp": "calc",
            "q": "口算。",
            "sub": [{"q": line} for line in lines],
            "a": "，".join(answers),
            "tr": "小数加减：小数点对齐再算。乘法注意进位"
        }

    return {}


def generate_vert_calc(grade, params):
    """
    生成竖式计算题。
    返回完整的 qdata dict。
    """
    rng = random.Random(params.get('seed', 717))

    if grade == 1:
        problems = []
        add_n = params.get('add_carry', 2)
        sub_n = params.get('sub_borrow', 2)

        for _ in range(add_n):
            a = rng.randint(35, 70)
            b = rng.randint(15, 40)
            while (a % 10) + (b % 10) < 10:  # 确保护进位
                a = rng.randint(35, 70)
                b = rng.randint(15, 40)
            problems.append((f"{a} + {b} = __", a + b,
                           f"个位{a%10}+{b%10}={a%10+b%10}进1，十位{a//10}+{b//10}+1={a//10+b//10+1}"))

        for _ in range(sub_n):
            a = rng.randint(50, 95)
            b = rng.randint(15, 45)
            while (a % 10) >= (b % 10) or (a // 10) <= (b // 10):
                a = rng.randint(50, 95)
                b = rng.randint(15, 45)
            problems.append((f"{a} - {b} = __", a - b,
                           f"个位{a%10}-{b%10}不够借位，{10+a%10}-{b%10}={10+a%10-b%10}，十位{a//10-1}-{b//10}={a//10-1-b//10}"))

        sub_list = [{"q": expr} for expr, ans, detail in problems]
        answers = [f"（{i+1}）{expr.replace(' = __', '')} = {{r:{ans}}}（{detail}）"
                   for i, (expr, ans, detail) in enumerate(problems)]

        return {
            "tp": "calc",
            "q": "用竖式计算。",
            "sub": sub_list,
            "a": answers,
            "tr": "两位数加减两位数全卷最高频失分点！进位加法别忘加进位1，退位减法逐位检查"
        }

    elif grade == 3:
        problems = []
        mult2_n = params.get('multiply_2digit', 2)
        mult3_n = params.get('multiply_3digit', 2)
        verify_n = params.get('verify_count', 1)

        for i in range(mult2_n + mult3_n):
            if i < mult2_n:
                a = rng.randint(25, 80)
                b = rng.randint(12, 60)
            else:
                a = rng.randint(100, 200)
                b = rng.randint(20, 50)
            needs_verify = (i < verify_n)
            prefix = "☆ " if needs_verify else ""
            problems.append((f"{prefix}{a} × {b} = __", a * b, needs_verify, a, b))

        sub_list = [{"q": expr} for expr, ans, v, fa, fb in problems]
        answers = [f"（{i+1}）{expr.replace(' = __', '').replace('☆ ', '')} = {{r:{ans}}}"
                    + (f"（验算：{ans}÷{fb}={fa}）" if v else "")
                   for i, (expr, ans, v, fa, fb) in enumerate(problems)]

        return {
            "tp": "calc",
            "q": "用竖式计算，带☆的要验算。",
            "sub": sub_list,
            "a": answers,
            "tr": "注意连续进位；可用巧算法验证（如25×4=100，125×8=1000）"
        }

    return {}


def expand_all_templates(data):
    """
    遍历整个试卷 JSON，展开所有模板引用。
    支持：
    - {"tpl": "ID", "p": {...}, ...} → 模板引用
    - {"calc_gen": "CALC-...", "p": {...}, ...} → 计算题生成器
    """
    for sec in data.get('secs', []):
        for i, qdata in enumerate(sec['qs']):
            # 计算题生成器
            if 'calc_gen' in qdata:
                gen_id = qdata['calc_gen']
                params = qdata.get('p', {})
                if gen_id.startswith('CALC-G1-ORAL'):
                    expanded = generate_oral_calc(1, params)
                elif gen_id.startswith('CALC-G1-VERT'):
                    expanded = generate_vert_calc(1, params)
                elif gen_id.startswith('CALC-G3-ORAL'):
                    expanded = generate_oral_calc(3, params)
                elif gen_id.startswith('CALC-G3-VERT'):
                    expanded = generate_vert_calc(3, params)
                else:
                    print(f"  [警告] 未知计算生成器: {gen_id}")
                    continue

                # 保留原始 qdata 中的元数据字段
                for key in ['n', 's', 'tp']:
                    if key in qdata:
                        expanded[key] = qdata[key]
                # 保留覆盖字段
                for key in ['a', 'tr']:
                    if key in qdata:
                        expanded[key] = qdata[key]

                sec['qs'][i] = expanded

            # 模板引用
            elif 'tpl' in qdata:
                tpl_id = qdata['tpl']
                params = qdata.get('p', {})
                # 把元数据也传入 params，方便模板使用
                params_with_meta = dict(params)
                for key in ['n', 's']:
                    if key in qdata:
                        params_with_meta[key] = qdata[key]

                try:
                    expanded = expand_template(tpl_id, params_with_meta)
                except ValueError as e:
                    print(f"  [警告] {e}")
                    continue
                except Exception as e:
                    print(f"  [警告] 展开模板 {tpl_id} 失败: {e}")
                    continue

                # 合并：元数据从 qdata，内容从模板
                result = dict(expanded)
                for key in ['n', 's']:
                    if key in qdata:
                        result[key] = qdata[key]
                # qdata 中显式覆盖的字段优先
                for key in ['a', 'tr', 'opts', 'sub', 'html', 'q']:
                    if key in qdata:
                        result[key] = qdata[key]

                sec['qs'][i] = result

    return data

# ============================================================
# 辅助函数
# ============================================================

def set_cell_border(cell, **kwargs):
    """设置单元格边框"""
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    tcBorders = OxmlElement('w:tcBorders')
    for edge in ('start', 'top', 'end', 'bottom', 'insideH', 'insideV'):
        edge_data = kwargs.get(edge)
        if edge_data:
            element = OxmlElement(f'w:{edge}')
            for attr in ['sz', 'val', 'color']:
                if attr in edge_data:
                    element.set(qn(f'w:{attr}'), str(edge_data[attr]))
            tcBorders.append(element)
    tcPr.append(tcBorders)


def add_run(para, text, bold=False, size=None, color=None, font_name=None, underline=False):
    """向段落添加文字块"""
    run = para.add_run(text)
    run.bold = bold
    if size:
        run.font.size = size
    if color:
        run.font.color.rgb = color
    if font_name:
        run.font.name = font_name
        run._element.rPr.rFonts.set(qn('w:eastAsia'), font_name)
    if underline:
        run.underline = True
    return run


def add_blank(para, width_chars=4):
    """添加填空横线（下划线空格）"""
    run = para.add_run('　' * width_chars)
    run.underline = True
    run.font.size = Pt(12)
    return run


def parse_text_with_markers(text, para, base_size=Pt(12), is_answer=False):
    """
    解析文本中的标记语法并渲染为 docx runs。
    支持: __ 填空线, {r:text} 颜色, {hl:text} 高亮, {ra:X} 大字图形
    自动处理 &nbsp; → 空格, <br> → 换行, 剥离其他 HTML 标签防止乱码
    """
    # 预处理 HTML 实体
    text = text.replace('&nbsp;', ' ')
    text = text.replace('&emsp;', '　')

    # 剥离 HTML 标签（保留 <br> 后续单独处理），防止乱码
    text = re.sub(r'<(?!br\s*/?>)[^>]+>', '', text)
    # 规范化 <br> 标签
    text = re.sub(r'<br\s*/?>', '<br>', text)

    size = Pt(10.5) if is_answer else base_size

    # 按 <br> 分段处理，段间加换行
    segments = re.split(r'<br\s*/?>', text)

    # 先处理颜色和高亮标记，再处理 __
    pattern = re.compile(
        r'(\{([rgboyp]):([^}]+)\})|'        # {x:text}
        r'(\{hl:([^}]+)\})|'                  # {hl:text}
        r'(\{([rgboyp])a:([^}]+)\})|'         # {xa:X} 大字图形
        r'(__)'                                # 填空线
    )

    for seg_idx, segment in enumerate(segments):
        if seg_idx > 0:
            # <br> → 段落内换行
            run = para.add_run('\n')
            run.font.size = Pt(2)  # 小字号换行，不占太多空间

        last_end = 0
        for m in pattern.finditer(segment):
            # 输出标记之前的普通文字
            if m.start() > last_end:
                add_run(para, segment[last_end:m.start()], size=size)

            if m.group(2) and m.group(3):  # {x:text}
                add_run(para, m.group(3), bold=True, color=COLORS.get(m.group(2)), size=size)
            elif m.group(5):  # {hl:text}
                add_run(para, m.group(5), bold=True, color=COLORS['r'], size=Pt(size.pt + 2))
            elif m.group(7) and m.group(8):  # {xa:X} 大字图形
                add_run(para, m.group(8), color=COLORS.get(m.group(7)), size=Pt(24))
            elif m.group(9):  # __ 填空线
                add_blank(para)

            last_end = m.end()

        # 输出剩余普通文字
        if last_end < len(segment):
            add_run(para, segment[last_end:], size=size)


def set_paragraph_spacing(para, before=0, after=0, line_spacing=1.5):
    """设置段落间距"""
    pf = para.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = line_spacing


def parse_html_table(html_str):
    """从简单 HTML 中提取表格数据（仅处理 <table><tr><td> 结构）"""
    rows = []
    trs = re.findall(r'<tr[^>]*>(.*?)</tr>', html_str, re.DOTALL)
    for tr_html in trs:
        cells = re.findall(r'<t[hd][^>]*>(.*?)</t[hd]>', tr_html, re.DOTALL)
        rows.append(cells)
    return rows


# ============================================================
# 渲染函数
# ============================================================

def render_title(doc, meta):
    """渲染标题区"""
    t = meta.get('t', '试卷')
    sub = meta.get('sub', '')

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_run(p, t, bold=True, size=Pt(22))
    set_paragraph_spacing(p, before=0, after=4)

    if sub:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        add_run(p, sub, size=Pt(10), color=RGBColor(0x66, 0x66, 0x66))
        set_paragraph_spacing(p, before=0, after=12)


def render_info_table(doc, meta):
    """渲染信息栏（姓名/得分/时间/满分）"""
    table = doc.add_table(rows=1, cols=4)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = 'Table Grid'

    labels = ['姓名：__________', '得分：______', f'时间：{meta.get("time",60)}分钟', f'满分：{meta.get("total",100)}分']
    for i, label in enumerate(labels):
        cell = table.rows[0].cells[i]
        cell.text = ''
        p = cell.paragraphs[0]
        add_run(p, label, size=Pt(12))

    set_paragraph_spacing(doc.add_paragraph(), before=0, after=12)


def render_section_header(doc, text):
    """渲染大题标题"""
    p = doc.add_paragraph()
    add_run(p, text, bold=True, size=Pt(15))
    set_paragraph_spacing(p, before=16, after=6)
    # 下划线（底部边框）
    pPr = p._p.get_or_add_pPr()
    pBdr = OxmlElement('w:pBdr')
    bottom = OxmlElement('w:bottom')
    bottom.set(qn('w:val'), 'single')
    bottom.set(qn('w:sz'), '12')
    bottom.set(qn('w:space'), '1')
    bottom.set(qn('w:color'), '000000')
    pBdr.append(bottom)
    pPr.append(pBdr)


def render_question(doc, qdata):
    """渲染单个题目（题目 + 选项 + 子题 + HTML 内容）"""
    n = qdata.get('n', '')
    s = qdata.get('s', '')
    q = qdata.get('q', '')
    tp = qdata.get('tp', '')

    # 主段落：题号 + 题目
    p = doc.add_paragraph()
    set_paragraph_spacing(p, before=4, after=2, line_spacing=1.8)

    if n:
        add_run(p, n, bold=True, size=Pt(14))

    # 题目文本
    if isinstance(q, list):
        for i, line in enumerate(q):
            if i > 0:
                p.add_run('\n')
            parse_text_with_markers(line, p)
    else:
        parse_text_with_markers(q, p)

    # 分数放在题尾
    if s:
        add_run(p, f'（{s}）', size=Pt(9), color=RGBColor(0x88, 0x88, 0x88))

    # 选项（选择题）
    if 'opts' in qdata:
        p2 = doc.add_paragraph()
        set_paragraph_spacing(p2, before=1, after=2, line_spacing=1.8)
        p2.paragraph_format.left_indent = Cm(1)
        for i, opt in enumerate(qdata['opts']):
            # 去掉 JSON 中可能已有的 A. B. 前缀
            opt_clean = re.sub(r'^[A-D][.、]?\s*', '', opt)
            if i > 0:
                add_run(p2, '　　', size=Pt(12))
            add_run(p2, f'{chr(65+i)}. ', bold=True, size=Pt(12))
            parse_text_with_markers(opt_clean, p2)

    # 子题
    if 'sub' in qdata:
        for sub in qdata['sub']:
            sub_text = sub.get('q', '') if isinstance(sub, dict) else sub
            p3 = doc.add_paragraph()
            set_paragraph_spacing(p3, before=1, after=1, line_spacing=1.8)
            p3.paragraph_format.left_indent = Cm(1)
            parse_text_with_markers(sub_text, p3)

    # HTML 内容（表格、图形等）
    html_str = qdata.get('html', '')
    if html_str:
        # 检查是否是表格
        if '<table' in html_str.lower():
            rows = parse_html_table(html_str)
            if rows:
                tbl = doc.add_table(rows=len(rows), cols=max(len(r) for r in rows))
                tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
                tbl.style = 'Table Grid'
                for ri, row in enumerate(rows):
                    for ci, cell_text in enumerate(row):
                        if ci < len(tbl.rows[ri].cells):
                            cell = tbl.rows[ri].cells[ci]
                            cell.text = ''
                            cp = cell.paragraphs[0]
                            # table cell text may have markers too
                            parse_text_with_markers(cell_text.strip(), cp)
                # 表格后加空行
                set_paragraph_spacing(doc.add_paragraph(), before=2, after=2, line_spacing=1.0)
        else:
            # 非表格 HTML：作为普通段落渲染（图形展示等）
            # 去掉 HTML 标签，保留文本
            clean = re.sub(r'<[^>]+>', '', html_str)
            if clean.strip():
                p4 = doc.add_paragraph()
                set_paragraph_spacing(p4, before=4, after=4, line_spacing=1.5)
                parse_text_with_markers(clean, p4)


def render_answer_section(doc, data):
    """渲染答案区（强制分页，紧凑排版）"""
    secs = data.get('secs', [])

    # 分页
    doc.add_page_break()

    # 标题
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_run(p, '———— 以下为参考答案，打印试卷时请勿打印此页 ————', size=Pt(9), color=RGBColor(0x99, 0x99, 0x99))
    set_paragraph_spacing(p, before=0, after=4)

    p = doc.add_paragraph()
    add_run(p, '参考答案与解析', bold=True, size=Pt(13), color=COLORS['r'])
    set_paragraph_spacing(p, before=0, after=6)

    for sec in secs:
        sec_h = sec.get('h', '')
        ans_parts = []

        for qdata in sec.get('qs', []):
            n = qdata.get('n', '')
            a = qdata.get('a', '')
            tr = qdata.get('tr', '')
            if not a and not tr:
                continue

            # 构建答案文本
            p_ans = doc.add_paragraph()
            set_paragraph_spacing(p_ans, before=0, after=1, line_spacing=1.3)

            # 题号（红色）
            add_run(p_ans, n, bold=True, size=Pt(10.5), color=COLORS['r'])

            # 答案内容
            if isinstance(a, list):
                parse_text_with_markers('；'.join(a), p_ans, is_answer=True)
            else:
                parse_text_with_markers(a, p_ans, is_answer=True)

            # 陷阱（橙色小字，跟在后面）
            if tr:
                add_run(p_ans, ' (', size=Pt(8.5), color=RGBColor(0xB5, 0x5A, 0x10))
                parse_text_with_markers(tr, p_ans, is_answer=True)
                add_run(p_ans, ')', size=Pt(8.5), color=RGBColor(0xB5, 0x5A, 0x10))

        # 段落后的小间距
        set_paragraph_spacing(doc.add_paragraph(), before=0, after=0, line_spacing=1.0)


# ============================================================
# 主流程
# ============================================================

def build_docx(data):
    """从 JSON 数据构建 docx Document"""
    meta = data.get('meta', {})
    secs = data.get('secs', [])

    doc = Document()

    # 页面设置
    section = doc.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(1.5)
    section.bottom_margin = Cm(1.5)
    section.left_margin = Cm(2)
    section.right_margin = Cm(2)

    # 设置默认字体
    style = doc.styles['Normal']
    style.font.name = 'SimSun'
    style.font.size = Pt(12)
    style.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')

    # 渲染各部分
    render_title(doc, meta)
    render_info_table(doc, meta)

    for sec in secs:
        render_section_header(doc, sec.get('h', ''))
        for qdata in sec.get('qs', []):
            render_question(doc, qdata)

    # 答案
    render_answer_section(doc, data)

    return doc


def validate_expanded(data, json_path):
    """
    构建前校验：检查模板展开后的 JSON 是否有残留问题。
    返回 (error_count, warning_count)
    """
    import re
    errors = []
    warnings = []

    # 合法的标记模式（不应被当作占位符）
    # {r:text} {b:text} {g:text} {y:text} {o:text} {p:text}
    # {hl:text} {ra:X} {ba:X} {ga:X} {ya:X} {oa:X} {pa:X}
    valid_marker = re.compile(r'\{([rgboyp]a?|hl):[^}]*\}')

    for si, sec in enumerate(data.get('secs', [])):
        for qi, qdata in enumerate(sec.get('qs', [])):
            n = qdata.get('n', '?')
            loc = f"大题{si+1} #{n}"

            for field in ['q', 'a', 'tr', 'html']:
                val = qdata.get(field, '')
                items = [val] if isinstance(val, str) else (val if isinstance(val, list) else [])
                for item in items:
                    if not isinstance(item, str):
                        continue
                    # 找出所有 {xxx} 模式
                    all_braces = re.findall(r'\{[^{}]*\}', item)
                    for b in all_braces:
                        if valid_marker.match(b):
                            continue  # 合法的颜色/图形标记
                        if b == '{}':
                            continue  # 空括号忽略
                        # 检查是否是未展开的模板参数（纯字母数字下划线，不含冒号）
                        inner = b[1:-1]  # 去掉 { }
                        if re.match(r'^[a-z0-9_]+$', inner):
                            errors.append(f"{loc} [{field}]: 未展开的模板参数 {b}")
                        elif '<br' in b or '&nbsp' in b or '&emsp' in b:
                            warnings.append(f"{loc} [{field}]: HTML标签在占位符里 {b}（可能是颜色标记含HTML？）")

            # 检查 sub 子题
            for sub in qdata.get('sub', []):
                for field in ['q', 'a']:
                    val = sub.get(field, '')
                    if not isinstance(val, str):
                        continue
                    all_braces = re.findall(r'\{[^{}]*\}', val)
                    for b in all_braces:
                        if valid_marker.match(b):
                            continue
                        inner = b[1:-1]
                        if re.match(r'^[a-z0-9_]+$', inner):
                            errors.append(f"{loc} sub[{field}]: 未展开的模板参数 {b}")

            # 检查 opts
            for oi, opt in enumerate(qdata.get('opts', [])):
                if not isinstance(opt, str):
                    continue
                all_braces = re.findall(r'\{[^{}]*\}', opt)
                for b in all_braces:
                    if valid_marker.match(b):
                        continue
                    inner = b[1:-1]
                    if re.match(r'^[a-z0-9_]+$', inner):
                        errors.append(f"{loc} opt[{oi}]: 未展开的模板参数 {b}")

    if errors:
        print(f"\n{'='*50}")
        print(f"  [FAIL] 校验失败：{len(errors)} 个未展开的模板参数")
        print(f"{'='*50}")
        for e in errors:
            print(f"  {e}")
        print(f"{'='*50}\n")

    if warnings:
        print(f"  [WARN] {len(warnings)} 个警告:")
        for w in warnings:
            print(f"    {w}")

    return len(errors), len(warnings)


def validate_docx(doc):
    """
    构建后校验：扫描生成的 DOCX，检查常见渲染问题。
    返回问题数。
    """
    issues = []
    for i, para in enumerate(doc.paragraphs):
        text = para.text
        # HTML 实体残留
        if '<br' in text:
            issues.append(f"P{i}: <br> 标签残留")
        if '&nbsp' in text:
            issues.append(f"P{i}: &nbsp; 实体残留")
        if '&emsp' in text:
            issues.append(f"P{i}: &emsp; 实体残留")
        if '&lt;' in text or '&gt;' in text:
            issues.append(f"P{i}: HTML 转义符残留")

    if issues:
        print(f"\n{'='*50}")
        print(f"  [FAIL] DOCX 校验失败：{len(issues)} 个渲染问题")
        print(f"{'='*50}")
        for issue in issues:
            print(f"  {issue}")
        print(f"{'='*50}\n")
    return len(issues)


def main():
    if len(sys.argv) < 2:
        print("用法: python build_paper.py <json文件>")
        print("示例: python build_paper.py 一年级_0711.json")
        sys.exit(1)

    json_path = sys.argv[1]

    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    # 展开模板引用（在渲染之前）
    data = expand_all_templates(data)

    # 🔍 构建前校验
    err_count, warn_count = validate_expanded(data, json_path)
    if err_count > 0:
        print(f"[校验] 发现 {err_count} 个错误，但仍继续构建（请检查上方报错）")

    doc = build_docx(data)

    # 🔍 构建后校验
    docx_issues = validate_docx(doc)
    if docx_issues == 0 and err_count == 0:
        print("[校验] 全部通过")

    # 输出路径
    base = os.path.splitext(os.path.basename(json_path))[0]
    out_dir = os.path.dirname(os.path.abspath(json_path))
    out_path = os.path.join(out_dir, f'{base}.docx')

    try:
        doc.save(out_path)
        json_size = os.path.getsize(json_path)
        docx_size = os.path.getsize(out_path)
        print(f'[OK] {out_path}')
        print(f'   JSON: {json_size:,}B → DOCX: {docx_size:,}B')
    except PermissionError:
        tmp_path = os.path.join(out_dir, f'{base}_new.docx')
        doc.save(tmp_path)
        print(f'[注意] 原文件被 Word 锁定，已写入 {tmp_path}，请关闭 Word 后手动替换')


if __name__ == '__main__':
    main()
