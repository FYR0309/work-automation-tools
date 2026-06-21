"""
任务列表面板
"""
import tkinter as tk
from tkinter import ttk, messagebox
from theme import *


class TaskPanel(tk.Frame):
    """左侧任务管理面板."""

    def __init__(self, parent, data_manager, **kwargs):
        super().__init__(parent, bg=BG_PANEL, width=LEFT_PANEL_WIDTH, **kwargs)
        self.pack_propagate(False)

        self.dm = data_manager
        self.tasks = []
        self.selected_task_id = None
        self._on_task_select = None
        self._on_task_complete = None

        self._create_widgets()
        self.refresh()

    def _create_widgets(self):
        # 标题
        header = tk.Frame(self, bg=BG_PANEL)
        header.pack(fill='x', padx=12, pady=(12, 8))
        tk.Label(header, text="📋 任务列表", font=FONT_HEADING,
                 bg=BG_PANEL, fg=CYAN).pack(side='left')
        self.task_count_label = tk.Label(header, text="", font=FONT_SMALL,
                                         bg=BG_PANEL, fg=GRAY)
        self.task_count_label.pack(side='right')

        # 分割线
        self._separator()

        # 任务列表 (Canvas + Frame 实现可滚动)
        list_container = tk.Frame(self, bg=BG_PANEL)
        list_container.pack(fill='both', expand=True, padx=8, pady=4)

        self.canvas = tk.Canvas(list_container, bg=BG_PANEL,
                                highlightthickness=0, width=260)
        scrollbar = ttk.Scrollbar(list_container, orient='vertical',
                                  command=self.canvas.yview)
        self.task_frame = tk.Frame(self.canvas, bg=BG_PANEL)

        self.task_frame.bind('<Configure>',
                             lambda e: self.canvas.configure(scrollregion=self.canvas.bbox('all')))
        self.canvas.create_window((0, 0), window=self.task_frame, anchor='nw',
                                  width=255)
        self.canvas.configure(yscrollcommand=scrollbar.set)

        # 鼠标滚轮
        def _on_mousewheel(event):
            self.canvas.yview_scroll(int(-1 * (event.delta / 120)), 'units')
        self.canvas.bind('<Enter>', lambda e: self.canvas.bind_all('<MouseWheel>', _on_mousewheel))
        self.canvas.bind('<Leave>', lambda e: self.canvas.unbind_all('<MouseWheel>'))

        self.canvas.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')

        # 底部分割线
        self._separator()

        # 添加任务区域
        add_frame = tk.Frame(self, bg=BG_PANEL)
        add_frame.pack(fill='x', padx=10, pady=8)

        self.task_entry = tk.Entry(add_frame, font=FONT_BODY,
                                   bg=BG_INPUT, fg=WHITE,
                                   insertbackground=CYAN,
                                   relief='flat', bd=4)
        self.task_entry.pack(fill='x', pady=(0, 6))
        self.task_entry.bind('<Return>', lambda e: self._add_task())
        self.task_entry.insert(0, '')

        # 占位文字
        self._placeholder_active = False
        self.task_entry.bind('<FocusIn>', self._on_entry_focus_in)
        self.task_entry.bind('<FocusOut>', self._on_entry_focus_out)
        self._set_placeholder()

        add_btn = tk.Button(add_frame, text="+ 新增任务",
                            command=self._add_task,
                            font=FONT_BODY, bg=BG_CARD, fg=CYAN,
                            activebackground=BG_HOVER, activeforeground=glow_color(CYAN),
                            relief='flat', bd=0, padx=10, pady=5,
                            cursor='hand2')
        add_btn.pack(fill='x')

    def _separator(self):
        """画一条霓虹分割线."""
        sep = tk.Frame(self, bg=DIM, height=1)
        sep.pack(fill='x', padx=10, pady=4)

    def _set_placeholder(self):
        self.task_entry.delete(0, 'end')
        self.task_entry.insert(0, '输入任务名称...')
        self.task_entry.configure(fg=GRAY)
        self._placeholder_active = True

    def _on_entry_focus_in(self, event):
        if self._placeholder_active:
            self.task_entry.delete(0, 'end')
            self.task_entry.configure(fg=WHITE)
            self._placeholder_active = False

    def _on_entry_focus_out(self, event):
        if self.task_entry.get().strip() == '':
            self._set_placeholder()

    def _add_task(self):
        name = self.task_entry.get().strip()
        if not name or self._placeholder_active:
            return
        task = self.dm.add_task(name)
        self.task_entry.delete(0, 'end')
        self._set_placeholder()
        self.refresh()

    def refresh(self):
        """刷新任务列表显示."""
        self.tasks = self.dm.load_tasks()

        # 清空
        for widget in self.task_frame.winfo_children():
            widget.destroy()

        incomplete = [t for t in self.tasks if not t.get("completed")]
        completed = [t for t in self.tasks if t.get("completed")]

        self.task_count_label.configure(
            text=f"{len(incomplete)} 待办 | {len(completed)} 完成")

        # 未完成任务
        for task in incomplete:
            self._create_task_item(task)

        # 已完成分隔
        if completed:
            sep_label = tk.Label(self.task_frame,
                                 text=f"── 已完成 ({len(completed)}) ──",
                                 font=FONT_SMALL, bg=BG_PANEL, fg=GRAY)
            sep_label.pack(fill='x', pady=(8, 2))

        for task in completed:
            self._create_task_item(task)

    def _create_task_item(self, task):
        """创建单个任务条目."""
        is_completed = task.get("completed", False)
        is_selected = task["id"] == self.selected_task_id
        pomo_count = task.get("pomodoros", 0)

        # 条目容器
        border_color = CYAN if is_selected else (DIM if not is_completed else GREEN)
        bg_color = BG_CARD if not is_selected else BG_HOVER
        if is_completed:
            bg_color = BG_CARD
            border_color = DIM

        item = tk.Frame(self.task_frame, bg=bg_color,
                        highlightbackground=border_color,
                        highlightthickness=1 if is_selected else 0,
                        cursor='hand2')
        item.pack(fill='x', padx=2, pady=2)

        # 复选框
        check_text = "✓" if is_completed else "○"
        check_color = GREEN if is_completed else GRAY
        check_btn = tk.Button(item, text=check_text,
                              font=("Consolas", 14),
                              bg=bg_color, fg=check_color,
                              activebackground=BG_HOVER, activeforeground=GREEN,
                              relief='flat', bd=0, padx=4,
                              cursor='hand2',
                              command=lambda: self._toggle_task(task["id"]))
        check_btn.pack(side='left', padx=(4, 0))

        # 任务信息
        info_frame = tk.Frame(item, bg=bg_color)
        info_frame.pack(side='left', fill='x', expand=True, padx=6, pady=4)

        name_color = GRAY if is_completed else WHITE
        name_font = FONT_BODY if not is_completed else (FONT_BODY[0], FONT_BODY[1], 'overstrike')
        tk.Label(info_frame, text=task["name"], font=name_font,
                 bg=bg_color, fg=name_color, anchor='w').pack(fill='x')

        # 番茄数徽章
        if pomo_count > 0:
            badge = tk.Label(info_frame,
                             text=f"🍅×{pomo_count}",
                             font=FONT_SMALL, bg=bg_color, fg=GOLD)
            badge.pack(side='left')

        # 删除按钮
        del_btn = tk.Button(item, text="×",
                            font=("Consolas", 12, "bold"),
                            bg=bg_color, fg=GRAY,
                            activebackground=BG_HOVER, activeforeground=MAGENTA,
                            relief='flat', bd=0, padx=6,
                            cursor='hand2',
                            command=lambda: self._delete_task(task["id"]))
        del_btn.pack(side='right')

        # 点击选中
        for widget in [item, info_frame] + list(info_frame.winfo_children()):
            widget.bind('<Button-1>', lambda e, tid=task["id"]: self._select_task(tid))
        item.bind('<Button-1>', lambda e, tid=task["id"]: self._select_task(tid))

        # 悬停效果
        if not is_selected:
            def on_enter(e, it=item, cb=check_btn, db=del_btn, inf=info_frame):
                if task["id"] != self.selected_task_id:
                    it.configure(bg=BG_HOVER)
                    cb.configure(bg=BG_HOVER)
                    db.configure(bg=BG_HOVER)
                    for w in inf.winfo_children():
                        try: w.configure(bg=BG_HOVER)
                        except: pass

            def on_leave(e, it=item, cb=check_btn, db=del_btn, inf=info_frame):
                if task["id"] != self.selected_task_id:
                    it.configure(bg=BG_CARD)
                    cb.configure(bg=BG_CARD)
                    db.configure(bg=BG_CARD)
                    for w in inf.winfo_children():
                        try: w.configure(bg=BG_CARD)
                        except: pass

            item.bind('<Enter>', on_enter)
            item.bind('<Leave>', on_leave)

    def _select_task(self, task_id):
        self.selected_task_id = task_id
        self.refresh()
        if self._on_task_select:
            task = next((t for t in self.tasks if t["id"] == task_id), None)
            self._on_task_select(task)

    def _toggle_task(self, task_id):
        task = next((t for t in self.tasks if t["id"] == task_id), None)
        if task:
            self.dm.update_task(task_id, completed=not task.get("completed", False))
            self.refresh()
            if self._on_task_complete:
                self._on_task_complete(task)

    def _delete_task(self, task_id):
        if messagebox.askyesno("删除任务", "确定删除这个任务吗？"):
            self.dm.delete_task(task_id)
            if self.selected_task_id == task_id:
                self.selected_task_id = None
            self.refresh()

    def on_task_select(self, callback):
        self._on_task_select = callback

    def on_task_complete(self, callback):
        self._on_task_complete = callback

    def get_selected_task(self):
        if self.selected_task_id:
            return next((t for t in self.tasks if t["id"] == self.selected_task_id), None)
        return None
