# -*- coding: utf-8 -*-
import os, re, sys
from pathlib import Path
from openpyxl import load_workbook
from docx import Document

if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

BASE = Path(r"d:\轮滑\同步文件\樊又榕\材料计划\外加工合同")

def clean_amount(s):
    return float(s.replace(',','').replace('，','').strip())

# ====== 1. Parse Excel files ======
print("=" * 80)
print("EXCEL 价格数据")
print("=" * 80)

for root, dirs, files in os.walk(BASE):
    for f in files:
        if not f.endswith(('.xlsx', '.xls')):
            continue
        fp = Path(root) / f
        skip_kw = ['评价', '比价', '资信', '邀标', '法律', '拟定']
        if any(k in f for k in skip_kw):
            continue

        rel = fp.relative_to(BASE)
        try:
            wb = load_workbook(fp, data_only=True)
            for sname in wb.sheetnames[:5]:
                ws = wb[sname]
                for row in ws.iter_rows(max_row=300, values_only=True):
                    vals = [str(v) if v is not None else '' for v in row]
                    line = '|'.join(vals)
                    # Find large numbers
                    numbers = re.findall(r'[\d,]+\.?\d*', line)
                    big_nums = []
                    for n in numbers:
                        try:
                            v = clean_amount(n)
                            if v > 100:
                                big_nums.append(v)
                        except: pass
                    if big_nums:
                        desc_kw = ['辊','齿','轴','圆销','铜瓦','链','板','梳','联轴器','筒瓦','滑块','蔗带','焊','齿轮','三星','尼龙','顶辊']
                        has_desc = any(k in line for k in desc_kw)
                        if has_desc:
                            desc = ' | '.join(str(v) for v in vals if v)[:250]
                            print(f"[{rel}][{sname}]")
                            print(f"  {desc}")
                            print(f"  Numbers: {big_nums}")
                            print()
            wb.close()
        except Exception as e:
            print(f"[SKIP] {fp.name}: {str(e)[:80]}")

# ====== 2. Parse DOCX contracts ======
print("\n" + "=" * 80)
print("DOCX 合同价格数据")
print("=" * 80)

for root, dirs, files in os.walk(BASE):
    for f in files:
        if not f.endswith('.docx'):
            continue
        fp = Path(root) / f
        rel = fp.relative_to(BASE)

        try:
            doc = Document(fp)
            full_text = '\n'.join([p.text for p in doc.paragraphs[:500]])

            # Find amounts
            patterns = [
                (r'(?:合同总价|合同金额|中标金额|含税总价|总金额|中标价|成交价|合同总金额)[：:=\s]*[¥￥]?\s*([\d,]+\.?\d*)\s*(万[元]?|[元块])?', '总价'),
                (r'(?:人民币\s*)[：:=\s]*[¥￥]?\s*([\d,]+\.?\d*)\s*(万[元]?|[元块])?', '人民币'),
                (r'(?:大写.*?)[¥￥]\s*([\d,]+\.?\d*)\s*(万[元]?)?', '大写'),
                (r'[¥￥]\s*([\d,]{3,}\.?\d*)\s*(万[元]?)?', '￥金额'),
            ]

            all_found = []
            for pat, label in patterns:
                matches = re.findall(pat, full_text, re.IGNORECASE)
                for m in matches:
                    amt_str = m[0].replace(',','').strip()
                    try:
                        amt = float(amt_str)
                        unit = m[1] if len(m) > 1 and m[1] else '元'
                        if amt >= 100:
                            all_found.append((amt, unit, label))
                    except: pass

            # Also check tables
            for table in doc.tables[:10]:
                for row in table.rows[:50]:
                    cells = [cell.text.strip() for cell in row.cells]
                    line = ' | '.join(c for c in cells if c)
                    for pat, label in patterns:
                        matches = re.findall(pat, line, re.IGNORECASE)
                        for m in matches:
                            amt_str = m[0].replace(',','').strip()
                            try:
                                amt = float(amt_str)
                                unit = m[1] if len(m) > 1 and m[1] else '元'
                                if amt >= 100:
                                    all_found.append((amt, unit, f'{label}(表格)'))
                            except: pass

            if all_found:
                # Deduplicate
                unique = list(set(all_found))
                unique.sort(key=lambda x: -x[0])
                print(f"[{rel}]")
                for amt, unit, label in unique[:5]:
                    print(f"  {label}: {amt:,.2f} {unit}")
            else:
                preview = full_text.strip()[:200].replace('\n', ' ')
                if len(preview) > 20:
                    print(f"[{rel}] no_amount_found")
                    # print(f"  Preview: {preview[:150]}")

        except Exception as e:
            print(f"[{rel}] ERROR: {str(e)[:80]}")

print("\nDone.")
