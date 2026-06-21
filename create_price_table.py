# -*- coding: utf-8 -*-
"""生成外加工项目价格表 Excel"""
import sys, os, re
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side, numbers
from openpyxl.utils import get_column_letter

if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

# ==================== Styles ====================
DARK_BG = PatternFill(start_color='1a1a2e', end_color='1a1a2e', fill_type='solid')
HEADER_BG = PatternFill(start_color='16213e', end_color='16213e', fill_type='solid')
CYAN_BG = PatternFill(start_color='0f3460', end_color='0f3460', fill_type='solid')
GOLD_BG = PatternFill(start_color='533483', end_color='533483', fill_type='solid')
GREEN_BG = PatternFill(start_color='1b4332', end_color='1b4332', fill_type='solid')
LIGHT_BG = PatternFill(start_color='252545', end_color='252545', fill_type='solid')

TITLE_FONT = Font(name='微软雅黑', size=16, bold=True, color='00f0ff')
HEADER_FONT = Font(name='微软雅黑', size=11, bold=True, color='ffffff')
CYAN_FONT = Font(name='微软雅黑', size=10, color='00f0ff')
WHITE_FONT = Font(name='微软雅黑', size=10, color='e0e0e0')
GOLD_FONT = Font(name='微软雅黑', size=10, color='ffd700')
GREEN_FONT = Font(name='微软雅黑', size=10, color='00ff88')
GRAY_FONT = Font(name='微软雅黑', size=10, color='888899')
BOLD_WHITE = Font(name='微软雅黑', size=11, bold=True, color='ffffff')

THIN_BORDER = Border(
    left=Side(style='thin', color='333355'),
    right=Side(style='thin', color='333355'),
    top=Side(style='thin', color='333355'),
    bottom=Side(style='thin', color='333355'),
)

CENTER = Alignment(horizontal='center', vertical='center', wrap_text=True)
LEFT = Alignment(horizontal='left', vertical='center', wrap_text=True)
RIGHT = Alignment(horizontal='right', vertical='center')

def style_sheet(ws, col_widths):
    """Apply dark theme to sheet."""
    ws.sheet_properties.tabColor = '0f3460'
    for i, w in enumerate(col_widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w

def write_header(ws, row, headers, fill=HEADER_BG):
    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col, value=h)
        cell.font = HEADER_FONT
        cell.fill = fill
        cell.alignment = CENTER
        cell.border = THIN_BORDER

def write_row(ws, row, data, fonts=None, fills=None, aligns=None):
    for col, val in enumerate(data, 1):
        cell = ws.cell(row=row, column=col, value=val)
        cell.font = fonts[col-1] if fonts and col-1 < len(fonts) else WHITE_FONT
        cell.fill = fills[col-1] if fills and col-1 < len(fills) else LIGHT_BG if row % 2 == 0 else PatternFill()
        cell.alignment = aligns[col-1] if aligns and col-1 < len(aligns) else CENTER
        cell.border = THIN_BORDER

# ==================== Read Data ====================
fp = Path(r"d:\轮滑\同步文件\樊又榕\材料计划\外加工合同\2024年外加工件项目合同\历年榨辊加工内容汇总汇(2024).xlsx")
from openpyxl import load_workbook
src_wb = load_workbook(fp, data_only=True)

all_years = {}
for sname in src_wb.sheetnames:
    if not sname.isdigit() or len(sname) != 4:
        continue
    ws = src_wb[sname]
    rows = list(ws.iter_rows(max_row=300, values_only=True))
    items = []
    for row in rows:
        vals = [str(v).strip() if v is not None else '' for v in row]
        if not any(v for v in vals): continue
        spec = ''
        for v in vals:
            m = re.search(r'(φ\d+×?\d*)', v)
            if m: spec = m.group(1); break
        pos = ''
        rtype = ''
        for v in vals:
            if re.match(r'\d+#', v): pos = v; break
            if v in ['前辊','后辊','高效顶辊','高效后辊','顶辊']:
                rtype = v
        if not pos:
            for v in vals:
                if v in ['前辊','后辊','高效顶辊','高效后辊','顶辊']:
                    pos = v; rtype = v; break
        nums = []
        for v in vals:
            try:
                n = float(v.replace(',',''))
                if n > 100: nums.append(n)
            except: pass
        dims = {1370,1670,2000,810,710,1000}
        clean = [n for n in nums if n not in dims]
        if pos and clean and spec:
            total = clean[-1]
            if total < 100 or total > 1000000: total = max(clean)
            full = ' '.join(vals)
            repair = []
            if '换轴' in full and '换壳' in full: repair.append('换轴+换壳')
            elif '换壳' in full: repair.append('换壳')
            elif '换轴' in full: repair.append('换轴')
            if '焊斜麻' in full: repair.append('焊斜麻')
            elif '焊麻点' in full: repair.append('焊麻点')
            if '焊齿顶' in full: repair.append('焊齿顶')
            if '车齿纹' in full: repair.append('车齿纹')
            if '修三星' in full: repair.append('修三星齿')
            if '补崩齿' in full: repair.append('补崩齿')
            if '喷涂' in full: repair.append('轴颈喷涂')
            if '裂纹' in full: repair.append('修裂纹')
            if '开孔' in full: repair.append('开孔')
            items.append((pos, rtype, spec, '+'.join(repair) or '综合加工', total))
    all_years[sname] = items

