"""
统计面板 - Canvas 柱状图 + 数据展示
"""
import tkinter as tk
from theme import *


class StatsPanel(tk.Frame):
    """右侧统计面板."""

    def __init__(self, parent, data_manager, **kwargs):
        super().__init__(parent, bg=BG_PANEL, width=RIGHT_PANEL_WIDTH, **kwargs)
        self.pack_propagate(False)

        self.dm = data_manager

        self._create_widgets()

    def _create_widgets(self):
        # 标题
        header = tk.Frame(self, bg=BG_PANEL)
        header.pack(fill='x', padx=12, pady=(12, 8))
        tk.Label(header, text="📊 统计", font=FONT_HEADING,
                 bg=BG_PANEL, fg=GOLD).pack(side='left')

        self._separator()

        # 统计卡片
        self._create_stat_cards()

        self._separator()

        # 柱状图标题
        tk.Label(self, text="最近 7 天", font=FONT_BODY,
                 bg=BG_PANEL, fg=GRAY).pack(pady=(8, 4))

        # 柱状图 Canvas
        self.chart_canvas = tk.Canvas(self, bg=BG_PANEL,
                                      highlightthickness=0,
                                      height=180, width=RIGHT_PANEL_WIDTH - 20)
        self.chart_canvas.pack(fill='x', padx=10, pady=4)

        self._separator()

        # 总计区
        self.total_frame = tk.Frame(self, bg=BG_PANEL)
        self.total_frame.pack(fill='x', padx=12, pady=8)
        self.total_label = tk.Label(self.total_frame, text="",
                                    font=FONT_BODY, bg=BG_PANEL, fg=WHITE,
                                    justify='left')
        self.total_label.pack(fill='x')

    def _separator(self):
        sep = tk.Frame(self, bg=DIM, height=1)
        sep.pack(fill='x', padx=10, pady=4)

    def _create_stat_cards(self):
        """创建今日/本周统计卡片."""
        cards_frame = tk.Frame(self, bg=BG_PANEL)
        cards_frame.pack(fill='x', padx=10, pady=4)

        self.today_pomos = tk.Label(cards_frame, text="0", font=("Consolas", 28, "bold"),
                                    bg=BG_CARD, fg=CYAN, width=8)
        self.today_pomos.pack(pady=(0, 2))
        tk.Label(cards_frame, text="🍅 今日番茄", font=FONT_SMALL,
                 bg=BG_PANEL, fg=GRAY).pack()

        self.today_minutes = tk.Label(self, text="专注 0 分钟", font=FONT_BODY,
                                      bg=BG_PANEL, fg=WHITE)
        self.today_minutes.pack(pady=(4, 0))

    def refresh(self):
        """刷新统计数据."""
        today = self.dm.get_today_stats()
        week = self.dm.get_week_stats()
        total = self.dm.get_total_stats()

        # 更新今日卡片
        self.today_pomos.configure(text=str(today.get("pomodoros", 0)))
        self.today_minutes.configure(
            text=f"专注 {today.get('focus_minutes', 0)} 分钟")

        # 更新总计
        total_text = (
            f"📅 本周: {sum(d['pomodoros'] for d in week)} 🍅\n"
            f"📅 本月: {self.dm.get_month_stats()['pomodoros']} 🍅\n"
            f"🏆 总计: {total['pomodoros']} 🍅 | "
            f"{total['focus_minutes']} 分钟"
        )
        self.total_label.configure(text=total_text)

        # 绘制柱状图
        self._draw_chart(week)

    def _draw_chart(self, week_data):
        """绘制最近 7 天柱状图."""
        self.chart_canvas.delete("all")

        w = int(self.chart_canvas['width'])
        h = int(self.chart_canvas['height'])
        if w < 10:
            w = RIGHT_PANEL_WIDTH - 20
            h = 180

        max_val = max(max(d["pomodoros"] for d in week_data), 1)
        bar_w = (w - 60) // 7 - 6
        chart_bottom = h - 25
        chart_top = 30
        chart_height = chart_bottom - chart_top

        # 网格线
        for i in range(5):
            y = chart_top + chart_height * i // 4
            self.chart_canvas.create_line(30, y, w - 10, y,
                                          fill=DIM, width=1, dash=(2, 4))
            val = max_val * (4 - i) // 4
            self.chart_canvas.create_text(22, y, text=str(val),
                                          font=FONT_SMALL, fill=GRAY, anchor='e')

        # 柱状图
        for i, day_data in enumerate(week_data):
            x = 40 + i * (bar_w + 8)
            val = day_data["pomodoros"]
            bar_h = (val / max_val) * chart_height if val > 0 else 2

            # 柱体
            y0 = chart_bottom - bar_h
            y1 = chart_bottom

            # 渐变色柱体（通过多个矩形模拟）
            if val > 0:
                # 发光底
                self.chart_canvas.create_rectangle(
                    x - 2, y0 - 2, x + bar_w + 2, y1 + 2,
                    fill='', outline=CYAN_GLOW, width=1,
                )
                # 主柱体
                self.chart_canvas.create_rectangle(
                    x, y0, x + bar_w, y1,
                    fill=CYAN, outline='', width=0,
                )
                # 顶部高亮
                self.chart_canvas.create_rectangle(
                    x, y0, x + bar_w, y0 + 3,
                    fill=glow_color(CYAN), outline='',
                )

            # 日期标签
            date_str = day_data["date"][-5:]  # MM-DD
            self.chart_canvas.create_text(
                x + bar_w // 2, chart_bottom + 12,
                text=date_str, font=FONT_SMALL, fill=GRAY,
            )

            # 数值标签
            if val > 0:
                self.chart_canvas.create_text(
                    x + bar_w // 2, y0 - 10,
                    text=str(val), font=FONT_SMALL, fill=CYAN,
                )

        # 图例
        self.chart_canvas.create_text(
            w // 2, h - 5,
            text="🍅 = 1 个番茄 (25分钟专注)",
            font=FONT_SMALL, fill=GRAY,
        )
