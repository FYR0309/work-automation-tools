"""
环形计时器 UI 组件 - Canvas 绘制霓虹进度环
"""
import tkinter as tk
import math
from timer_engine import TimerState
from theme import *


class NeonTimerRing(tk.Canvas):
    """霓虹环形计时器 - Canvas 自定义组件."""

    def __init__(self, parent, **kwargs):
        width = kwargs.pop('width', 500)
        height = kwargs.pop('height', 500)
        super().__init__(parent, width=width, height=height,
                         bg=BG_DARK, highlightthickness=0, **kwargs)

        self.width = width
        self.height = height
        self.cx = width // 2
        self.cy = height // 2 - 20
        self.radius = TIMER_RADIUS
        self.ring_width = TIMER_RING_WIDTH

        # 动画状态
        self._glow_phase = 0.0
        self._animating = False

        # 当前显示值
        self.progress = 0.0        # 0~1
        self.time_text = "25:00"
        self.state_text = "准备就绪"
        self.state = TimerState.IDLE
        self.pomodoro_count = 0

        self._draw()

    def update(self, progress, time_text, state, pomodoro_count):
        """更新显示内容."""
        self.progress = progress
        self.time_text = time_text
        self.state = state
        self.pomodoro_count = pomodoro_count
        self._draw()

    def start_animation(self):
        """开始发光动画."""
        self._animating = True
        self._animate_glow()

    def stop_animation(self):
        """停止发光动画."""
        self._animating = False

    def _animate_glow(self):
        """脉动发光循环."""
        if not self._animating:
            return
        self._glow_phase += GLOW_PULSE_SPEED
        if self._glow_phase > 2 * math.pi:
            self._glow_phase -= 2 * math.pi
        self._draw()
        self.after(ANIMATION_INTERVAL, self._animate_glow)

    def _get_ring_color(self):
        """根据当前状态返回环颜色."""
        colors = {
            TimerState.IDLE: DIM,
            TimerState.FOCUS: CYAN,
            TimerState.SHORT_BREAK: GREEN,
            TimerState.LONG_BREAK: PURPLE,
            TimerState.PAUSED: GOLD,
        }
        return colors.get(self.state, CYAN)

    def _get_glow_color(self):
        """获取发光颜色."""
        base = self._get_ring_color()
        r, g, b = hex_to_rgb(base)
        # 发光更亮
        r = min(255, int(r * 1.5))
        g = min(255, int(g * 1.5))
        b = min(255, int(b * 1.5))
        return f'#{r:02x}{g:02x}{b:02x}'

    def _draw(self):
        """全部重绘."""
        self.delete("all")

        # 脉动系数
        pulse = 0.5 + 0.5 * math.sin(self._glow_phase)
        is_active = self.state in (TimerState.FOCUS, TimerState.SHORT_BREAK, TimerState.LONG_BREAK)

        # --- 外层发光环 (背景) ---
        glow_r = self.radius + self.ring_width + 10
        for i in range(3):
            r = glow_r + i * 8
            alpha = int((15 - i * 5) * (0.7 + 0.3 * pulse if is_active else 0.4))
            glow_c = self._get_ring_color()
            r_val, g_val, b_val = hex_to_rgb(glow_c)
            color = f'#{r_val:02x}{g_val:02x}{b_val:02x}'
            self.create_oval(
                self.cx - r, self.cy - r, self.cx + r, self.cy + r,
                outline=color, width=1,
                stipple='gray25' if i > 0 else '',
            )

        # --- 背景轨道 ---
        self.create_arc(
            self.cx - self.radius, self.cy - self.radius,
            self.cx + self.radius, self.cy + self.radius,
            outline=DIM, width=self.ring_width,
            style='arc', start=90, extent=-359.9,
        )
        # 轨道发光
        self.create_arc(
            self.cx - self.radius - 4, self.cy - self.radius - 4,
            self.cx + self.radius + 4, self.cy + self.radius + 4,
            outline=DIM, width=1,
            style='arc', start=90, extent=-359.9,
        )

        # --- 进度弧 ---
        if self.progress > 0:
            extent = -359.9 * self.progress
            ring_color = self._get_ring_color()
            # 主进度弧
            self.create_arc(
                self.cx - self.radius, self.cy - self.radius,
                self.cx + self.radius, self.cy + self.radius,
                outline=ring_color, width=self.ring_width,
                style='arc', start=90, extent=extent,
            )
            # 发光层
            glow_c = self._get_glow_color()
            self.create_arc(
                self.cx - self.radius - 2, self.cy - self.radius - 2,
                self.cx + self.radius + 2, self.cy + self.radius + 2,
                outline=glow_c, width=3,
                style='arc', start=90, extent=extent,
            )

        # --- 内圈装饰线 ---
        inner_r = self.radius - self.ring_width - 5
        self.create_oval(
            self.cx - inner_r, self.cy - inner_r,
            self.cx + inner_r, self.cy + inner_r,
            outline=DIM, width=1,
        )

        # --- 计时数字 ---
        # 数字发光阴影
        if is_active:
            shadow_color = self._get_ring_color()
            for offset in range(3, 8, 2):
                alpha_hex = f'{min(40, 20 - offset*4):02x}'
                self.create_text(
                    self.cx + offset, self.cy,
                    text=self.time_text,
                    font=FONT_TIMER,
                    fill=f'{shadow_color}{alpha_hex}',
                )

        # 主数字
        self.create_text(
            self.cx, self.cy,
            text=self.time_text,
            font=FONT_TIMER,
            fill=WHITE,
        )

        # --- 状态文字 ---
        status_color = self._get_ring_color()
        self.create_text(
            self.cx, self.cy + 55,
            text=self.state_text,
            font=FONT_TIMER_SMALL,
            fill=status_color,
        )

        # --- 番茄计数指示器 ---
        indicator_y = self.cy + 90
        for i in range(4):
            dot_x = self.cx - 24 + i * 16
            dot_r = 4
            if i < self.pomodoro_count % 4:
                dot_color = GOLD if self.pomodoro_count % 4 == 0 else CYAN
                # 完成的点带发光
                self.create_oval(
                    dot_x - dot_r - 2, indicator_y - dot_r - 2,
                    dot_x + dot_r + 2, indicator_y + dot_r + 2,
                    fill='', outline=dot_color, width=1,
                    stipple='gray50',
                )
                self.create_oval(
                    dot_x - dot_r, indicator_y - dot_r,
                    dot_x + dot_r, indicator_y + dot_r,
                    fill=dot_color, outline='',
                )
            else:
                self.create_oval(
                    dot_x - dot_r, indicator_y - dot_r,
                    dot_x + dot_r, indicator_y + dot_r,
                    fill='', outline=DIM, width=1.5,
                )

        # --- 进度百分比 ---
        if self.progress > 0:
            pct_text = f"{int(self.progress * 100)}%"
            self.create_text(
                self.cx, self.cy - 70,
                text=pct_text,
                font=FONT_SMALL,
                fill=GRAY,
            )


