# -*- coding: utf-8 -*-
"""
从压榨材料计划查询表.html提取2017-2025年所有采购材料数据，
按年份汇总并生成Excel表格。
"""
import sys, os, re, json
from pathlib import Path

if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

sys.path.insert(0, r'D:\轮滑')
os.chdir(r'D:\轮滑')

# ==================== 1. 从HTML提取数据 ====================
print("正在读取HTML文件...")
with open(r'D:\轮滑\压榨材料计划查询表.html', 'r', encoding='utf-8') as f:
    html = f.read()

# 提取 ALL_DATA 数组
# 找到起始位置
start_pos = html.find('var ALL_DATA = [')
if start_pos == -1:
    print("ERROR: 无法找到ALL_DATA数组")
    sys.exit(1)

# 找到对应的结束位置：查找 ];\n\n// ===== STATE =====
end_marker = '\n// ===== STATE ====='
end_search_start = start_pos + len('var ALL_DATA = [')
end_pos = html.find(end_marker, end_search_start)
if end_pos == -1:
    print("ERROR: 无法找到ALL_DATA数组结束位置")
    sys.exit(1)

# 从end_pos往回找到 ];
json_end = html.rfind(']', 0, end_pos)
if json_end == -1:
    print("ERROR: 无法找到数组结束括号")
    sys.exit(1)

json_text = html[start_pos + len('var ALL_DATA = '):json_end + 1]
print(f"数据长度: {len(json_text)} 字符")

# 使用更稳健的方式解析JavaScript风格的JSON
# 首先尝试使用eval（JS对象字面量是合法的Python表达式）
data = None
eval_success = False

# 清理：移除trailing commas
cleaned = json_text
# 移除对象中的trailing comma: ,} -> }
cleaned = re.sub(r',\s*}', '}', cleaned)
# 移除数组中的trailing comma: ,] -> ]
cleaned = re.sub(r',\s*\]', ']', cleaned)

try:
    data = json.loads(cleaned)
    print(f"直接用json.loads解析成功")
except json.JSONDecodeError as e:
    print(f"json.loads失败: {e}")
    # 尝试eval
    try:
        data = eval(cleaned)
        print(f"使用eval解析成功")
        eval_success = True
    except SyntaxError as e:
        print(f"eval也失败: {e}")
        # 最后尝试：安装json5
        print("尝试安装json5...")
        import subprocess
        subprocess.run([sys.executable, '-m', 'pip', 'install', 'json5', '-q'])
        import json5
        data = json5.loads(json_text)
        print(f"使用json5解析成功")

print(f"共加载 {len(data)} 条材料记录")

# ==================== 2. 数据处理 ====================
# 提取年份信息（处理多种格式如 "2024", "2023/2024", "2024/2025"）
def extract_years(year_str, variants=None):
    """从年份字符串或variant sheet字段中提取所有年份"""
    years = set()

    # 1. 从year字段直接提取
    text = str(year_str).strip()
    if text:
        for part in re.split(r'[/,，、&]', text):
            part = part.strip()
            m = re.match(r'(20\d{2})', part)
            if m:
                years.add(int(m.group(1)))

    # 2. 如果year字段为空，从variant sheet字段提取
    if not years and variants:
        for v in variants:
            sheet = str(v.get('sheet', ''))
            if not sheet:
                continue
            # 匹配"19.4.23"、"21.4.28"格式 → 年份
            for m in re.finditer(r'(?:^|[^\d])(\d{2})\.\d', sheet):
                yr = int(m.group(1))
                if 17 <= yr <= 25:
                    years.add(2000 + yr)
            # 匹配"23年榨前"、"24年榨前"格式
            for m in re.finditer(r'(\d{2})年', sheet):
                yr = int(m.group(1))
                if 17 <= yr <= 25:
                    years.add(2000 + yr)
            # 匹配完整年份 "2023"、"2024"
            for m in re.finditer(r'(20\d{2})', sheet):
                yr = int(m.group(1))
                if 2017 <= yr <= 2025:
                    years.add(yr)

    # 3. 如果还是没有年份，标记为未知
    if not years:
        years.add(0)

    return sorted(years)

