"""
数据管理层 - JSON 文件读写，任务/统计/设置的 CRUD
"""
import json
import os
from datetime import date, datetime, timedelta
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"
TASKS_FILE = DATA_DIR / "tasks.json"
STATS_FILE = DATA_DIR / "stats.json"
SETTINGS_FILE = DATA_DIR / "settings.json"


def _ensure_data_dir():
    """确保数据目录存在."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def _load_json(filepath, default):
    """加载 JSON 文件，不存在则返回默认值."""
    if filepath.exists():
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return default
    return default


def _save_json(filepath, data):
    """保存数据到 JSON 文件."""
    _ensure_data_dir()
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


# ==================== Task Operations ====================

def load_tasks():
    """加载所有任务."""
    return _load_json(TASKS_FILE, [])


def save_tasks(tasks):
    """保存所有任务."""
    _save_json(TASKS_FILE, tasks)


def add_task(name, description=""):
    """添加新任务."""
    tasks = load_tasks()
    task = {
        "id": _generate_id(tasks),
        "name": name,
        "description": description,
        "completed": False,
        "pomodoros": 0,       # 该任务完成的番茄数
        "created_at": datetime.now().isoformat(),
        "completed_at": None,
    }
    tasks.append(task)
    save_tasks(tasks)
    return task


def update_task(task_id, **kwargs):
    """更新任务字段."""
    tasks = load_tasks()
    for task in tasks:
        if task["id"] == task_id:
            task.update(kwargs)
            if kwargs.get("completed") and not task.get("completed_at"):
                task["completed_at"] = datetime.now().isoformat()
            save_tasks(tasks)
            return task
    return None


def delete_task(task_id):
    """删除任务."""
    tasks = load_tasks()
    tasks = [t for t in tasks if t["id"] != task_id]
    save_tasks(tasks)


def increment_pomodoro(task_id):
    """任务完成一个番茄，+1."""
    tasks = load_tasks()
    for task in tasks:
        if task["id"] == task_id:
            task["pomodoros"] = task.get("pomodoros", 0) + 1
            save_tasks(tasks)
            return task
    return None


def _generate_id(tasks):
    """生成新任务 ID."""
    if not tasks:
        return 1
    return max(t.get("id", 0) for t in tasks) + 1


# ==================== Statistics Operations ====================

def load_stats():
    """加载统计数据."""
    default = {
        "daily": {},        # {"2026-06-14": {"pomodoros": 8, "focus_minutes": 200}}
        "records": [],      # [{date, task_id, task_name, duration_min, completed_at}]
    }
    return _load_json(STATS_FILE, default)


def save_stats(stats):
    """保存统计数据."""
    _save_json(STATS_FILE, stats)


def record_pomodoro(task_id=None, task_name=None, duration_min=25):
    """记录一个完成的番茄."""
    stats = load_stats()
    today = date.today().isoformat()

    # 更新每日统计
    if today not in stats["daily"]:
        stats["daily"][today] = {"pomodoros": 0, "focus_minutes": 0}
    stats["daily"][today]["pomodoros"] += 1
    stats["daily"][today]["focus_minutes"] += duration_min

    # 添加记录
    stats["records"].append({
        "date": today,
        "task_id": task_id,
        "task_name": task_name or "未指定任务",
        "duration_min": duration_min,
        "completed_at": datetime.now().isoformat(),
    })

    save_stats(stats)


def get_today_stats():
    """获取今日统计."""
    stats = load_stats()
    today = date.today().isoformat()
    daily = stats["daily"].get(today, {"pomodoros": 0, "focus_minutes": 0})
    return daily


def get_week_stats():
    """获取最近 7 天统计."""
    stats = load_stats()
    result = []
    for i in range(6, -1, -1):
        day = (date.today() - timedelta(days=i)).isoformat()
        daily = stats["daily"].get(day, {"pomodoros": 0, "focus_minutes": 0})
        result.append({"date": day, **daily})
    return result


def get_month_stats():
    """获取本月统计."""
    stats = load_stats()
    today = date.today()
    month_prefix = today.strftime("%Y-%m")
    total_pomodoros = 0
    total_minutes = 0
    for day_str, daily in stats["daily"].items():
        if day_str.startswith(month_prefix):
            total_pomodoros += daily.get("pomodoros", 0)
            total_minutes += daily.get("focus_minutes", 0)
    return {"pomodoros": total_pomodoros, "focus_minutes": total_minutes}


def get_total_stats():
    """获取总计统计."""
    stats = load_stats()
    total_pomodoros = sum(d.get("pomodoros", 0) for d in stats["daily"].values())
    total_minutes = sum(d.get("focus_minutes", 0) for d in stats["daily"].values())
    return {"pomodoros": total_pomodoros, "focus_minutes": total_minutes}


# ==================== Settings Operations ====================

DEFAULT_SETTINGS = {
    "focus_minutes": 25,
    "short_break_minutes": 5,
    "long_break_minutes": 15,
    "long_break_interval": 4,
    "volume": 0.5,
    "sound_enabled": True,
    "sound_type": "海浪",
    "notifications_enabled": True,
    "auto_start_break": True,
    "auto_start_focus": False,
}


def load_settings():
    """加载设置，缺失项用默认值补全."""
    settings = _load_json(SETTINGS_FILE, {})
    # Merge with defaults
    merged = {**DEFAULT_SETTINGS, **settings}
    return merged


def save_settings(settings):
    """保存设置."""
    _save_json(SETTINGS_FILE, settings)


def update_setting(key, value):
    """更新单个设置项."""
    settings = load_settings()
    settings[key] = value
    save_settings(settings)
    return settings