src_wb.close()

# ==================== Create Workbook ====================
wb = Workbook()

# ===== Sheet 1: 历年汇总 =====
ws1 = wb.active
ws1.title = '历年汇总'
col_widths = [8, 20, 12, 16, 22, 16, 12]
style_sheet(ws1, col_widths)

# Title
ws1.merge_cells('A1:G1')
c = ws1.cell(row=1, column=1, value='广西糖业集团红河制糖有限公司 — 外加工项目价格汇总表')
c.font = TITLE_FONT; c.fill = DARK_BG; c.alignment = CENTER
ws1.row_dimensions[1].height = 40

ws1.merge_cells('A2:G2')
c = ws1.cell(row=2, column=1, value=f'数据来源: 历年榨辊加工内容汇总 | 生成日期: 2026-06-14')
c.font = GRAY_FONT; c.fill = DARK_BG; c.alignment = CENTER
ws1.row_dimensions[2].height = 22

# Yearly summary table
row = 4
write_header(ws1, row, ['榨季', '项目数', 'φ710×1370 总价', 'φ810×1670 总价', 'φ1000×2000 总价', '当季总价(元)', '均价(元/项)'])

total_all = 0
count_all = 0
for yr in sorted(all_years.keys(), reverse=True):
    row += 1
    items = all_years[yr]
    s710 = sum(it[4] for it in items if '710' in it[2])
    s810 = sum(it[4] for it in items if '810' in it[2])
    s1000 = sum(it[4] for it in items if '1000' in it[2])
    total = sum(it[4] for it in items)
    avg = total / len(items) if items else 0
    total_all += total
    count_all += len(items)
    fonts = [BOLD_WHITE, WHITE_FONT, WHITE_FONT, WHITE_FONT, WHITE_FONT, GOLD_FONT, WHITE_FONT]
    write_row(ws1, row, [yr, len(items), s710, s810, s1000, total, round(avg,0)], fonts=fonts)

# Total row
row += 1
write_row(ws1, row, ['合计', count_all,
    sum(sum(it[4] for it in all_years[yr] if '710' in it[2]) for yr in all_years),
    sum(sum(it[4] for it in all_years[yr] if '810' in it[2]) for yr in all_years),
    sum(sum(it[4] for it in all_years[yr] if '1000' in it[2]) for yr in all_years),
    total_all, round(total_all/count_all,0) if count_all else 0],
    fonts=[BOLD_WHITE, BOLD_WHITE, BOLD_WHITE, BOLD_WHITE, BOLD_WHITE, Font(name='微软雅黑', size=11, bold=True, color='ffd700'), BOLD_WHITE],
    fills=[CYAN_BG]*7)