# 构建年份到材料的映射
# year -> {material_name: {'specs': [], 'total_qty': 0, 'total_price': 0, 'count': 0, 'unit': '', 'variants': []}}
from collections import defaultdict
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side, numbers
from openpyxl.utils import get_column_letter

year_materials = defaultdict(lambda: defaultdict(lambda: {
    'specs': set(),
    'qty': 0,
    'prices': [],
    'unit': '',
    'equipment': set(),
    'category': '',
    'total': 0,
}))

# 材料名称标准化
def normalize_name(name):
    """标准化材料名称"""
    name = str(name).strip()
    # 移除多余空格
    name = re.sub(r'\s+', ' ', name)
    return name

for item in data:
    name = normalize_name(item.get('name', ''))
    if not name:
        continue

    year_str = str(item.get('year', ''))
    variants = item.get('variants', [])
    years = extract_years(year_str, variants)

    unit = str(item.get('unit', '')).strip()
    qty = item.get('qty', '0')
    try:
        qty = float(str(qty).replace(',', ''))
    except:
        qty = 0

    spec = str(item.get('spec', '')).strip()
    category = str(item.get('category', '')).strip()

    for yr in years:
        ym = year_materials[yr][name]
        ym['qty'] = max(ym['qty'], qty)  # 取最大数量（可能多年使用同一材料，选最大需求量）
        if spec:
            ym['specs'].add(spec)
        if unit:
            if not ym['unit']:
                ym['unit'] = unit
        if category:
            ym['category'] = category

        for v in item.get('variants', []):
            try:
                price = float(str(v.get('price', 0)).replace(',', ''))
                if price > 0:
                    ym['prices'].append(price)
                    equipment = str(v.get('equipment', '')).strip()
                    if equipment:
                        ym['equipment'].add(equipment)
            except:
                pass

# 为每种材料计算均价和总价
for yr, materials in year_materials.items():
    for name, info in materials.items():
        if info['prices']:
            info['avg_price'] = round(sum(info['prices']) / len(info['prices']), 2)
            info['total'] = round(info['avg_price'] * info['qty'], 2)
        else:
            info['avg_price'] = 0
            info['total'] = 0

# ==================== 3. 生成Excel ====================
print("\n正在生成Excel文件...")

wb = Workbook()

# 样式定义
HEADER_FONT = Font(name='微软雅黑', size=11, bold=True, color='FFFFFF')
HEADER_FILL = PatternFill(start_color='2E7D32', end_color='2E7D32', fill_type='solid')
TITLE_FONT = Font(name='微软雅黑', size=16, bold=True, color='1B5E20')
SUBTITLE_FONT = Font(name='微软雅黑', size=11, color='666666')
DATA_FONT = Font(name='微软雅黑', size=10)
BOLD_FONT = Font(name='微软雅黑', size=10, bold=True)
YELLOW_FILL = PatternFill(start_color='FFF9C4', end_color='FFF9C4', fill_type='solid')
LIGHT_GREEN_FILL = PatternFill(start_color='E8F5E9', end_color='E8F5E9', fill_type='solid')
WHITE_FILL = PatternFill(start_color='FFFFFF', end_color='FFFFFF', fill_type='solid')
TOTAL_FONT = Font(name='微软雅黑', size=11, bold=True, color='C62828')
TOTAL_FILL = PatternFill(start_color='FFEBEE', end_color='FFEBEE', fill_type='solid')

THIN_BORDER = Border(
    left=Side(style='thin', color='CCCCCC'),
    right=Side(style='thin', color='CCCCCC'),
    top=Side(style='thin', color='CCCCCC'),
    bottom=Side(style='thin', color='CCCCCC'),
)
HEADER_BORDER = Border(
    left=Side(style='thin', color='1B5E20'),
    right=Side(style='thin', color='1B5E20'),
    top=Side(style='thin', color='1B5E20'),
    bottom=Side(style='thin', color='1B5E20'),
)

CENTER = Alignment(horizontal='center', vertical='center', wrap_text=True)
LEFT = Alignment(horizontal='left', vertical='center', wrap_text=True)
RIGHT = Alignment(horizontal='right', vertical='center')

