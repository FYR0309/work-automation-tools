#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成三年级数学下册期末试卷及答案 —— 最终版"""

import os
from fpdf import FPDF

FONT_SONG = "C:/Windows/Fonts/simsun.ttc"
FONT_HEI  = "C:/Windows/Fonts/simhei.ttf"
FONT_KAI  = "C:/Windows/Fonts/simkai.ttf"


class ExamPDF(FPDF):
    def __init__(self, title_text):
        super().__init__('P', 'mm', 'A4')
        self.title_text = title_text
        self.set_auto_page_break(True, 10)
        self.add_font('Song', '', FONT_SONG)
        self.add_font('Hei',  '', FONT_HEI)
        self.add_font('Kai',  '', FONT_KAI)
        self._in_title = False

    def header(self):
        if self.page_no() == 1:
            self.set_font('Hei', '', 16)
            self.cell(0, 10, self.title_text, align='C', new_x="LMARGIN", new_y="NEXT")
            self.set_line_width(0.5)
            y = self.get_y()
            self.line(self.l_margin, y, self.w - self.r_margin, y)
            self.set_line_width(0.15)
            self.line(self.l_margin, y + 1.3, self.w - self.r_margin, y + 1.3)
            self.ln(3)
        else:
            self.set_font('Song', '', 7)
            self.cell(0, 4, self.title_text + " （续）", align='R', new_x="LMARGIN", new_y="NEXT")

    def footer(self):
        self.set_y(-10)
        self.set_font('Song', '', 7)
        self.cell(0, 7, f'- {self.page_no()} -', align='C')

    # ====== 组件 ======
    def section(self, title):
        self.ln(1)
        self.set_font('Hei', '', 11)
        self.cell(0, 7, title, new_x="LMARGIN", new_y="NEXT")
        self.ln(1)

    def q(self, text, indent=0, sz=10.5):
        """题目行——楷体"""
        self.set_font('Kai', '', sz)
        self.set_x(self.l_margin + indent)
        self.multi_cell(self.w - self.l_margin - self.r_margin - indent, 6, text, align='L')
        self.ln(0.5)

    def simple_q(self, num, text):
        """简单编号题目"""
        self.q(f"{num}. {text}")

    def calc_box(self, x, w, h):
        """竖式计算框 —— 带内横线"""
        self.set_draw_color(170, 170, 170)
        self.set_line_width(0.15)
        self.rect(x, self.get_y(), w, h)
        for i in range(7):
            ly = self.get_y() + 6 + i * 5.5
            if ly < self.get_y() + h - 1:
                self.line(x + 2, ly, x + w - 2, ly)
        self.set_draw_color(0, 0, 0)

    def grid(self, x, side, nx, ny):
        """方格纸"""
        self.set_draw_color(190, 190, 190)
        self.set_line_width(0.1)
        y0 = self.get_y()
        for i in range(nx + 1):
            self.line(x + i * side, y0, x + i * side, y0 + ny * side)
        for j in range(ny + 1):
            self.line(x, y0 + j * side, x + nx * side, y0 + j * side)
        self.set_draw_color(0, 0, 0)

    def stat_table(self, x, headers, data, col_w=24, row_h=6):
        """统计表格"""
        self.set_font('Kai', '', 9)
        self.set_fill_color(235, 235, 235)
        for h in headers:
            self.set_xy(x, self.get_y())
            self.cell(col_w, row_h, h, border=1, align='C', fill=True)
            x += col_w
        self.ln(row_h)
        x_orig = x - col_w * len(headers)
        for d in data:
            self.set_xy(x_orig, self.get_y())
            self.cell(col_w, row_h, d, border=1, align='C')
            x_orig += col_w
        self.ln(row_h + 3)

    def write_area(self, h):
        """留白作答区"""
        self.ln(h)


