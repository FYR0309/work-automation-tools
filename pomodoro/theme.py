"""
暗黑科技风主题配色和样式常量
Dark Sci-Fi Neon Theme for Pomodoro Timer
"""

# ==================== Core Palette ====================
BG_DARK = "#0a0a0f"          # 最深背景
BG_PANEL = "#12121a"         # 面板背景
BG_CARD = "#1a1a28"         # 卡片背景
BG_INPUT = "#0d0d18"        # 输入框背景
BG_HOVER = "#1e1e30"        # 悬停高亮

# Neon Colors
CYAN = "#00f0ff"            # 主霓虹青 - 计时器、进度
MAGENTA = "#ff00aa"         # 霓虹品红 - 强调、按钮
GOLD = "#ffd700"            # 霓虹金 - 完成、成就
GREEN = "#00ff88"           # 霓虹绿 - 休息中
ORANGE = "#ff8800"          # 霓虹橙 - 警告
PURPLE = "#aa55ff"          # 霓虹紫 - 统计
WHITE = "#e0e0e0"           # 主文字
GRAY = "#666680"            # 次要文字
DIM = "#3a3a4a"             # 分割线

# Glow variants (slightly transparent)
CYAN_GLOW = "#00f0ff44"
MAGENTA_GLOW = "#ff00aa44"
GOLD_GLOW = "#ffd70044"
GREEN_GLOW = "#00ff8844"

# Status colors
STATUS_FOCUS = CYAN
STATUS_BREAK = GREEN
STATUS_LONG_BREAK = PURPLE
STATUS_IDLE = GRAY

# ==================== Typography ====================
FONT_TITLE = ("Consolas", 18, "bold")
FONT_HEADING = ("Consolas", 14, "bold")
FONT_BODY = ("Consolas", 11)
FONT_SMALL = ("Consolas", 9)
FONT_TIMER = ("Consolas", 56, "bold")      # 大计时数字
FONT_TIMER_SMALL = ("Consolas", 20, "bold") # 毫秒/状态文字

# ==================== Dimensions ====================
WINDOW_WIDTH = 1200
WINDOW_HEIGHT = 750
WINDOW_MIN_WIDTH = 1000
WINDOW_MIN_HEIGHT = 650

LEFT_PANEL_WIDTH = 280
RIGHT_PANEL_WIDTH = 250
CENTER_PANEL_MIN = 500

TIMER_RADIUS = 180         # 环形计时器半径
TIMER_RING_WIDTH = 12      # 环宽度
TIMER_GLOW_WIDTH = 8       # 发光层宽度

# ==================== Timer Defaults ====================
DEFAULT_FOCUS_MIN = 25
DEFAULT_SHORT_BREAK_MIN = 5
DEFAULT_LONG_BREAK_MIN = 15
DEFAULT_LONG_BREAK_INTERVAL = 4  # 每4个番茄后长休

# ==================== Sound Settings ====================
DEFAULT_VOLUME = 0.5
SOUND_OPTIONS = ["雨声", "海浪", "森林", "白噪音"]

# ==================== Animation ====================
ANIMATION_INTERVAL = 50     # ms per frame
GLOW_PULSE_SPEED = 0.05    # 发光脉动速度

# ==================== Helper Functions ====================
def hex_to_rgb(hex_color):
    """Convert hex color to (r, g, b) tuple."""
    hex_color = hex_color.lstrip('#')
    return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))

def lerp_color(c1, c2, t):
    """Linear interpolation between two hex colors."""
    r1, g1, b1 = hex_to_rgb(c1)
    r2, g2, b2 = hex_to_rgb(c2)
    r = int(r1 + (r2 - r1) * t)
    g = int(g1 + (g2 - g1) * t)
    b = int(b1 + (b2 - b1) * t)
    return f'#{r:02x}{g:02x}{b:02x}'

def glow_color(base_color, intensity=1.0):
    """Create a glowing version by making color brighter."""
    r, g, b = hex_to_rgb(base_color)
    r = min(255, int(r + (255 - r) * 0.3 * intensity))
    g = min(255, int(g + (255 - g) * 0.3 * intensity))
    b = min(255, int(b + (255 - b) * 0.3 * intensity))
    return f'#{r:02x}{g:02x}{b:02x}'