# ===== Sheet 1: 年度汇总概览 =====
ws_summary = wb.active
ws_summary.title = '年度汇总概览'

# Title
ws_summary.merge_cells('A1:H1')
c = ws_summary.cell(row=1, column=1, value='红河制糖压榨车间 — 材料计划年度汇总表（2017-2025年）')
c.font = TITLE_FONT
c.alignment = CENTER
ws_summary.row_dimensions[1].height = 36

ws_summary.merge_cells('A2:H2')
c = ws_summary.cell(row=2, column=1, value=f'数据来源: 压榨材料计划查询表 | 涵盖17-25年度所有材料计划 | 生成日期: 2026-06-14')
c.font = SUBTITLE_FONT
c.alignment = CENTER
ws_summary.row_dimensions[2].height = 22

# Columns
summary_headers = ['年份', '材料种类数', '总数量', '总金额(元)', '最高单价材料', '最高单价(元)', '最大用量材料', '主要类别']
col_widths = [10, 14, 12, 16, 28, 14, 28, 20]
for i, w in enumerate(col_widths, 1):
    ws_summary.column_dimensions[get_column_letter(i)].width = w

row = 4
for col, h in enumerate(summary_headers, 1):
    cell = ws_summary.cell(row=row, column=col, value=h)
    cell.font = HEADER_FONT
    cell.fill = HEADER_FILL
    cell.alignment = CENTER
    cell.border = HEADER_BORDER

grand_materials = 0
grand_qty = 0
grand_total = 0

for yr in range(2017, 2026):
    materials = year_materials.get(yr, {})
    if not materials:
        continue

    count = len(materials)
    total_qty = sum(m['qty'] for m in materials.values())
    total_amount = sum(m['total'] for m in materials.values())

    # 找到最高单价材料
    max_price_material = max(materials.items(), key=lambda x: x[1]['avg_price'], default=('', {'avg_price': 0}))
    # 找到最大用量材料
    max_qty_material = max(materials.items(), key=lambda x: x[1]['qty'], default=('', {'qty': 0}))

    # 主要类别
    categories = set(m['category'] for m in materials.values() if m['category'])

    grand_materials += count
    grand_qty += total_qty
    grand_total += total_amount

    row += 1
    data_row = [
        yr,
        count,
        total_qty,
        round(total_amount, 2),
        max_price_material[0],
        max_price_material[1]['avg_price'],
        max_qty_material[0],
        '、'.join(sorted(categories)[:5])
    ]

    for col, val in enumerate(data_row, 1):
        cell = ws_summary.cell(row=row, column=col, value=val)
        cell.font = DATA_FONT
        cell.border = THIN_BORDER
        if col in (3, 4, 6):
            cell.alignment = RIGHT
            if col == 4:
                cell.number_format = '#,##0.00'
            elif col == 6:
                cell.number_format = '#,##0.00'
        elif col in (1, 2):
            cell.alignment = CENTER
        else:
            cell.alignment = LEFT

    # 隔行着色
    if (row - 5) % 2 == 0:
        for col in range(1, 9):
            ws_summary.cell(row=row, column=col).fill = LIGHT_GREEN_FILL

# 合计行
row += 1
for col in range(1, 9):
    cell = ws_summary.cell(row=row, column=col)
    cell.fill = TOTAL_FILL
    cell.font = TOTAL_FONT
    cell.border = THIN_BORDER

ws_summary.cell(row=row, column=1, value='合计').alignment = CENTER
ws_summary.cell(row=row, column=2, value=grand_materials).alignment = CENTER
ws_summary.cell(row=row, column=3, value=grand_qty).alignment = RIGHT
total_cell = ws_summary.cell(row=row, column=4, value=round(grand_total, 2))
total_cell.alignment = RIGHT
total_cell.number_format = '#,##0.00'
ws_summary.cell(row=row, column=5, value='').alignment = CENTER
ws_summary.cell(row=row, column=6, value='').alignment = CENTER
ws_summary.cell(row=row, column=7, value='').alignment = CENTER
ws_summary.cell(row=row, column=8, value='').alignment = CENTER

