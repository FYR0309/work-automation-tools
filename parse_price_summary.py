# -*- coding: utf-8 -*-
import sys, os, re
from pathlib import Path
from openpyxl import load_workbook

if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

# 1. Parse the main price summary Excel
fp = Path(r"d:\轮滑\同步文件\樊又榕\材料计划\外加工合同\2024年外加工件项目合同\历年榨辊加工内容汇总汇(2024).xlsx")

print("=" * 90)
print("  广西糖业集团红河制糖有限公司 - 外加工项目价格汇总")
print("=" * 90)

wb = load_workbook(fp, data_only=True)

for sname in wb.sheetnames:
    ws = wb[sname]
    print(f"\n{'='*90}")
    print(f"  [{sname}年]")
    print(f"{'='*90}")

    rows = list(ws.iter_rows(max_row=300, values_only=True))

    # Find the reference price table rows
    price_table_start = -1
    for i, row in enumerate(rows):
        vals = [str(v) if v is not None else '' for v in row]
        line = '|'.join(vals)
        if '辊轴' in line and '换壳' in line and '焊' in line:
            price_table_start = i
            break

    if price_table_start >= 0:
        print("\n  [参考单价表]")
        # Collect labels and prices from price table area
        all_items = []
        for i in range(price_table_start, min(price_table_start + 10, len(rows))):
            vals = [str(v) if v is not None else '' for v in rows[i]]
            for v in vals:
                if v and v.strip():
                    # Try to separate numbers from labels
                    parts = v.split('|') if '|' in v else [v]
                    for p in parts:
                        p = p.strip()
                        if re.match(r'^\d+$', p) and int(p) > 100:
                            all_items.append(('NUM', int(p)))
                        elif p and not re.match(r'^\d+$', p):
                            all_items.append(('LABEL', p))

        # Try to pair numbers with labels
        # The data has interleaved prices and descriptions
        prices = [x for x in all_items if x[0] == 'NUM']
        labels = [x for x in all_items if x[0] == 'LABEL']

        # Print structured price list
        print(f"  {'项目':<30} {'单价(元)':>12}")
        print(f"  {'-'*30} {'-'*12}")

        # Known price categories from the document
        price_map = {}

        # Actually, let me just parse differently. The price table might be:
        # Row: 85000 | 34000 | ... | 1370辊轴 | 1670辊轴 | ...
        # Where the number of prices and labels should match

        # Let's parse the first price reference row more carefully
        for i in range(price_table_start, min(price_table_start + 5, len(rows))):
            vals = [str(v).strip() if v is not None else '' for v in rows[i]]
            nums = []
            labs = []
            for v in vals:
                if v:
                    try:
                        n = float(v.replace(',',''))
                        if n > 100:
                            nums.append(n)
                    except:
                        labs.append(v)

            if nums and labs:
                print(f"\n  -- 价格组 {i - price_table_start + 1} --")
                # Try to match
                for j in range(min(len(nums), len(labs))):
                    print(f"  {labs[j]:<30} {nums[j]:>12,.0f}")
                # If more labels than numbers
                for j in range(len(nums), len(labs)):
                    print(f"  {labs[j]:<30} {'(见上)':>12}")
                # If more numbers than labels
                for j in range(len(labs), len(nums)):
                    print(f"  {'(未标注)':<30} {nums[j]:>12,.0f}")

    # Print the detailed item list
    print(f"\n  [详细加工清单]")
    header_printed = False

    for row in rows:
        vals = [str(v).strip() if v is not None else '' for v in row]
        # Skip empty rows
        if not any(v for v in vals):
            continue
        # Skip the price reference rows
        full_line = '|'.join(vals)
        if '辊轴' in full_line and '换壳' in full_line and ('焊' in full_line) and not any(c.isalpha() for c in vals[0] if c):
            continue

        # Look for rows with equipment info and a total price
        # Equipment rows have position info like "1#", "高效顶辊", dimensions, and a total
        has_position = any(re.match(r'\d+#', v) for v in vals if v)
        has_roll_type = any(kw in full_line for kw in ['高效顶辊','高效后辊','前辊','顶辊','后辊'])
        has_dimensions = any(re.match(r'φ\d+', v) for v in vals if v)

        if has_position or has_roll_type or has_dimensions:
            # Find the total (usually the last number before the description)
            numbers_in_row = []
            for v in vals:
                try:
                    n = float(v.replace(',',''))
                    if n > 100:
                        numbers_in_row.append(n)
                except:
                    pass

            # The total is typically the largest number that's not a dimension
            non_dim_nums = [n for n in numbers_in_row if n > 2000 and n != 1370 and n != 1670 and n != 2000]

            # Clean display
            display_vals = [v for v in vals if v and len(v) < 50][:8]
            display = ' | '.join(display_vals)

            if non_dim_nums:
                total = max(non_dim_nums)
                print(f"  {display[:150]}")
                print(f"    >> 总价估计: {total:,.0f} 元")

                # Try to extract roll spec
                spec_match = re.search(r'(φ\d+×?\d*)', display)
                pos_match = re.search(r'(\d+#|前辊|后辊|高效顶辊|高效后辊)', display)
                spec = spec_match.group(1) if spec_match else ''
                pos = pos_match.group(1) if pos_match else ''
                print()

wb.close()

# 2. Also check for contract amounts from DOCX files
print("\n" + "=" * 90)
print("  合同文本中提取的合同总价")
print("=" * 90)

from docx import Document
BASE = Path(r"d:\轮滑\同步文件\樊又榕\材料计划\外加工合同")
for root, dirs, files in os.walk(BASE):
    for f in files:
        if not f.endswith('.docx'):
            continue
        fp = Path(root) / f
        rel = fp.relative_to(BASE)
        try:
            doc = Document(fp)
            text = '\n'.join([p.text for p in doc.paragraphs[:300]])
            # Look for amounts like "人民币XXX元" or "合同总价XXX"
            pats = [
                r'(?:合同总价|合同金额|总金额)[^\d]*[¥￥]?\s*([\d,]{3,}\.?\d*)\s*(万[元]?|[元块])?',
                r'(?:大写[^¥￥]*)?[¥￥]\s*([\d,]{4,}\.?\d*)\s*(万[元]?|[元块])?',
                r'人民币[^¥￥\d]*[¥￥]?\s*([\d,]{4,}\.?\d*)\s*(万[元]?|[元块])?',
            ]
            for pat in pats:
                ms = re.findall(pat, text, re.IGNORECASE)
                for m in ms:
                    try:
                        amt = float(m[0].replace(',',''))
                        unit = m[1] if len(m)>1 and m[1] else '元'
                        if amt >= 100:
                            print(f"[{rel}]")
                            print(f"  合同总价: {amt:,.2f} {unit}")
                    except: pass

            # Also check tables
            for table in doc.tables[:5]:
                for row in table.rows[:20]:
                    cells = [cell.text.strip() for cell in row.cells]
                    line = '|'.join(c for c in cells if c)
                    for pat in pats:
                        ms = re.findall(pat, line, re.IGNORECASE)
                        for m in ms:
                            try:
                                amt = float(m[0].replace(',',''))
                                unit = m[1] if len(m)>1 and m[1] else '元'
                                if amt >= 100:
                                    print(f"[{rel}][表格]")
                                    print(f"  {line[:200]}")
                                    print(f"  金额: {amt:,.2f} {unit}")
                            except: pass
        except Exception as e:
            pass

print("\nDone.")