# ===== Sheets 2-4: Yearly Details =====
for yr in sorted(all_years.keys(), reverse=True):
    items = all_years[yr]
    if not items:
        continue
    yr_name = yr
    ws = wb.create_sheet(title=f'{yr_name}年明细')
    col_widths = [6, 12, 10, 16, 28, 14, 12]
    style_sheet(ws, col_widths)

    ws.merge_cells('A1:G1')
    c = ws.cell(row=1, column=1, value=f'{yr_name}年榨季 — 外加工项目明细')
    c.font = Font(name='微软雅黑', size=14, bold=True, color='00f0ff')
    c.fill = DARK_BG; c.alignment = CENTER
    ws.row_dimensions[1].height = 36

    row = 3
    write_header(ws, row, ['序号', '辊位', '辊型', '规格', '加工内容', '总价(元)', '占当季比'])

    total = sum(it[4] for it in items)
    items_sorted = sorted(items, key=lambda x: -x[4])

    for i, (pos, rtype, spec, repair, price) in enumerate(items_sorted, 1):
        row += 1
        pct = price / total * 100 if total > 0 else 0
        pct_str = f'{pct:.1f}%'
        fonts = [GRAY_FONT, WHITE_FONT, GRAY_FONT, CYAN_FONT, WHITE_FONT,
                 GOLD_FONT if price > 100000 else (GREEN_FONT if price > 50000 else WHITE_FONT),
                 GRAY_FONT]
        write_row(ws, row, [i, pos, rtype, spec, repair, price, pct_str], fonts=fonts,
                  aligns=[CENTER, CENTER, CENTER, CENTER, LEFT, RIGHT, CENTER])
        ws.row_dimensions[row].height = 22

    # Total row
    row += 1
    write_row(ws, row, ['', '', '', '', '合计', total, '100.0%'],
              fonts=[WHITE_FONT]*5 + [Font(name='微软雅黑', size=11, bold=True, color='ffd700'), BOLD_WHITE],
              fills=[CYAN_BG]*7)

    # Subtotal by spec
    row += 2
    write_header(ws, row, ['规格', '数量', '总价(元)', '均价(元)', '最高价(元)', '最低价(元)', ''])
    specs = {}
    for _, _, spec, _, price in items:
        if spec not in specs: specs[spec] = []
        specs[spec].append(price)
    for spec, prices in sorted(specs.items()):
        row += 1
        write_row(ws, row, [spec, len(prices), sum(prices), round(sum(prices)/len(prices),0),
                            max(prices), min(prices), ''],
                  fonts=[CYAN_FONT, WHITE_FONT, GOLD_FONT, WHITE_FONT, GREEN_FONT, GRAY_FONT, WHITE_FONT])

# ===== Sheet 5: Contract Amounts =====
ws5 = wb.create_sheet(title='合同总价清单')
col_widths = [16, 8, 10, 60, 16]
style_sheet(ws5, col_widths)

ws5.merge_cells('A1:E1')
c = ws5.cell(row=1, column=1, value='合同总价清单（从合同文本提取）')
c.font = Font(name='微软雅黑', size=14, bold=True, color='ffd700')
c.fill = DARK_BG; c.alignment = CENTER
ws5.row_dimensions[1].height = 36

row = 3
write_header(ws5, row, ['合同编号', '年份', '供应商', '项目名称', '合同金额(元)'])

from docx import Document
BASE = Path(r"d:\轮滑\同步文件\樊又榕\材料计划\外加工合同")
contracts = []
for root, dirs, files in os.walk(BASE):
    for f in sorted(files):
        if not f.endswith('.docx'): continue
        fp = Path(root) / f
        rel = str(fp.relative_to(BASE))
        try:
            doc = Document(fp)
            text = '\n'.join([p.text for p in doc.paragraphs[:300]])
            for table in doc.tables[:5]:
                for r in table.rows[:20]:
                    text += '\n' + '|'.join(c.text.strip() for c in r.cells if c.text.strip())
            best = None
            pats = [
                (r'(?:合同总价|合同金额|中标金额|含税总价|总金额|成交价)[^\d]{0,10}[¥￥]?\s*(\d[\d,]{2,}\.?\d*)\s*(万[元]?|[元块])?', 1),
                (r'(?:大写.*?)?人民币[^\d]{0,10}[¥￥]?\s*(\d[\d,]{2,}\.?\d*)\s*(万[元]?)?', 2),
            ]
            for pat, pri in pats:
                ms = re.findall(pat, text, re.IGNORECASE)
                for m in ms:
                    try:
                        amt = float(m[0].replace(',',''))
                        if amt >= 100 and amt < 100000000:
                            if best is None or pri < best[2]:
                                best = (amt, m[1] if len(m)>1 and m[1] else '元', pri)
                    except: pass
            if best:
                cid = re.search(r'(CG\d+|WX\d+)', rel)
                yr_m = re.search(r'(20\d{2})', rel)
                supp = ''
                for s in ['君桂','粤柳','力升','凯博','唐宏','凯南','中辉','鑫荣','兴元','威思','昊宇']:
                    if s in rel: supp = s; break
                desc = re.sub(r'(CG\d+|WX\d+|广西糖业集团红河制糖有限公司|2024年|2025年|2026年)', '', rel)
                desc = desc.strip(' _-\\/').replace('\\','/').replace('外加工件项目合同/','')[:60]
                contracts.append({'id': cid.group(1) if cid else '', 'year': yr_m.group(1) if yr_m else '',
                                  'supplier': supp, 'desc': desc, 'amount': best[0]})
        except: pass

