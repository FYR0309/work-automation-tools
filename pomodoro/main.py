"""
🍅 暗黑科技风番茄钟 - 主入口
Dark Sci-Fi Neon Pomodoro Timer
"""
import sys
import os
import tkinter as tk
from pathlib import Path

# 确保项目路径正确
sys.path.insert(0, str(Path(__file__).parent))

from theme import *
from timer_engine import PomodoroEngine, TimerState
from data_manager import (
    load_tasks, save_tasks, add_task, update_task, delete_task, increment_pomodoro,
    load_stats, record_pomodoro, get_today_stats, get_week_stats,
    get_month_stats, get_total_stats, load_settings, save_settings,
)
from ui_timer import NeonTimerRing, TimerControlPanel
from ui_tasks import TaskPanel
from ui_stats import StatsPanel
from ui_settings import SettingsPanel
from sound_manager import SoundManager, send_notification


# 适配器 - 使 ui_*.py 可以通过 dm.xxx() 调用 data_manager 函数
class DataManager:
    """适配器：委托给 data_manager 模块函数."""

    @staticmethod
    def load_tasks(): return load_tasks()
    @staticmethod
    def save_tasks(tasks): return save_tasks(tasks)
    @staticmethod
    def add_task(name, description=""): return add_task(name, description)
    @staticmethod
    def update_task(task_id, **kwargs): return update_task(task_id, **kwargs)
    @staticmethod
    def delete_task(task_id): return delete_task(task_id)
    @staticmethod
    def increment_pomodoro(task_id): return increment_pomodoro(task_id)
    @staticmethod
    def load_stats(): return load_stats()
    @staticmethod
    def record_pomodoro(task_id=None, task_name=None, duration_min=25):
        return record_pomodoro(task_id, task_name, duration_min)
    @staticmethod
    def get_today_stats(): return get_today_stats()
    @staticmethod
    def get_week_stats(): return get_week_stats()
    @staticmethod
    def get_month_stats(): return get_month_stats()
    @staticmethod
    def get_total_stats(): return get_total_stats()
    @staticmethod
    def load_settings(): return load_settings()
    @staticmethod
    def save_settings(settings): return save_settings(settings)


