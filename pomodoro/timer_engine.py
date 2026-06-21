"""
计时器核心引擎 - 倒计时逻辑 + 专注/休息状态机
"""
import time
import threading
from enum import Enum


class TimerState(Enum):
    IDLE = "idle"
    FOCUS = "focus"        # 专注中
    SHORT_BREAK = "short_break"    # 短休息
    LONG_BREAK = "long_break"      # 长休息
    PAUSED = "paused"      # 暂停中


class PomodoroEngine:
    """番茄钟计时引擎，状态机 + 倒计时."""

    def __init__(self):
        # 时间设置（秒）
        self.focus_seconds = 25 * 60
        self.short_break_seconds = 5 * 60
        self.long_break_seconds = 15 * 60
        self.long_break_interval = 4  # 每N个番茄后长休

        # 运行时状态
        self.state = TimerState.IDLE
        self.remaining_seconds = self.focus_seconds
        self.total_seconds = self.focus_seconds
        self.pomodoro_count = 0    # 当前轮次番茄计数
        self.total_pomodoros = 0   # 本会话总计

        # 内部
        self._thread = None
        self._running = False
        self._last_tick = 0
        self._on_tick = None       # callback(remaining_seconds)
        self._on_state_change = None  # callback(new_state)
        self._on_complete = None   # callback(state_before_complete)

    # ==================== Configuration ====================

    def configure(self, focus_min=25, short_break_min=5, long_break_min=15, long_interval=4):
        """配置时间参数."""
        self.focus_seconds = focus_min * 60
        self.short_break_seconds = short_break_min * 60
        self.long_break_seconds = long_break_min * 60
        self.long_break_interval = long_interval
        if self.state == TimerState.IDLE:
            self.remaining_seconds = self.focus_seconds
            self.total_seconds = self.focus_seconds

    # ==================== Callbacks ====================

    def on_tick(self, callback):
        """每秒回调 callback(remaining_seconds)."""
        self._on_tick = callback

    def on_state_change(self, callback):
        """状态变化回调 callback(new_state: TimerState)."""
        self._on_state_change = callback

    def on_complete(self, callback):
        """计时完成回调 callback(completed_state: TimerState)."""
        self._on_complete = callback

    # ==================== Controls ====================

    def start(self):
        """开始计时."""
        if self.state == TimerState.PAUSED:
            # 恢复
            self._set_state(
                TimerState.FOCUS if self._paused_state == TimerState.FOCUS
                else (TimerState.SHORT_BREAK if self._paused_state == TimerState.SHORT_BREAK
                      else TimerState.LONG_BREAK)
            )
        elif self.state == TimerState.IDLE:
            self.remaining_seconds = self.focus_seconds
            self.total_seconds = self.focus_seconds
            self._set_state(TimerState.FOCUS)
        elif self.state in (TimerState.FOCUS, TimerState.SHORT_BREAK, TimerState.LONG_BREAK):
            return  # 已经在运行
        self._start_thread()

    def pause(self):
        """暂停计时."""
        if self.state in (TimerState.FOCUS, TimerState.SHORT_BREAK, TimerState.LONG_BREAK):
            self._paused_state = self.state
            self._set_state(TimerState.PAUSED)
            self._running = False

    def skip(self):
        """跳过当前阶段."""
        self._running = False
        self._handle_completion()

    def reset(self):
        """重置到空闲状态."""
        self._running = False
        self.pomodoro_count = 0
        self.remaining_seconds = self.focus_seconds
        self.total_seconds = self.focus_seconds
        self._set_state(TimerState.IDLE)

    # ==================== Internal ====================

    def _set_state(self, new_state):
        old_state = self.state
        self.state = new_state
        if self._on_state_change and old_state != new_state:
            self._on_state_change(new_state)

    def _start_thread(self):
        self._running = True
        if self._thread is None or not self._thread.is_alive():
            self._thread = threading.Thread(target=self._run, daemon=True)
            self._thread.start()

    def _run(self):
        """计时循环（在后台线程中运行）."""
        self._last_tick = time.time()
        while self._running and self.remaining_seconds > 0:
            now = time.time()
            elapsed = now - self._last_tick
            self._last_tick = now

            if elapsed >= 1.0:
                decrement = int(elapsed)
                self.remaining_seconds = max(0, self.remaining_seconds - decrement)
                if self._on_tick:
                    self._on_tick(self.remaining_seconds)

            # 精确休眠
            time.sleep(0.1)

        if self._running and self.remaining_seconds <= 0:
            self._running = False
            self._handle_completion()

    def _handle_completion(self):
        """计时完成后的状态转换."""
        completed_state = self.state

        if completed_state == TimerState.FOCUS:
            # 番茄完成
            self.pomodoro_count += 1
            self.total_pomodoros += 1

            if self.pomodoro_count % self.long_break_interval == 0:
                # 长休
                self.remaining_seconds = self.long_break_seconds
                self.total_seconds = self.long_break_seconds
                self._set_state(TimerState.LONG_BREAK)
            else:
                # 短休
                self.remaining_seconds = self.short_break_seconds
                self.total_seconds = self.short_break_seconds
                self._set_state(TimerState.SHORT_BREAK)

        elif completed_state in (TimerState.SHORT_BREAK, TimerState.LONG_BREAK):
            # 休息结束，准备下一个番茄
            self.remaining_seconds = self.focus_seconds
            self.total_seconds = self.focus_seconds
            self._set_state(TimerState.IDLE)

        elif completed_state == TimerState.PAUSED:
            # 跳过时
            self.remaining_seconds = self.focus_seconds
            self.total_seconds = self.focus_seconds
            self._set_state(TimerState.IDLE)

        # 通知外部
        if self._on_complete:
            self._on_complete(completed_state)

    # ==================== Queries ====================

    def get_progress(self):
        """获取进度 0.0 ~ 1.0."""
        if self.total_seconds == 0:
            return 0.0
        return 1.0 - (self.remaining_seconds / self.total_seconds)

    def get_display_time(self):
        """获取 MM:SS 格式时间."""
        mins = self.remaining_seconds // 60
        secs = self.remaining_seconds % 60
        return f"{mins:02d}:{secs:02d}"

    def get_state_text(self):
        """获取当前状态中文描述."""
        texts = {
            TimerState.IDLE: "准备就绪",
            TimerState.FOCUS: "专注中...",
            TimerState.SHORT_BREAK: "短休息",
            TimerState.LONG_BREAK: "长休息",
            TimerState.PAUSED: "已暂停",
        }
        return texts.get(self.state, "")

    def is_running(self):
        return self.state in (TimerState.FOCUS, TimerState.SHORT_BREAK, TimerState.LONG_BREAK)
