"""
设置面板
"""
import tkinter as tk
from theme import *


class SettingsPanel(tk.Frame):
    """设置面板."""

    def __init__(self, parent, data_manager, **kwargs):
        super().__init__(parent, bg=BG_PANEL, width=RIGHT_PANEL_WIDTH, **kwargs)
        self.pack_propagate(False)

        self.dm = data_manager
        self.settings = self.dm.load_settings()
        self._on_settings_changed = None

        self._create_widgets()

    def _create_widgets(self):
        # 标题
        header = tk.Frame(self, bg=BG_PANEL)
        header.pack(fill='x', padx=12, pady=(12, 8))
        tk.Label(header, text="⚙ 设置", font=FONT_HEADING,
                 bg=BG_PANEL, fg=MAGENTA).pack(side='left')

        self._separator()

        # 可滚动容器
        settings_container = tk.Frame(self, bg=BG_PANEL)
        settings_container.pack(fill='both', expand=True, padx=10, pady=4)

        # --- 计时设置 ---
        tk.Label(settings_container, text="⏱ 计时设置", font=FONT_HEADING,
                 bg=BG_PANEL, fg=CYAN).pack(anchor='w', pady=(8, 4))

        self.focus_var = tk.IntVar(value=self.settings["focus_minutes"])
        self._create_slider(settings_container, "专注时长 (分钟)",
                            self.focus_var, 5, 60, self._on_change)

        self.short_break_var = tk.IntVar(value=self.settings["short_break_minutes"])
        self._create_slider(settings_container, "短休息 (分钟)",
                            self.short_break_var, 1, 15, self._on_change)

        self.long_break_var = tk.IntVar(value=self.settings["long_break_minutes"])
        self._create_slider(settings_container, "长休息 (分钟)",
                            self.long_break_var, 5, 30, self._on_change)

        self.interval_var = tk.IntVar(value=self.settings["long_break_interval"])
        self._create_slider(settings_container, "长休息间隔 (番茄数)",
                            self.interval_var, 2, 8, self._on_change)

        self._separator()

        # --- 音频设置 ---
        tk.Label(settings_container, text="🔊 音频设置", font=FONT_HEADING,
                 bg=BG_PANEL, fg=GREEN).pack(anchor='w', pady=(8, 4))

        # 启用/禁用
        audio_frame = tk.Frame(settings_container, bg=BG_PANEL)
        audio_frame.pack(fill='x', pady=2)
        tk.Label(audio_frame, text="启用声音", font=FONT_BODY,
                 bg=BG_PANEL, fg=WHITE).pack(side='left')
        self.sound_enabled_var = tk.BooleanVar(value=self.settings["sound_enabled"])
        self._create_toggle(audio_frame, self.sound_enabled_var, self._on_change)

        # 声音类型
        tk.Label(settings_container, text="环境音类型", font=FONT_BODY,
                 bg=BG_PANEL, fg=WHITE).pack(anchor='w', pady=(6, 2))
        self.sound_type_var = tk.StringVar(value=self.settings["sound_type"])
        sound_menu = tk.OptionMenu(settings_container, self.sound_type_var,
                                   *SOUND_OPTIONS, command=lambda _: self._on_change())
        sound_menu.configure(font=FONT_BODY, bg=BG_CARD, fg=WHITE,
                             activebackground=BG_HOVER, activeforeground=GREEN,
                             relief='flat', bd=2, highlightthickness=0)
        sound_menu.pack(fill='x')

        # 音量
        self.volume_var = tk.DoubleVar(value=self.settings["volume"])
        self._create_slider(settings_container, "音量",
                            self.volume_var, 0.0, 1.0, self._on_change, is_float=True)

        self._separator()

        # --- 通知设置 ---
        tk.Label(settings_container, text="🔔 通知设置", font=FONT_HEADING,
                 bg=BG_PANEL, fg=GOLD).pack(anchor='w', pady=(8, 4))

        notif_frame = tk.Frame(settings_container, bg=BG_PANEL)
        notif_frame.pack(fill='x', pady=2)
        tk.Label(notif_frame, text="桌面通知", font=FONT_BODY,
                 bg=BG_PANEL, fg=WHITE).pack(side='left')
        self.notif_var = tk.BooleanVar(value=self.settings["notifications_enabled"])
        self._create_toggle(notif_frame, self.notif_var, self._on_change)

        auto_break_frame = tk.Frame(settings_container, bg=BG_PANEL)
        auto_break_frame.pack(fill='x', pady=2)
        tk.Label(auto_break_frame, text="自动开始休息", font=FONT_BODY,
                 bg=BG_PANEL, fg=WHITE).pack(side='left')
        self.auto_break_var = tk.BooleanVar(value=self.settings["auto_start_break"])
        self._create_toggle(auto_break_frame, self.auto_break_var, self._on_change)

        self._separator()

        # 保存按钮
        save_btn = tk.Button(settings_container, text="💾 保存设置",
                             command=self._save_settings,
                             font=FONT_BODY, bg=BG_CARD, fg=CYAN,
                             activebackground=BG_HOVER, activeforeground=glow_color(CYAN),
                             relief='flat', bd=0, padx=10, pady=8,
                             cursor='hand2')
        save_btn.pack(fill='x', pady=12)

        # 保存状态提示
        self.save_status = tk.Label(settings_container, text="",
                                    font=FONT_SMALL, bg=BG_PANEL, fg=GREEN)
        self.save_status.pack()

    def _separator(self):
        sep = tk.Frame(self, bg=DIM, height=1)
        sep.pack(fill='x', padx=10, pady=4)

    def _create_slider(self, parent, label, var, from_val, to_val, callback, is_float=False):
        """创建带标签的滑块."""
        lbl_frame = tk.Frame(parent, bg=BG_PANEL)
        lbl_frame.pack(fill='x', pady=(6, 0))

        tk.Label(lbl_frame, text=label, font=FONT_BODY,
                 bg=BG_PANEL, fg=WHITE).pack(side='left')

        val_label = tk.Label(lbl_frame, text=str(var.get()),
                             font=FONT_BODY, bg=BG_PANEL, fg=CYAN, width=6)
        val_label.pack(side='right')

        scale = tk.Scale(parent, from_=from_val, to=to_val,
                         variable=var, orient='horizontal',
                         resolution=0.1 if is_float else 1,
                         bg=BG_PANEL, fg=CYAN,
                         troughcolor=BG_CARD,
                         activebackground=BG_HOVER,
                         highlightthickness=0, bd=0,
                         length=200, sliderlength=15,
                         command=lambda v: val_label.configure(
                             text=f"{float(v):.1f}" if is_float else str(int(float(v)))))
        scale.pack(fill='x')

    def _create_toggle(self, parent, var, callback):
        """创建开关按钮."""
        def toggle():
            var.set(not var.get())
            update_btn()
            callback()

        def update_btn():
            if var.get():
                btn.configure(text="● ON", fg=GREEN)
            else:
                btn.configure(text="○ OFF", fg=DIM)

        btn = tk.Button(parent, text="", command=toggle,
                        font=FONT_BODY, bg=BG_CARD,
                        activebackground=BG_HOVER,
                        relief='flat', bd=0, padx=8, pady=2,
                        cursor='hand2')
        btn.pack(side='right')
        update_btn()

    def _on_change(self, *args):
        """值变更标记."""
        self.save_status.configure(text="已修改，点击保存生效", fg=GOLD)

    def _save_settings(self):
        """保存设置到文件."""
        settings = {
            "focus_minutes": self.focus_var.get(),
            "short_break_minutes": self.short_break_var.get(),
            "long_break_minutes": self.long_break_var.get(),
            "long_break_interval": self.interval_var.get(),
            "volume": self.volume_var.get(),
            "sound_enabled": self.sound_enabled_var.get(),
            "sound_type": self.sound_type_var.get(),
            "notifications_enabled": self.notif_var.get(),
            "auto_start_break": self.auto_break_var.get(),
            "auto_start_focus": self.settings.get("auto_start_focus", False),
        }
        self.dm.save_settings(settings)
        self.settings = settings
        self.save_status.configure(text="✓ 设置已保存", fg=GREEN)

        if self._on_settings_changed:
            self._on_settings_changed(settings)

        # 2秒后清除状态
        self.after(2000, lambda: self.save_status.configure(text=""))

    def on_settings_changed(self, callback):
        self._on_settings_changed = callback

    def get_settings(self):
        """获取当前 UI 设置值（即使未保存）."""
        return {
            "focus_minutes": self.focus_var.get(),
            "short_break_minutes": self.short_break_var.get(),
            "long_break_minutes": self.long_break_var.get(),
            "long_break_interval": self.interval_var.get(),
            "volume": self.volume_var.get(),
            "sound_enabled": self.sound_enabled_var.get(),
            "sound_type": self.sound_type_var.get(),
            "notifications_enabled": self.notif_var.get(),
            "auto_start_break": self.auto_break_var.get(),
        }