class PomodoroApp:
    """番茄钟主应用."""

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("🍅 POMODORO — 暗黑科技风番茄钟")
        self.root.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")
        self.root.minsize(WINDOW_MIN_WIDTH, WINDOW_MIN_HEIGHT)
        self.root.configure(bg=BG_DARK)

        # 设置窗口图标(如果有)
        try:
            self.root.iconbitmap(default='')
        except Exception:
            pass

        # 核心模块
        self.engine = PomodoroEngine()
        self.sound = SoundManager()
        self.dm = DataManager()

        # 加载设置
        settings = load_settings()
        self.engine.configure(
            focus_min=settings["focus_minutes"],
            short_break_min=settings["short_break_minutes"],
            long_break_min=settings["long_break_minutes"],
            long_interval=settings["long_break_interval"],
        )
        self.sound.volume = settings.get("volume", 0.5)
        self.notifications_enabled = settings.get("notifications_enabled", True)
        self.auto_start_break = settings.get("auto_start_break", True)

        # 当前选中的任务
        self.current_task = None

        # 构建 UI
        self._build_ui()

        # 绑定引擎回调
        self._bind_engine()

        # 定时刷新 UI (从引擎线程同步到主线程)
        self._schedule_ui_update()

        # 关闭窗口时清理
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    # ==================== UI 构建 ====================

    def _build_ui(self):
        """构建主界面."""
        # --- 顶部标题栏 ---
        title_bar = tk.Frame(self.root, bg=BG_DARK, height=40)
        title_bar.pack(fill='x', side='top')
        title_bar.pack_propagate(False)

        title_label = tk.Label(title_bar, text="🍅 POMODORO",
                               font=("Consolas", 20, "bold"),
                               bg=BG_DARK, fg=CYAN)
        title_label.pack(side='left', padx=16, pady=4)

        version_label = tk.Label(title_bar, text="v1.0 · 暗黑科技风",
                                 font=FONT_SMALL, bg=BG_DARK, fg=DIM)
        version_label.pack(side='left', pady=4)

        # 分隔线
        tk.Frame(self.root, bg=DIM, height=1).pack(fill='x')

        # --- 主内容区域 (三栏) ---
        main_area = tk.Frame(self.root, bg=BG_DARK)
        main_area.pack(fill='both', expand=True)

        # 左栏：任务面板
        task_container = tk.Frame(main_area, bg=BG_PANEL)
        task_container.pack(side='left', fill='y')
        self.task_panel = TaskPanel(task_container, self.dm)
        self.task_panel.pack(fill='both', expand=True)
        self.task_panel.on_task_select(self._on_task_selected)
        self.task_panel.on_task_complete(self._on_task_completed)

        # 中栏：计时器
        center_frame = tk.Frame(main_area, bg=BG_DARK)
        center_frame.pack(side='left', fill='both', expand=True)

        self.timer_ring = NeonTimerRing(center_frame, width=500, height=440)
        self.timer_ring.pack(pady=(20, 10))

        self.control_panel = TimerControlPanel(center_frame)
        self.control_panel.pack(pady=10)
        self.control_panel.on_start(self._on_start)
        self.control_panel.on_pause(self._on_pause)
        self.control_panel.on_skip(self._on_skip)
        self.control_panel.on_reset(self._on_reset)

        # 白噪音控制
        sound_frame = tk.Frame(center_frame, bg=BG_DARK)
        sound_frame.pack(pady=(5, 10))

        tk.Label(sound_frame, text="🔊", font=("Consolas", 14),
                 bg=BG_DARK, fg=GRAY).pack(side='left', padx=(0, 6))

        self.sound_btn = tk.Button(sound_frame,
                                   text="环境音: 关",
                                   command=self._toggle_sound,
                                   font=FONT_SMALL, bg=BG_CARD, fg=GRAY,
                                   activebackground=BG_HOVER, activeforeground=GREEN,
                                   relief='flat', bd=0, padx=10, pady=4,
                                   cursor='hand2')
        self.sound_btn.pack(side='left')

        # 右栏：统计 + 设置 (Notebook 切换)
        right_frame = tk.Frame(main_area, bg=BG_PANEL)
        right_frame.pack(side='right', fill='y')

        # Tab 切换按钮
        tab_bar = tk.Frame(right_frame, bg=BG_PANEL)
        tab_bar.pack(fill='x', padx=8, pady=(8, 0))

        self.tab_stats_btn = tk.Button(tab_bar, text="📊 统计",
                                       command=self._show_stats_tab,
                                       font=FONT_BODY, bg=BG_PANEL, fg=GOLD,
                                       activebackground=BG_PANEL,
                                       activeforeground=GOLD,
                                       relief='flat', bd=0, padx=10, pady=4,
                                       cursor='hand2')
        self.tab_stats_btn.pack(side='left')

        self.tab_settings_btn = tk.Button(tab_bar, text="⚙ 设置",
                                          command=self._show_settings_tab,
                                          font=FONT_BODY, bg=BG_PANEL, fg=GRAY,
                                          activebackground=BG_PANEL,
                                          activeforeground=MAGENTA,
                                          relief='flat', bd=0, padx=10, pady=4,
                                          cursor='hand2')
        self.tab_settings_btn.pack(side='left')

        tk.Frame(right_frame, bg=DIM, height=1).pack(fill='x', padx=8)

        # 面板容器
        self.right_container = tk.Frame(right_frame, bg=BG_PANEL)
        self.right_container.pack(fill='both', expand=True)

        self.stats_panel = StatsPanel(self.right_container, self.dm)
        self.settings_panel = SettingsPanel(self.right_container, self.dm)
        self.settings_panel.on_settings_changed(self._on_settings_updated)

        # 默认显示统计
        self._show_stats_tab()

        # --- 底部状态栏 ---
        tk.Frame(self.root, bg=DIM, height=1).pack(fill='x')

        status_bar = tk.Frame(self.root, bg=BG_DARK, height=28)
        status_bar.pack(fill='x', side='bottom')
        status_bar.pack_propagate(False)

        self.status_label = tk.Label(status_bar, text="▷ 准备就绪",
                                     font=FONT_SMALL, bg=BG_DARK, fg=GRAY)
        self.status_label.pack(side='left', padx=12, pady=4)

        self.pomo_count_label = tk.Label(status_bar, text="🍅: 0",
                                         font=FONT_SMALL, bg=BG_DARK, fg=CYAN)
        self.pomo_count_label.pack(side='right', padx=12, pady=4)

    # ==================== Tab 切换 ====================

    def _show_stats_tab(self):
        self.settings_panel.pack_forget()
        self.stats_panel.pack(fill='both', expand=True)
        self.stats_panel.refresh()
        self.tab_stats_btn.configure(fg=GOLD)
        self.tab_settings_btn.configure(fg=GRAY)

    def _show_settings_tab(self):
        self.stats_panel.pack_forget()
        self.settings_panel.pack(fill='both', expand=True)
        self.tab_stats_btn.configure(fg=GRAY)
        self.tab_settings_btn.configure(fg=MAGENTA)

    # ==================== 引擎回调 ====================

    def _bind_engine(self):
        """绑定计时引擎事件."""
        self.engine.on_tick(self._on_engine_tick)
        self.engine.on_state_change(self._on_engine_state_change)
        self.engine.on_complete(self._on_engine_complete)

    def _on_engine_tick(self, remaining_seconds):
        """引擎每秒回调（在后台线程中）."""
        # 通过 after 在主线程更新 UI
        pass  # UI 更新在 _schedule_ui_update 中统一处理

    def _on_engine_state_change(self, new_state):
        """引擎状态变化."""
        self.root.after(0, lambda: self._update_ui_for_state(new_state))

    def _on_engine_complete(self, completed_state):
        """计时完成."""
        self.root.after(0, lambda: self._handle_completion(completed_state))

    def _schedule_ui_update(self):
        """定时从引擎同步状态到 UI."""
        self._update_timer_display()

        # 更新状态栏
        state_texts = {
            TimerState.IDLE: "▷ 准备就绪",
            TimerState.FOCUS: "▶ 专注中...",
            TimerState.SHORT_BREAK: "⏸ 短休息",
            TimerState.LONG_BREAK: "⏸ 长休息",
            TimerState.PAUSED: "⏯ 已暂停",
        }
        status = state_texts.get(self.engine.state, "")
        task_name = ""
        if self.current_task:
            task_name = f" | 📋 {self.current_task.get('name', '')}"
        self.status_label.configure(text=f"{status}{task_name}")
        self.pomo_count_label.configure(
            text=f"🍅: {self.engine.total_pomodoros}")

        # 每 100ms 刷新
        self.root.after(100, self._schedule_ui_update)

    def _update_timer_display(self):
        """更新计时器显示."""
        self.timer_ring.update(
            progress=self.engine.get_progress(),
            time_text=self.engine.get_display_time(),
            state=self.engine.state,
            pomodoro_count=self.engine.pomodoro_count,
        )

    def _update_ui_for_state(self, state):
        """根据状态更新 UI 元素."""
        self.control_panel.update_button_states(state)

        if state in (TimerState.FOCUS, TimerState.SHORT_BREAK, TimerState.LONG_BREAK):
            self.timer_ring.start_animation()
        else:
            self.timer_ring.stop_animation()

    # ==================== 完成处理 ====================

    def _handle_completion(self, completed_state):
        """处理计时完成."""
        settings = load_settings()

        if completed_state == TimerState.FOCUS:
            # 番茄完成！
            task_id = self.current_task.get("id") if self.current_task else None
            task_name = self.current_task.get("name") if self.current_task else None

            # 记录统计
            record_pomodoro(task_id=task_id, task_name=task_name,
                            duration_min=settings["focus_minutes"])

            # 更新任务番茄数
            if task_id:
                increment_pomodoro(task_id)

            # 通知
            if settings.get("notifications_enabled", True):
                send_notification(
                    "🍅 番茄完成！",
                    f"已完成 {settings['focus_minutes']} 分钟专注\n"
                    f"任务: {task_name or '未指定'}\n"
                    f"休息一下吧！",
                )

            # 播放提示音
            if settings.get("sound_enabled", True):
                try:
                    import winsound
                    winsound.Beep(880, 200)
                    self.root.after(200, lambda: winsound.Beep(1100, 300))
                except Exception:
                    pass

            # 自动开始休息
            if settings.get("auto_start_break", True):
                self.root.after(500, lambda: self.engine.start())

        elif completed_state in (TimerState.SHORT_BREAK, TimerState.LONG_BREAK):
            # 休息结束
            if settings.get("notifications_enabled", True):
                break_type = "短休息" if completed_state == TimerState.SHORT_BREAK else "长休息"
                send_notification(
                    "⏰ 休息结束！",
                    f"{break_type}时间到，准备开始新的番茄！",
                )

            if settings.get("sound_enabled", True):
                try:
                    import winsound
                    for freq in [660, 880, 1100]:
                        winsound.Beep(freq, 150)
                except Exception:
                    pass

        # 刷新任务面板和统计
        self.task_panel.refresh()
        self.stats_panel.refresh()

    # ==================== 按钮事件 ====================

    def _on_start(self):
        self.engine.start()
        # 开始播放环境音
        settings = load_settings()
        if settings.get("sound_enabled", True) and not self.sound.playing:
            self.sound.play(settings.get("sound_type", "海浪"))
            self.sound_btn.configure(text=f"环境音: {settings['sound_type']}", fg=GREEN)

    def _on_pause(self):
        self.engine.pause()

    def _on_skip(self):
        self.engine.skip()

    def _on_reset(self):
        self.engine.reset()

    def _on_task_selected(self, task):
        """选中任务时."""
        self.current_task = task
        if task:
            self.status_label.configure(
                text=f"▷ 已选任务: {task['name']} | 🍅×{task.get('pomodoros', 0)}")

    def _on_task_completed(self, task):
        """任务完成/取消完成时."""
        self.stats_panel.refresh()

    def _toggle_sound(self):
        """切换环境音."""
        if self.sound.playing:
            self.sound.stop()
            self.sound_btn.configure(text="环境音: 关", fg=GRAY)
        else:
            settings = load_settings()
            sound_type = settings.get("sound_type", "海浪")
            self.sound.play(sound_type)
            self.sound_btn.configure(text=f"环境音: {sound_type}", fg=GREEN)

    def _on_settings_updated(self, settings):
        """设置更新后."""
        self.engine.configure(
            focus_min=settings["focus_minutes"],
            short_break_min=settings["short_break_minutes"],
            long_break_min=settings["long_break_minutes"],
            long_interval=settings["long_break_interval"],
        )
        self.sound.volume = settings.get("volume", 0.5)
        self.notifications_enabled = settings.get("notifications_enabled", True)
        self.auto_start_break = settings.get("auto_start_break", True)

        # 更新声音按钮
        if self.sound.playing:
            self.sound_btn.configure(
                text=f"环境音: {settings.get('sound_type', '海浪')}", fg=GREEN)
        else:
            self.sound_btn.configure(text="环境音: 关", fg=GRAY)

        # 根据设置启停声音
        if settings.get("sound_enabled", True) and self.engine.is_running():
            if not self.sound.playing:
                self.sound.play(settings.get("sound_type", "海浪"))
                self.sound_btn.configure(
                    text=f"环境音: {settings['sound_type']}", fg=GREEN)
        elif not settings.get("sound_enabled", True):
            self.sound.stop()
            self.sound_btn.configure(text="环境音: 关", fg=GRAY)

    def _on_close(self):
        """关闭窗口清理."""
        self.sound.stop()
        self.root.destroy()

    # ==================== 运行 ====================

    def run(self):
        """启动应用."""
        # 初始 UI 状态
        self.control_panel.update_button_states(TimerState.IDLE)
        self.stats_panel.refresh()

        # 居中窗口
        self.root.update_idletasks()
        self.root.eval('tk::PlaceWindow . center')

        self.root.mainloop()


if __name__ == "__main__":
    app = PomodoroApp()
    app.run()
