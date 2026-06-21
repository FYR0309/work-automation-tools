"""
提取外加工合同目录中的所有价格信息
"""
import os
import re
import sys
import glob
from pathlib import Path

# Fix encoding for Windows console
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

BASE_DIR = Path(r"d:\轮滑\同步文件\樊又榕\材料计划\外加工合同")

def extract_text_from_pdf(filepath):
    """从PDF提取文字."""
    try:
        import pdfplumber
        text = ""
        with pdfplumber.open(filepath) as pdf:
            for page in pdf.pages[:5]:  # 前5页
                t = page.extract_text()
                if t:
                    text += t + "\n"
        return text
    except Exception as e:
        return f"[PDF读取失败: {e}]"


def extract_text_from_docx(filepath):
    """从Word文档提取文字."""
    try:
        from docx import Document
        doc = Document(filepath)
        text = ""
        for para in doc.paragraphs[:200]:  # 前200段
            if para.text:
                text += para.text + "\n"
        # Also check tables
        for table in doc.tables[:20]:
            for row in table.rows[:50]:
                cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if cells:
                    text += " | ".join(cells) + "\n"
        return text
    except Exception as e:
        return f"[DOCX读取失败: {e}]"


def extract_text_from_xlsx(filepath):
    """从Excel提取文字."""
    try:
        from openpyxl import load_workbook
        wb = load_workbook(filepath, data_only=True)
        text = ""
        for sheet_name in wb.sheetnames[:5]:
            ws = wb[sheet_name]
            text += f"\n--- Sheet: {sheet_name} ---\n"
            for row in ws.iter_rows(max_row=100, values_only=True):
                cells = [str(c) if c is not None else "" for c in row]
                line = " | ".join(c for c in cells if c)
                if line.strip():
                    text += line + "\n"
        return text
    except Exception as e:
        return f"[XLSX读取失败: {e}]"


def extract_text_from_doc(filepath):
    """从旧版.doc提取文字(尝试)."""
    try:
        # 尝试用python-docx (可能不支持旧版doc)
        return extract_text_from_docx(filepath)
    except:
        return f"[DOC文件，无法直接读取]"


def find_prices(text, context_chars=80):
    """在文本中查找价格相关信息."""
    results = []

    # 价格模式
    patterns = [
        # 具体金额模式
        (r'(?:金额|总价|合计|总金额|合同金额|中标金额|报价|预算金额|采购金额)[：:\s]*[¥￥]?\s*(\d[\d,]*\.?\d*)\s*(?:万[元]?|[元块]|万元)?', '金额关键字'),
        (r'(?:含税总价|不含税总价|含税金额|不含税金额|合同总价|中标总价)[：:\s]*[¥￥]?\s*(\d[\d,]*\.?\d*)\s*(?:万[元]?|[元块])?', '总价关键字'),
        (r'(?:单价|综合单价|含税单价|不含税单价)[：:\s]*[¥￥]?\s*(\d[\d,]*\.?\d*)\s*(?:[元块]|万元)?', '单价关键字'),
        (r'[¥￥]\s*(\d[\d,]*\.?\d*)\s*(?:万[元]?|[元块]|万元)?', '¥符号金额'),
        (r'(\d[\d,]*\.?\d*)\s*(?:万元|万)', '万元金额'),
        # 项目编号+金额
        (r'(?:CG|WX)\d{4,6}[^¥]*[¥￥]\s*(\d[\d,]*\.?\d*)', '项目编号+金额'),
    ]

    for pattern, label in patterns:
        matches = re.finditer(pattern, text, re.IGNORECASE)
        for m in matches:
            price_str = m.group(1).replace(',', '')
            try:
                price = float(price_str)
                # 获取上下文
                start = max(0, m.start() - context_chars)
                end = min(len(text), m.end() + context_chars)
                context = text[start:end].replace('\n', ' ').strip()
                results.append({
                    'price': price,
                    'unit_hint': '万元' if '万' in m.group(0) else ('元' if '元' in m.group(0) else '未知'),
                    'context': context[:200],
                    'pattern': label
                })
            except ValueError:
                pass

    return results


def extract_project_info(dirname):
    """从目录名提取项目信息."""
    # 提取项目编号
    project_id = ""
    match = re.search(r'(CG\d{4,6}|WX\d{4,6})', dirname)
    if match:
        project_id = match.group(1)

    # 提取供应商
    suppliers = []
    for s in ['君桂', '粤柳', '力升', '凯博', '唐宏', '凯南', '中辉', '鑫荣']:
        if s in dirname:
            suppliers.append(s)

    # 提取年份
    year = ""
    match = re.search(r'(20\d{2})', dirname)
    if match:
        year = match.group(1)

    return {
        'project_id': project_id,
        'year': year,
        'suppliers': suppliers,
    }


