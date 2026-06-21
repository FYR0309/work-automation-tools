# -*- coding: utf-8 -*-
"""生成最终价格汇总表格"""
import sys, os, re
from pathlib import Path
from openpyxl import load_workbook

if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

fp = Path(r"d:\轮滑\同步文件\樊又榕\材料计划\外加工合同\2024年外加工件项目合同\历年榨辊加工内容汇总汇(2024).xlsx")
wb = load_workbook(fp, data_only=True)

print()
print("=" * 95)
print("  广西糖业集团红河制糖有限公司 — 外加工项目价格汇总表")
print("=" * 95)

for sname in wb.sheetnames:
    ws = wb[sname]
    rows = list(ws.iter_rows(max_row=300, values_only=True))

    print(f"\n{'─'*95}")
    print(f"  【{sname}年榨季】")
    print(f"{'─'*95}")

    # Collect items
    items = []
    for row in rows:
        vals = [str(v).strip() if v is not None else '' for v in row]
        if not any(v for v in vals):
            continue

        # Detect roll spec
        spec_match = None
        for v in vals:
            m = re.search(r'(φ\d+×?\d*)', v)
            if m:
                spec_match = m.group(1)
                break

        # Detect position and type
        pos = ''
        rtype = ''
        for v in vals:
            if re.match(r'\d+#', v):
                pos = v
                break
            if v in ['前辊', '后辊', '高效顶辊', '高效后辊', '顶辊']:
                rtype = v

        if not pos:
            for v in vals:
                if v in ['前辊', '后辊', '高效顶辊', '高效后辊', '顶辊']:
                    pos = v
                    rtype = v
                    break

        # Extract numbers
        nums = []
        for v in vals:
            try:
                n = float(v.replace(',',''))
                if n > 100:
                    nums.append(n)
            except:
                pass

        # Filter out dimension numbers
        dims = {1370, 1670, 2000, 810, 710, 1000, 2025, 2024, 2023}
        clean_nums = [n for n in nums if n not in dims]

        if pos and clean_nums and spec_match:
            total = clean_nums[-1]  # Last number is usually the total
            if total < 100 or total > 1000000:
                total = max(clean_nums)

            # Determine repair type
            full_line = ' '.join(vals)
            repair = ''
            if '换轴' in full_line and '换壳' in full_line:
                repair = '换轴+换壳'
            elif '换壳' in full_line:
                repair = '换壳'
            elif '换轴' in full_line:
                repair = '换轴'
            if '焊斜麻' in full_line:
                repair += '+焊斜麻'
            elif '焊麻点' in full_line:
                repair += '+焊麻点'
            elif '焊齿顶' in full_line:
                repair += '+焊齿顶'
            if '车齿纹' in full_line:
                repair += '+车齿纹'
            if '喷涂' in full_line:
                repair += '+喷涂'
            if '修三星' in full_line:
                repair += '+修三星齿'
            if '补崩齿' in full_line:
                repair += '+补崩齿'

            items.append((pos, rtype, spec_match, total, repair.strip('+')))

    # Print table
    print(f"  {'序号':<4} {'位置':<6} {'辊型':<10} {'规格':<16} {'加工内容':<30} {'总价(元)':>12}")
    print(f"  {'-'*4} {'-'*6} {'-'*10} {'-'*16} {'-'*30} {'-'*12}")

    total_sum = 0
    for i, (pos, rtype, spec, total, repair) in enumerate(items, 1):
        print(f"  {i:<4} {pos:<6} {rtype:<10} {spec:<16} {repair[:30]:<30} {total:>12,.0f}")
        total_sum += total

    print(f"  {'-'*4} {'-'*6} {'-'*10} {'-'*16} {'-'*30} {'-'*12}")
    print(f"  {'':>4} {'':>6} {'':>10} {'':>16} {'合计':>30} {total_sum:>12,.0f}")

    # Summarize by spec
    print(f"\n  [按辊型规格汇总]")
    print(f"  {'规格':<16} {'数量':<6} {'总价(元)':>14} {'均价(元)':>12}")
    print(f"  {'-'*16} {'-'*6} {'-'*14} {'-'*12}")
    specs = {}
    for _, _, spec, total, _ in items:
        if spec not in specs:
            specs[spec] = {'count': 0, 'total': 0}
        specs[spec]['count'] += 1
        specs[spec]['total'] += total
    for spec, data in sorted(specs.items()):
        avg = data['total'] / data['count']
        print(f"  {spec:<16} {data['count']:<6} {data['total']:>14,.0f} {avg:>12,.0f}")

    # Price categories
    print(f"\n  [加工类型频次分布]")
    repair_types = {}
    for _, _, _, _, repair in items:
        repair_types[repair] = repair_types.get(repair, 0) + 1
    for rt, cnt in sorted(repair_types.items(), key=lambda x: -x[1]):
        print(f"  {rt:<40} {cnt} 项")

wb.close()

# ====== Contract amounts from DOCX ======
print(f"\n{'='*95}")
print(f"  合同总价汇总（从合同文本提取）")
print(f"{'='*95}")

from docx import Document
BASE = Path(r"d:\轮滑\同步文件\樊又榕\材料计划\外加工合同")
contracts = []

for root, dirs, files in os.walk(BASE):
    for f in sorted(files):
        if not f.endswith('.docx'):
            continue
        fp = Path(root) / f
        rel = str(fp.relative_to(BASE))

        try:
            doc = Document(fp)
            text = '\n'.join([p.text for p in doc.paragraphs[:300]])
            for table in doc.tables[:5]:
                for row in table.rows[:20]:
                    text += '\n' + '|'.join(c.text.strip() for c in row.cells if c.text.strip())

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
                        unit = m[1] if len(m)>1 and m[1] else '元'
                        if amt >= 100 and amt < 100000000:
                            if best is None or pri < best[2]:
                                best = (amt, unit, pri)
                    except: pass

            if best:
                cid = re.search(r'(CG\d+|WX\d+)', rel)
                year = re.search(r'(20\d{2})', rel)
                supplier = ''
                for s in ['君桂', '粤柳', '力升', '凯博', '唐宏', '凯南', '中辉', '鑫荣', '兴元', '威思', '昊宇']:
                    if s in rel:
                        supplier = s
                        break
                contracts.append({
                    'id': cid.group(1) if cid else '',
                    'year': year.group(1) if year else '',
                    'supplier': supplier,
                    'amount': best[0],
                    'unit': best[1],
                    'desc': re.sub(r'(CG\d+|WX\d+|广西糖业集团红河制糖有限公司|2024年|2025年|2026年)', '', rel).strip(' _-\\/').replace('\\','/')[:80],
                })
        except:
            pass

if contracts:
    print(f"  {'编号':<14} {'年份':<6} {'供应商':<8} {'金额':>14} {'单位':<6} {'项目描述'}")
    print(f"  {'-'*14} {'-'*6} {'-'*8} {'-'*14} {'-'*6} {'-'*30}")
    for c in sorted(contracts, key=lambda x: (x['year'], x['id'])):
        print(f"  {c['id']:<14} {c['year']:<6} {c['supplier']:<8} {c['amount']:>14,.2f} {c['unit']:<6} {c['desc'][:50]}")

print("\nDone.")