class TimerControlPanel(tk.Frame):
    """计时器控制按钮组."""

    def __init__(self, parent, **kwargs):
        super().__init__(parent, bg=BG_DARK, **kwargs)

        self._on_start = None
        self._on_pause = None
        self._on_skip = None
        self._on_reset = None

        self._create_widgets()

    def _create_widgets(self):
        """创建控制按钮."""
        button_configs = [
            ("▶  开始", CYAN, self._handle_start),
            ("⏸  暂停", GOLD, self._handle_pause),
            ("⏭  跳过", MAGENTA, self._handle_skip),
            ("↺  重置", GRAY, self._handle_reset),
        ]

        self.buttons = {}
        for i, (text, color, cmd) in enumerate(button_configs):
            btn = tk.Button(
                self, text=text,
                command=cmd,
                font=FONT_BODY,
                bg=BG_CARD, fg=color,
                activebackground=BG_HOVER, activeforeground=glow_color(color),
                relief='flat', bd=0,
                padx=20, pady=8,
                cursor='hand2',
            )
            btn.pack(side='left', padx=6, pady=5)
            self.buttons[text] = btn

            # 悬停效果
            btn.bind('<Enter>', lambda e, b=btn, c=color: b.configure(bg=BG_HOVER, fg=glow_color(c)))
            btn.bind('<Leave>', lambda e, b=btn, c=color: b.configure(bg=BG_CARD, fg=c))

    def _handle_start(self):
        if self._on_start:
            self._on_start()

    def _handle_pause(self):
        if self._on_pause:
            self._on_pause()

    def _handle_skip(self):
        if self._on_skip:
            self._on_skip()

    def _handle_reset(self):
        if self._on_reset:
            self._on_reset()

    def on_start(self, callback):
        self._on_start = callback

    def on_pause(self, callback):
        self._on_pause = callback

    def on_skip(self, callback):
        self._on_skip = callback

    def on_reset(self, callback):
        self._on_reset = callback

    def update_button_states(self, state):
        """根据状态启用/禁用按钮."""
        if state == TimerState.IDLE:
            self.buttons["▶  开始"].configure(state='normal', fg=CYAN)
            self.buttons["⏸  暂停"].configure(state='disabled', fg=DIM)
            self.buttons["⏭  跳过"].configure(state='disabled', fg=DIM)
            self.buttons["↺  重置"].configure(state='normal', fg=GRAY)
        elif state == TimerState.PAUSED:
            self.buttons["▶  开始"].configure(state='normal', fg=CYAN, text="▶  继续")
            self.buttons["⏸  暂停"].configure(state='disabled', fg=DIM)
            self.buttons["⏭  跳过"].configure(state='normal', fg=MAGENTA)
            self.buttons["↺  重置"].configure(state='normal', fg=GRAY)
        else:
            self.buttons["▶  开始"].configure(state='disabled', fg=DIM, text="▶  开始")
            self.buttons["⏸  暂停"].configure(state='normal', fg=GOLD)
            self.buttons["⏭  跳过"].configure(state='normal', fg=MAGENTA)
            self.buttons["↺  重置"].configure(state='normal', fg=GRAY)