# ===== Sheet 2-N: 每年明细 =====
year_colors = {
    2017: ('1A237E', 'E8EAF6'),
    2018: ('4A148C', 'F3E5F5'),
    2019: ('880E4F', 'FCE4EC'),
    2020: ('BF360C', 'FBE9E7'),
    2021: ('E65100', 'FFF3E0'),
    2022: ('33691E', 'F1F8E9'),
    2023: ('004D40', 'E0F2F1'),
    2024: ('01579B', 'E1F5FE'),
    2025: ('1B5E20', 'E8F5E9'),
}

detail_headers = ['序号', '材料名称', '规格型号', '单位', '数量', '单价(元)', '总价(元)', '使用设备', '类别']
detail_widths = [6, 28, 28, 6, 8, 12, 14, 24, 12]

for yr in range(2017, 2026):
    materials = year_materials.get(yr, {})
    if not materials:
        continue

    dark_color, light_color = year_colors.get(yr, ('333333', 'F5F5F5'))
    yr_fill = PatternFill(start_color=dark_color, end_color=dark_color, fill_type='solid')
    yr_light_fill = PatternFill(start_color=light_color, end_color=light_color, fill_type='solid')

    ws = wb.create_sheet(title=f'{yr}年材料明细')

    for i, w in enumerate(detail_widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    # Title
    ws.merge_cells('A1:I1')
    c = ws.cell(row=1, column=1, value=f'{yr}年 压榨车间材料采购计划明细')
    c.font = Font(name='微软雅黑', size=14, bold=True, color='FFFFFF')
    c.fill = yr_fill
    c.alignment = CENTER
    ws.row_dimensions[1].height = 32

    ws.merge_cells('A2:I2')
    c = ws.cell(row=2, column=1, value=f'共 {len(materials)} 种材料 | 总金额: ¥{round(sum(m["total"] for m in materials.values()), 2):,.2f}')
    c.font = Font(name='微软雅黑', size=10, color='888888')
    c.alignment = CENTER
    ws.row_dimensions[2].height = 20

    # Headers
    row = 4
    for col, h in enumerate(detail_headers, 1):
        cell = ws.cell(row=row, column=col, value=h)
        cell.font = HEADER_FONT
        cell.fill = yr_fill
        cell.alignment = CENTER
        cell.border = HEADER_BORDER

    # Sort: by total price descending
    sorted_materials = sorted(materials.items(), key=lambda x: -(x[1]['total'] if x[1]['total'] > 0 else x[1]['avg_price'] * x[1]['qty']))

    yr_total_amount = 0
    yr_total_qty = 0

    for i, (name, info) in enumerate(sorted_materials, 1):
        row += 1
        specs = '、'.join(sorted(info['specs'])) if info['specs'] else ''
        equipment = '、'.join(sorted(info['equipment'])) if info['equipment'] else ''

        total = info['total']
        if total == 0 and info['avg_price'] > 0:
            total = info['avg_price'] * info['qty']

        yr_total_amount += total
        yr_total_qty += info['qty']

        data_row = [
            i,
            name,
            specs,
            info['unit'],
            info['qty'],
            info['avg_price'],
            round(total, 2),
            equipment,
            info['category']
        ]

        for col, val in enumerate(data_row, 1):
            cell = ws.cell(row=row, column=col, value=val)
            cell.font = DATA_FONT
            cell.border = THIN_BORDER

            if col == 1:
                cell.alignment = CENTER
            elif col in (4, 5, 6, 7):
                cell.alignment = RIGHT
                if col == 7:
                    cell.number_format = '#,##0.00'
                elif col == 6:
                    cell.number_format = '#,##0.00'
            elif col == 2:
                cell.font = BOLD_FONT
                cell.alignment = LEFT
            else:
                cell.alignment = LEFT

        # 隔行着色
        if (row - 5) % 2 == 0:
            for col in range(1, 10):
                ws.cell(row=row, column=col).fill = yr_light_fill

    # 合计行
    row += 1
    for col in range(1, 10):
        cell = ws.cell(row=row, column=col)
        cell.fill = TOTAL_FILL
        cell.font = TOTAL_FONT
        cell.border = THIN_BORDER

    ws.cell(row=row, column=1, value='').alignment = CENTER
    ws.cell(row=row, column=2, value=f'{len(materials)} 种材料合计').alignment = LEFT
    ws.cell(row=row, column=3, value='').alignment = LEFT
    ws.cell(row=row, column=4, value='').alignment = CENTER
    qty_cell = ws.cell(row=row, column=5, value=yr_total_qty)
    qty_cell.alignment = RIGHT
    ws.cell(row=row, column=6, value='').alignment = RIGHT
    total_cell = ws.cell(row=row, column=7, value=round(yr_total_amount, 2))
    total_cell.alignment = RIGHT
    total_cell.number_format = '#,##0.00'
    ws.cell(row=row, column=8, value='').alignment = LEFT
    ws.cell(row=row, column=9, value='').alignment = LEFT

# ===== Sheet: 常用材料跨年对比 =====
ws_common = wb.create_sheet(title='常用材料跨年对比')

common_headers = ['材料名称', '规格型号', '单位']
for yr in range(2017, 2026):
    common_headers.append(f'{yr}年数量')
    common_headers.append(f'{yr}年均价')
common_headers.append('出现年数')

common_widths = [28, 28, 6]
for _ in range(2017, 2026):
    common_widths.append(10)
    common_widths.append(10)
common_widths.append(8)

for i, w in enumerate(common_widths):
    ws_common.column_dimensions[get_column_letter(i+1)].width = w

# Title
ws_common.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(common_headers))
c = ws_common.cell(row=1, column=1, value='压榨车间常用材料跨年对比（2017-2025年）')
c.font = Font(name='微软雅黑', size=14, bold=True, color='1B5E20')
c.alignment = CENTER
ws_common.row_dimensions[1].height = 30