def main():
    print("=" * 80)
    print("外加工合同价格信息提取")
    print("=" * 80)

    all_files = []
    for root, dirs, files in os.walk(BASE_DIR):
        for f in files:
            if f.endswith(('.pdf', '.docx', '.doc', '.xlsx', '.xls')):
                all_files.append(Path(root) / f)

    print(f"\n共找到 {len(all_files)} 个文件\n")

    # 按目录分组
    project_dirs = {}
    for fp in all_files:
        parent = fp.parent
        if parent not in project_dirs:
            project_dirs[parent] = []
        project_dirs[parent].append(fp)

    all_price_data = []

    for parent_dir, files in sorted(project_dirs.items()):
        rel_path = parent_dir.relative_to(BASE_DIR)
        info = extract_project_info(str(parent_dir))

        print(f"\n{'='*60}")
        print(f"[DIR] {rel_path}")
        print(f"   Project: {info['project_id']} | Year: {info['year']} | Supplier: {', '.join(info['suppliers'])}")

        dir_prices = []

        for fp in sorted(files):
            fname = fp.name.lower()
            print(f"   [FILE] {fp.name} ...", end=" ")

            # 只处理关键文件（跳过资信审查、法律意见书等非价格文件）
            skip_keywords = ['法律意见书', '资信审查', '成交通知书', '合同处理单', '收货地址', '开票资料']
            if any(kw in fp.name for kw in skip_keywords):
                print("skip")
                continue

            # 提取文字
            ext = fp.suffix.lower()
            try:
                if ext == '.pdf':
                    text = extract_text_from_pdf(fp)
                elif ext in ('.docx', '.doc'):
                    text = extract_text_from_docx(fp) if ext == '.docx' else extract_text_from_doc(fp)
                elif ext in ('.xlsx', '.xls'):
                    text = extract_text_from_xlsx(fp)
                else:
                    print("不支持")
                    continue
            except Exception as e:
                print(f"读取失败: {e}")
                continue

            # 查找价格
            prices = find_prices(text)
            if prices:
                print(f"Found {len(prices)} prices")
                for p in prices[:10]:  # 最多显示10个
                    unit = p['unit_hint']
                    amount = p['price']
                    # 尝试判断单位
                    if unit == '未知' and amount > 100:
                        unit = '元(可能)'

                    dir_prices.append({
                        'file': fp.name,
                        'amount': amount,
                        'unit': unit,
                        'context': p['context'][:150],
                        'pattern': p['pattern'],
                    })

                    # 显示关键价格（可能的总价）
                    if p['pattern'] in ('总价关键字', '金额关键字', '万元金额') or amount > 1000:
                        print(f"      [PRICE] {p['pattern']}: {amount} {unit}")
                        print(f"         {p['context'][:120]}")
            else:
                print("no price")

        if dir_prices:
            all_price_data.append({
                'path': str(rel_path),
                'project_id': info['project_id'],
                'year': info['year'],
                'suppliers': info['suppliers'],
                'prices': dir_prices,
            })

    # ========== 汇总表格 ==========
    print("\n\n")
    print("=" * 100)
    print("[SUMMARY] 价格信息汇总表")
    print("=" * 100)
    print()

    for item in all_price_data:
        print(f"### {item['project_id']} ({item['year']}) - {', '.join(item['suppliers'])}")
        print(f"    目录: {item['path']}")
        print(f"    {'文件':<40} {'金额':>12} {'单位':<8} {'来源':<12}")
        print(f"    {'-'*40} {'-'*12} {'-'*8} {'-'*12}")
        for p in item['prices']:
            # 只显示大额价格（可能是合同总价）
            if p['amount'] > 100 or p['pattern'] in ('总价关键字', '金额关键字', '万元金额', '项目编号+金额'):
                print(f"    {p['file'][:38]:<40} {p['amount']:>12,.2f} {p['unit']:<8} {p['pattern']:<12}")
        print()

    # 保存详细结果到文件
    output_path = Path(r"D:\轮滑\外加工合同价格汇总.txt")
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write("外加工合同价格信息汇总\n")
        f.write("=" * 100 + "\n\n")
        for item in all_price_data:
            f.write(f"### {item['project_id']} ({item['year']}) - {', '.join(item['suppliers'])}\n")
            f.write(f"    目录: {item['path']}\n")
            f.write(f"    {'文件':<40} {'金额':>12} {'单位':<8} {'来源':<12}\n")
            f.write(f"    {'-'*40} {'-'*12} {'-'*8} {'-'*12}\n")
            for p in item['prices']:
                f.write(f"    {p['file'][:38]:<40} {p['amount']:>12.2f} {p['unit']:<8} {p['pattern']:<12}\n")
            f.write("\n")
            f.write("详细信息:\n")
            for p in item['prices']:
                f.write(f"    [{p['pattern']}] {p['amount']} {p['unit']}\n")
                f.write(f"    {p['context']}\n\n")

    print(f"\n详细结果已保存到: {output_path}")

if __name__ == '__main__':
    main()