for c in sorted(contracts, key=lambda x: (x['year'], -x['amount'])):
    row += 1
    fonts = [CYAN_FONT, WHITE_FONT, GREEN_FONT, WHITE_FONT,
             Font(name='微软雅黑', size=11, bold=True, color='ffd700') if c['amount'] > 100000 else GOLD_FONT]
    aligns = [CENTER, CENTER, CENTER, LEFT, RIGHT]
    write_row(ws5, row, [c['id'], c['year'], c['supplier'], c['desc'], c['amount']],
              fonts=fonts, aligns=aligns)
    ws5.row_dimensions[row].height = 22

# Total
row += 1
grand_total = sum(c['amount'] for c in contracts)
write_row(ws5, row, ['', '', '', '合计', grand_total],
          fonts=[WHITE_FONT]*4 + [Font(name='微软雅黑', size=12, bold=True, color='ffd700')],
          fills=[CYAN_BG]*5, aligns=[CENTER, CENTER, CENTER, LEFT, RIGHT])

# ===== Sheet 6: Reference Prices =====
ws6 = wb.create_sheet(title='参考单价')
col_widths = [8, 28, 16, 40]
style_sheet(ws6, col_widths)

ws6.merge_cells('A1:D1')
c = ws6.cell(row=1, column=1, value='加工项目参考单价表 (2023-2025)')
c.font = Font(name='微软雅黑', size=14, bold=True, color='00ff88')
c.fill = DARK_BG; c.alignment = CENTER
ws6.row_dimensions[1].height = 36

ref_prices = [
    ('辊轴锻造', [
        ('1370辊轴42CrMo锻', 85000, '榨辊轴材料+锻造'),
        ('1670辊轴42CrMo锻', 34000, '榨辊轴材料+锻造'),
        ('2000辊轴42CrMo锻', 8100, '榨辊轴材料+锻造（较短）'),
    ]),
    ('换壳（顶辊/后辊）', [
        ('1370换壳-顶后', 55000, 'φ710×1370 高效顶辊/高效后辊'),
        ('1370换壳-前', 29500, 'φ710×1370 前辊'),
        ('1670换壳-顶后', 51500, 'φ810×1670 高效顶辊/高效后辊'),
        ('1670换壳-前', 34000, 'φ810×1670 前辊'),
        ('2000换壳-顶后', 73000, 'φ1000×2000 高效顶辊/高效后辊'),
        ('2000换壳-前', 23500, 'φ1000×2000 前辊'),
    ]),
    ('齿面加工', [
        ('车齿纹 1370', 6800, 'φ710×1370'),
        ('车齿纹 1670', 7600, 'φ810×1670'),
        ('车齿纹 2000', 5500, 'φ1000×2000'),
        ('焊斜麻 1370', 6800, 'φ710×1370'),
        ('焊斜麻 1670', 7600, 'φ810×1670'),
        ('焊麻点 1370', 5500, 'φ710×1370'),
        ('焊麻点 1670', 5500, 'φ810×1670'),
        ('焊齿顶', 5500, '通用（各规格）'),
    ]),
    ('修复类', [
        ('轴颈喷涂', 4000, '单端轴颈热喷涂修复'),
        ('修三星齿', 4500, '三星齿修整'),
        ('修复方头', 500, '辊轴方头修复'),
        ('补崩齿-大', 9800, '大面积崩齿补焊'),
        ('补崩齿-小', 8800, '小面积崩齿补焊'),
        ('修裂纹', 6800, '辊壳裂纹修复'),
        ('补焊辊壳端面', 5500, '端面磨损补焊'),
    ]),
    ('人字纹', [
        ('加深人字纹 1370', 4000, 'φ710×1370'),
        ('加深人字纹 1670', 5500, 'φ810×1670'),
        ('加深人字纹 2000', 6800, 'φ1000×2000'),
    ]),
]

row = 3
for category, items in ref_prices:
    ws6.merge_cells(f'A{row}:D{row}')
    c = ws6.cell(row=row, column=1, value=f'▸ {category}')
    c.font = Font(name='微软雅黑', size=12, bold=True, color='00f0ff')
    c.fill = HEADER_BG; c.alignment = Alignment(horizontal='left', vertical='center')
    ws6.row_dimensions[row].height = 28
    row += 1

    write_header(ws6, row, ['序号', '项目名称', '参考单价(元)', '备注'])
    for i, (name, price, note) in enumerate(items, 1):
        row += 1
        write_row(ws6, row, [i, name, price, note],
                  fonts=[GRAY_FONT, WHITE_FONT, GOLD_FONT, GRAY_FONT],
                  aligns=[CENTER, LEFT, RIGHT, LEFT])
    row += 1  # blank row between categories

# ===== Save =====
output_path = Path(r"D:\轮滑\外加工项目价格表.xlsx")
wb.save(output_path)
print(f"价格表已生成: {output_path}")
print(f"包含工作表: {wb.sheetnames}")