# Headers
row = 3
for col, h in enumerate(common_headers, 1):
    cell = ws_common.cell(row=row, column=col, value=h)
    cell.font = HEADER_FONT
    cell.fill = HEADER_FILL
    cell.alignment = CENTER
    cell.border = THIN_BORDER

# 找出至少出现2年的材料
all_names = set()
for yr in range(2017, 2026):
    all_names.update(year_materials[yr].keys())

multi_year_materials = []
for name in all_names:
    years_present = [yr for yr in range(2017, 2026) if name in year_materials[yr]]
    if len(years_present) >= 1:  # 包括所有材料，按出现年数降序
        # 汇总规格
        all_specs = set()
        all_units = set()
        for yr in years_present:
            info = year_materials[yr][name]
            all_specs.update(info['specs'])
            if info['unit']:
                all_units.add(info['unit'])

        multi_year_materials.append({
            'name': name,
            'specs': '、'.join(sorted(all_specs)) if all_specs else '',
            'unit': '、'.join(sorted(all_units)) if all_units else '',
            'years': years_present,
            'count': len(years_present),
        })

# Sort by count descending
multi_year_materials.sort(key=lambda x: -x['count'])

for i, mat in enumerate(multi_year_materials, 1):
    row += 1
    ws_common.cell(row=row, column=1, value=mat['name']).font = BOLD_FONT
    ws_common.cell(row=row, column=2, value=mat['specs']).font = DATA_FONT
    ws_common.cell(row=row, column=3, value=mat['unit']).font = DATA_FONT

    col_offset = 4
    for yr in range(2017, 2026):
        if yr in mat['years']:
            info = year_materials[yr][mat['name']]
            ws_common.cell(row=row, column=col_offset, value=info['qty']).font = DATA_FONT
            ws_common.cell(row=row, column=col_offset + 1, value=info['avg_price']).font = DATA_FONT
        else:
            ws_common.cell(row=row, column=col_offset, value='-').font = Font(name='微软雅黑', size=10, color='CCCCCC')
            ws_common.cell(row=row, column=col_offset + 1, value='-').font = Font(name='微软雅黑', size=10, color='CCCCCC')
        ws_common.cell(row=row, column=col_offset).alignment = RIGHT
        ws_common.cell(row=row, column=col_offset + 1).alignment = RIGHT
        ws_common.cell(row=row, column=col_offset).border = THIN_BORDER
        ws_common.cell(row=row, column=col_offset + 1).border = THIN_BORDER
        col_offset += 2

    ws_common.cell(row=row, column=col_offset, value=mat['count']).font = BOLD_FONT
    ws_common.cell(row=row, column=col_offset).alignment = CENTER

    # Apply border to first 3 columns
    for c in range(1, 4):
        ws_common.cell(row=row, column=c).border = THIN_BORDER
        ws_common.cell(row=row, column=c).alignment = LEFT

    ws_common.cell(row=row, column=col_offset).border = THIN_BORDER

    # 隔行着色
    if i % 2 == 0:
        for c in range(1, col_offset + 1):
            ws_common.cell(row=row, column=c).fill = LIGHT_GREEN_FILL