# ============================================================
# 试卷内容
# ============================================================
def build_exam():
    pdf = ExamPDF("小学三年级数学（下册）期末考试试卷")
    LM = pdf.l_margin
    RM = pdf.r_margin
    page_w = pdf.w
    usable_w = page_w - LM - RM

    pdf.add_page()

    # ---- 卷头 ----
    pdf.set_font('Song', '', 10)
    pdf.cell(45, 5.5, "满分：100分")
    pdf.cell(45, 5.5, "时间：60分钟")
    pdf.cell(0,  5.5, "得分：________", align='R', new_x="LMARGIN", new_y="NEXT")
    pdf.cell(40, 5.5, "姓名：__________")
    pdf.cell(40, 5.5, "班级：__________")
    pdf.cell(0,  5.5, "学号：__________", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

    # 分隔线
    pdf.set_line_width(0.3)
    y = pdf.get_y()
    pdf.line(LM, y, page_w - RM, y)
    pdf.ln(3)

    # ============================
    # 一、填空 (20分)
    # ============================
    pdf.section("一、填空题。（每空1分，共20分）")
    blanks = [
        "1. 一年有（  ）个月，大月有（  ）天，小月有（  ）天。",
        "2. 2026年是（  ）年（填\"平\"或\"闰\"），2月有（  ）天，全年有（  ）天。",
        "3. 24×15的积是（  ），48×30的积是（  ）。",
        "4. 3分米 =（  ）厘米            5千米 =（  ）米",
        "5. 40毫米 =（  ）厘米            2000米 =（  ）千米",
        "6. 8元5角 =（  ）元              12.6元 =（  ）元（  ）角",
        "7. 长方形有（  ）条对称轴，正方形有（  ）条对称轴。",
        "8. 平移改变图形的（  ），不改变图形的（  ）和（  ）。",
    ]
    for b in blanks:
        pdf.q(b)
    pdf.ln(2)

    # ============================
    # 二、判断 (5分)
    # ============================
    pdf.section("二、判断题。（对的在括号里打\"√\"，错的打\"×\"，每题1分，共5分）")
    judges = [
        "1. 一年中相邻的两个大月是7月和8月。（  ）",
        "2. 43×20的积和20×43的积相等。（  ）",
        "3. 1米 = 1000毫米。（  ）",
        "4. 小数都比整数小。（  ）",
        "5. 旋转不改变图形的大小和形状。（  ）",
    ]
    for j in judges:
        pdf.q(j)
    pdf.ln(2)

    # ============================
    # 三、选择 (10分)
    # ============================
    pdf.section("三、选择题。（把正确答案的字母填在括号里，每题2分，共10分）")
    choices = [
        ("1. 下面月份中，属于小月的是（  ）。",
         "   A. 1月          B. 4月          C. 5月"),
        ("2. 38×26的计算结果与下面（  ）相同。",
         "   A. 38×20+38×6      B. 38×20+6      C. 30×26+8"),
        ("3. 下面长度中，最长的是（  ）。",
         "   A. 2千米          B. 2000厘米        C. 200米"),
        ("4. 5.8元表示（  ）。",
         "   A. 5元8角          B. 58元          C. 5元8分"),
        ("5. 下列运动中，属于旋转的是（  ）。",
         "   A. 推拉抽屉          B. 风车转动          C. 电梯上升"),
    ]
    for q_text, opt_text in choices:
        pdf.q(q_text)
        pdf.q(opt_text, indent=5)
        pdf.ln(1)
    pdf.ln(2)

    # ============================
    # 四、计算 (25分)
    # ============================
    # 检查剩余空间，如果不够就换页
    if pdf.get_y() > 165:
        pdf.add_page()

    pdf.section("四、计算题。（共25分）")
    pdf.q("1. 直接写出得数。（每题1分，共8分）", sz=10.5)
    pdf.ln(1)
    calc_rows = [
        "① 20×30 = ________      ② 15×40 = ________",
        "③ 50×12 = ________      ④ 33×20 = ________",
        "⑤ 3.2+4.5 = ________    ⑥ 8.7-5.3 = ________",
        "⑦ 10-3.6 = ________     ⑧ 6.4+2.8 = ________",
    ]
    for r in calc_rows:
        pdf.q(r, indent=6, sz=10)
        pdf.ln(1)
    pdf.ln(2)

    pdf.q("2. 用竖式计算。（每题3分，共9分）", sz=10.5)
    pdf.ln(2)

    # 两列布局：左边2题竖排，右边1题
    x_left  = LM + 5
    x_right = LM + usable_w / 2 + 5
    box_w   = usable_w / 2 - 10
    box_h   = 38
    row1_h  = box_h + 8
    row2_h  = box_h + 4

    pdf.set_font('Kai', '', 10)
    # Row 1: ①(左)  ②(右)
    y1 = pdf.get_y()
    pdf.set_xy(x_left, y1)
    pdf.cell(0, 5, "① 43 × 27 =")
    pdf.set_xy(x_right, y1)
    pdf.cell(0, 5, "② 68 × 35 =")
    pdf.set_y(y1 + 5)
    pdf.calc_box(x_left, box_w, box_h)
    pdf.calc_box(x_right, box_w, box_h)
    pdf.set_y(y1 + row1_h)

    # Row 2: ③ (左)
    y2 = pdf.get_y()
    pdf.set_xy(x_left, y2)
    pdf.cell(0, 5, "③ 205 × 14 =")
    pdf.set_y(y2 + 5)
    pdf.calc_box(x_left, box_w, box_h)
    pdf.set_y(y2 + row2_h)
    pdf.ln(2)

    pdf.q("3. 脱式计算。（每题4分，共8分）", sz=10.5)
    pdf.ln(2)
    y3 = pdf.get_y()
    pdf.set_font('Kai', '', 10)
    pdf.set_xy(x_left, y3)
    pdf.cell(0, 5, "① 12.5 - 3.8 + 6.3")
    pdf.set_xy(x_right, y3)
    pdf.cell(0, 5, "② 25 × 32 - 180")
    pdf.set_y(y3 + 5)
    pdf.calc_box(x_left, box_w, 32)
    pdf.calc_box(x_right, box_w, 32)
    pdf.set_y(y3 + 32 + 8)
    pdf.ln(1)

    # ============================
    # 五、操作 (10分)
    # ============================
    if pdf.get_y() > 170:
        pdf.add_page()

    pdf.section("五、操作题。（共10分）")
    pdf.q("1. 画出下面图形的所有对称轴。（4分）", sz=10.5)
    pdf.ln(1)
    # 方格纸 — 正方形和长方形
    grid_side = 4.5
    gx1 = LM + 8
    pdf.set_font('Song', '', 8)
    pdf.set_xy(gx1 + 5, pdf.get_y())
    pdf.cell(0, 4, "正方形")
    pdf.set_xy(gx1 + 5 + 45, pdf.get_y())
    pdf.cell(0, 4, "长方形")
    pdf.set_y(pdf.get_y() + 4)
    gy = pdf.get_y()
    pdf.grid(gx1,      grid_side, 9, 9)   # 正方形
    pdf.grid(gx1 + 50, grid_side, 12, 7)  # 长方形
    pdf.set_y(gy + 9 * grid_side + 4)
    pdf.ln(3)

    pdf.q("2. 下面是三（1）班同学最喜欢的运动项目统计表，根据表格回答问题。（6分）", sz=10.5)
    pdf.ln(1)
    pdf.stat_table(LM + 8,
                   ['运动项目', '跳绳', '跑步', '篮球', '乒乓球', '足球'],
                   ['人数', '12', '8', '15', '10', '5'])
    pdf.q("（1）一共调查了（  ）名同学。（2分）", indent=3, sz=10.5)
    pdf.q("（2）喜欢（  ）的人数最多，喜欢（  ）的人数最少。（2分）", indent=3, sz=10.5)
    pdf.q("（3）喜欢篮球的比喜欢足球的多（  ）人。（2分）", indent=3, sz=10.5)
    pdf.ln(3)

    # ============================
    # 六、解决问题 (30分)
    # ============================
    if pdf.get_y() > 170:
        pdf.add_page()

    pdf.section("六、解决问题。（共30分）")
    problems = [
        "1. 学校图书馆有24个书架，每个书架5层，每层放35本书。\n   这些书架一共能放多少本书？（5分）",
        "2. 小明家到学校距离3千米，他每天上学放学往返一次，\n   一周上学5天，一共要走多少千米？（5分）",
        "3. 妈妈买了1.5千克苹果和2.3千克橘子。苹果每千克8元，\n   橘子每千克6元。妈妈一共花了多少钱？（6分）",
        "4. 一辆货车一次运45箱货物，每箱重32千克。这辆货车\n   运送18次，一共运送了多少千克货物？（6分）",
        "5. 小红有50元，买故事书花15.8元，买彩笔花12.5元。\n   她还剩多少钱？（4分）",
        "6. 三年级185名同学去春游，每辆大巴车限坐42人。\n   至少需要租几辆大巴车？（4分）",
    ]
    for p in problems:
        pdf.q(p, sz=10.5)
        pdf.write_area(12)

    out = "d:/lunhua/exam_grade3_final.pdf"
    os.makedirs("d:/lunhua", exist_ok=True)
    with open(out, 'wb') as f:
        f.write(pdf.output())
    print(f"[OK] exam: {out}")
    return out


# ============================================================
# 答案
# ============================================================
def build_answer():
    pdf = ExamPDF("小学三年级数学（下册）期末考试 —— 参考答案")
    pdf.add_page()

    # 一
    pdf.section("一、填空题（每空1分，共20分）")
    ans = [
        "1. 12，31，30",
        "2. 平，28，365    【2026÷4=506……2，是平年】",
        "3. 360，1440",
        "4. 30，5000",
        "5. 4，2",
        "6. 8.5，12，6",
        "7. 2，4",
        "8. 位置，大小，形状",
    ]
    for a in ans:
        pdf.q(a, indent=8, sz=10.5)
    pdf.ln(3)

    # 二
    pdf.section("二、判断题（每题1分，共5分）")
    pdf.q("1. √    2. √    3. √    4. ×    5. √", indent=8, sz=10.5)
    pdf.q("※ 第4题：小数不一定比整数小。如 5.3 > 4。", indent=8, sz=9.5)
    pdf.ln(3)

    # 三
    pdf.section("三、选择题（每题2分，共10分）")
    pdf.q("1. B    2. A    3. A    4. A    5. B", indent=8, sz=10.5)
    pdf.q("※ 第3题：2km=2000m，2000cm=20m，200m，2km最长。", indent=8, sz=9.5)
    pdf.ln(3)

    # 四
    pdf.section("四、计算题（共25分）")
    pdf.q("1. 直接写得数（每题1分，共8分）", sz=10.5)
    pdf.q("① 600    ② 600    ③ 600    ④ 660", indent=8, sz=10.5)
    pdf.q("⑤ 7.7    ⑥ 3.4    ⑦ 6.4    ⑧ 9.2", indent=8, sz=10.5)
    pdf.ln(2)

    pdf.q("2. 竖式计算（每题3分，共9分）", sz=10.5)
    pdf.ln(1)
    for a in [
        "① 43×27 = 1161          ② 68×35 = 2380",
        "     4 3                       6 8",
        "  ×  2 7                   ×  3 5",
        "  ———————                  ———————",
        "   3 0 1  (43×7)            3 4 0  (68×5)",
        "   8 6 0  (43×20)         2 0 4 0  (68×30)",
        "  ———————                  ———————",
        " 1 1 6 1                  2 3 8 0",
        "",
        "③ 205×14 = 2870",
        "     2 0 5",
        "  ×    1 4",
        "  ———————",
        "   8 2 0  (205×4)",
        " 2 0 5 0  (205×10)",
        "  ———————",
        " 2 8 7 0",
    ]:
        pdf.q(a, indent=12, sz=9.5)
    pdf.ln(2)

    pdf.q("3. 脱式计算（每题4分，共8分）", sz=10.5)
    pdf.ln(1)
    for a in [
        "① 12.5 - 3.8 + 6.3         ② 25×32 - 180",
        "  = 8.7 + 6.3                   = 800 - 180",
        "  = 15                          = 620",
    ]:
        pdf.q(a, indent=8, sz=10.5)
    pdf.ln(3)

    # 五
    pdf.section("五、操作题（共10分）")
    pdf.q("1. 正方形有4条对称轴（对边中点连线2条 + 对角线2条）；", indent=8, sz=10.5)
    pdf.q("   长方形有2条对称轴（两组对边中点连线）。", indent=8, sz=10.5)
    pdf.ln(2)
    pdf.q("2. 统计题：", indent=8, sz=10.5)
    for a in [
        "（1）50名（12+8+15+10+5=50）",
        "（2）篮球最多，足球最少。",
        "（3）多10人（15-5=10）。",
    ]:
        pdf.q(a, indent=12, sz=10.5)
    pdf.ln(3)

    # 六
    pdf.section("六、解决问题（共30分）")
    solutions = [
        "1. 24×5×35 = 120×35 = 4200（本）",
        "   答：一共能放 4200 本书。",
        "",
        "2. 3×2×5 = 6×5 = 30（千米）",
        "   答：一周一共要走 30 千米。",
        "",
        "3. 苹果：1.5×8 = 12（元）  橘子：2.3×6 = 13.8（元）",
        "   一共：12 + 13.8 = 25.8（元）",
        "   答：妈妈一共花了 25.8 元。",
        "",
        "4. 45×32×18 = 1440×18 = 25920（千克）",
        "   答：一共运送了 25920 千克货物。",
        "",
        "5. 50 - 15.8 - 12.5 = 34.2 - 12.5 = 21.7（元）",
        "   答：她还剩 21.7 元。",
        "",
        "6. 185÷42 = 4（辆）…… 17（人）",
        "   4 + 1 = 5（辆）",
        "   答：至少需要租 5 辆大巴车。",
    ]
    for s in solutions:
        pdf.q(s, indent=8, sz=10.5)

    out = "d:/lunhua/answer_grade3_final.pdf"
    os.makedirs("d:/lunhua", exist_ok=True)
    with open(out, 'wb') as f:
        f.write(pdf.output())
    print(f"[OK] answer: {out}")
    return out


if __name__ == "__main__":
    build_exam()
    build_answer()
    print("Done.")