# ===== Sheet: 全部材料总清单 =====
ws_all = wb.create_sheet(title='全部材料总清单')

all_headers = ['序号', '材料名称', '规格型号', '单位', '数量', '单价(元)', '总价(元)', '使用设备', '年份', '类别']
all_widths = [6, 30, 30, 6, 8, 12, 14, 26, 10, 12]

for i, w in enumerate(all_widths, 1):
    ws_all.column_dimensions[get_column_letter(i)].width = w

# Title
ws_all.merge_cells('A1:J1')
c = ws_all.cell(row=1, column=1, value='红河制糖压榨车间 — 全部材料计划总清单（2017-2025年）')
c.font = TITLE_FONT
c.alignment = CENTER
ws_all.row_dimensions[1].height = 32

ws_all.merge_cells('A2:J2')
c = ws_all.cell(row=2, column=1, value=f'共收录 {len(data)} 条原始记录 | 生成日期: 2026-06-14')
c.font = SUBTITLE_FONT
c.alignment = CENTER
ws_all.row_dimensions[2].height = 20

row = 4
for col, h in enumerate(all_headers, 1):
    cell = ws_all.cell(row=row, column=col, value=h)
    cell.font = HEADER_FONT
    cell.fill = HEADER_FILL
    cell.alignment = CENTER
    cell.border = HEADER_BORDER

idx = 0
for item in data:
    idx += 1
    name = normalize_name(item.get('name', ''))
    if not name:
        continue

    spec = str(item.get('spec', '')).strip()
    unit = str(item.get('unit', '')).strip()
    qty = item.get('qty', '')
    year_str = str(item.get('year', ''))
    category = str(item.get('category', '')).strip()

    try:
        qty = float(str(qty).replace(',', ''))
    except:
        qty = 0

    variants = item.get('variants', [])
    if variants:
        v = variants[0]
        price = float(str(v.get('price', 0)).replace(',', ''))
        equipment = str(v.get('equipment', '')).strip()
        total = price * qty if price > 0 and qty > 0 else 0
    else:
        price = 0
        equipment = ''
        total = 0

    row += 1
    data_row = [idx, name, spec, unit, qty, price, round(total, 2), equipment, year_str, category]

    for col, val in enumerate(data_row, 1):
        cell = ws_all.cell(row=row, column=col, value=val)
        cell.font = DATA_FONT
        cell.border = THIN_BORDER

        if col in (1, 4, 5, 6, 7):
            cell.alignment = CENTER if col in (1, 4, 5) else RIGHT
            if col == 7:
                cell.number_format = '#,##0.00'
            elif col == 6:
                cell.number_format = '#,##0.00'
        elif col == 2:
            cell.font = BOLD_FONT
            cell.alignment = LEFT
        else:
            cell.alignment = LEFT

# ==================== 4. 保存 ====================
output_path = Path(r'D:\轮滑\压榨材料计划年度汇总表(2017-2025).xlsx')
wb.save(output_path)
print(f"\n✅ Excel文件已生成: {output_path}")
print(f"   包含工作表: {wb.sheetnames}")
print(f"   总计: {len(year_materials)} 个年份, {len(all_names)} 种不同材料")
for yr in range(2017, 2026):
    count = len(year_materials.get(yr, {}))
    if count > 0:
        total = sum(m['total'] for m in year_materials[yr].values())
        print(f"   {yr}年: {count} 种材料, 总金额 ¥{total:,.2f}")
