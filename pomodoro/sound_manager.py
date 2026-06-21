"""
声音管理器 - 白噪音生成和播放 + 系统通知
"""
import os
import struct
import wave
import math
import random
import threading
import tempfile
from pathlib import Path

# 尝试导入系统通知库
try:
    from plyer import notification as plyer_notification
    HAS_PLYER = True
except ImportError:
    HAS_PLYER = False

# Windows 原生通知备选
import subprocess


SOUNDS_DIR = Path(__file__).parent / "assets" / "sounds"


class SoundGenerator:
    """程序化生成白噪音/环境音."""

    SAMPLE_RATE = 22050
    DURATION = 10  # 生成 10 秒循环音频

    @classmethod
    def generate_rain(cls, filename):
        """生成雨声."""
        samples = []
        for i in range(cls.SAMPLE_RATE * cls.DURATION):
            # 多频率噪声叠加模拟雨滴
            val = (random.random() * 0.3 +
                   random.random() * 0.3 * (0.5 + 0.5 * math.sin(i * 0.0001)) +
                   random.random() * 0.2 * (0.5 + 0.5 * math.sin(i * 0.0003)))
            # 随机大雨滴
            if random.random() < 0.0005:
                val += random.random() * 0.5
            samples.append(min(1.0, max(-1.0, val * 1.5)))

        cls._write_wav(filename, samples)

    @classmethod
    def generate_waves(cls, filename):
        """生成海浪声."""
        samples = []
        for i in range(cls.SAMPLE_RATE * cls.DURATION):
            t = i / cls.SAMPLE_RATE
            # 基础海浪节律
            wave_phase = math.sin(t * 0.3) * 0.5 + 0.5
            wave = (math.sin(t * 2.0) * 0.3 +
                    math.sin(t * 3.5) * 0.2 +
                    math.sin(t * 5.7) * 0.15)
            # 浪涌包络
            surge = math.sin(t * 0.08) * 0.5 + 0.5
            val = wave * surge * wave_phase + random.random() * 0.1
            samples.append(min(1.0, max(-1.0, val * 1.2)))

        cls._write_wav(filename, samples)

    @classmethod
    def generate_forest(cls, filename):
        """生成森林声（鸟鸣 + 风声）."""
        samples = []
        for i in range(cls.SAMPLE_RATE * cls.DURATION):
            t = i / cls.SAMPLE_RATE
            # 风声
            wind = (math.sin(t * 0.5 + math.sin(t * 0.1) * 2) * 0.2 +
                    random.random() * 0.15)
            # 间歇鸟鸣
            bird = 0
            if random.random() < 0.001:
                bird_freq = random.choice([800, 1200, 1600, 2000])
                bird_dur = random.randint(2000, 5000)
                bird_start = i
            if 'bird_start' in dir() and i - bird_start < 5000:
                progress = (i - bird_start) / 5000
                bird = math.sin(i * bird_freq / cls.SAMPLE_RATE * math.pi * 2) * (1 - progress) * 0.3

            val = wind + bird + random.random() * 0.05
            samples.append(min(1.0, max(-1.0, val * 1.0)))

        cls._write_wav(filename, samples)

    @classmethod
    def generate_white_noise(cls, filename):
        """生成白噪音."""
        samples = []
        for i in range(cls.SAMPLE_RATE * cls.DURATION):
            val = random.random() * 0.6 - 0.3
            samples.append(val)

        cls._write_wav(filename, samples)

    @classmethod
    def _write_wav(cls, filename, samples):
        """写入 WAV 文件."""
        SOUNDS_DIR.mkdir(parents=True, exist_ok=True)
        filepath = SOUNDS_DIR / filename
        with wave.open(str(filepath), 'w') as wav:
            wav.setnchannels(1)  # 单声道
            wav.setsampwidth(2)  # 16-bit
            wav.setframerate(cls.SAMPLE_RATE)
            for sample in samples:
                wav.writeframes(struct.pack('<h', int(sample * 32767 * 0.8)))


class SoundManager:
    """管理白噪音播放."""

    def __init__(self):
        self.playing = False
        self.current_sound = None
        self.volume = 0.5
        self._player_thread = None
        self._ensure_sounds_exist()

    def _ensure_sounds_exist(self):
        """确保音频文件存在."""
        files = {
            "rain.wav": SoundGenerator.generate_rain,
            "waves.wav": SoundGenerator.generate_waves,
            "forest.wav": SoundGenerator.generate_forest,
            "white_noise.wav": SoundGenerator.generate_white_noise,
        }
        for filename, generator in files.items():
            if not (SOUNDS_DIR / filename).exists():
                generator(filename)

    def play(self, sound_type="海浪"):
        """播放指定类型的环境音."""
        sound_map = {
            "雨声": "rain.wav",
            "海浪": "waves.wav",
            "森林": "forest.wav",
            "白噪音": "white_noise.wav",
        }

        filename = sound_map.get(sound_type, "waves.wav")
        filepath = SOUNDS_DIR / filename

        if not filepath.exists():
            self._ensure_sounds_exist()

        self.stop()
        self.playing = True
        self.current_sound = sound_type
        self._player_thread = threading.Thread(
            target=self._play_loop, args=(filepath,), daemon=True)
        self._player_thread.start()

    def _play_loop(self, filepath):
        """循环播放音频."""
        try:
            import winsound
            while self.playing:
                winsound.PlaySound(str(filepath),
                                   winsound.SND_FILENAME | winsound.SND_ASYNC)
                # 等待播放完成或停止
                for _ in range(100):  # 10秒轮询
                    if not self.playing:
                        winsound.PlaySound(None, winsound.SND_ASYNC)
                        return
                    import time
                    time.sleep(0.1)
        except ImportError:
            # 跨平台备选
            pass

    def stop(self):
        """停止播放."""
        self.playing = False
        try:
            import winsound
            winsound.PlaySound(None, winsound.SND_ASYNC)
        except ImportError:
            pass

    def set_volume(self, vol):
        """设置音量 (0.0 ~ 1.0)."""
        self.volume = max(0.0, min(1.0, vol))

    def toggle(self, sound_type="海浪"):
        """切换播放/停止."""
        if self.playing:
            self.stop()
        else:
            self.play(sound_type)
        return self.playing


def send_notification(title, message, timeout=5):
    """发送桌面通知."""
    # 优先使用 plyer
    if HAS_PLYER:
        try:
            plyer_notification.notify(
                title=title,
                message=message,
                timeout=timeout,
                app_name="Pomodoro Timer",
            )
            return
        except Exception:
            pass

    # Windows toast 备选
    try:
        from win10toast import ToastNotifier
        toaster = ToastNotifier()
        toaster.show_toast(title, message, duration=timeout, threaded=True)
        return
    except ImportError:
        pass

    # 最终备选：PowerShell 弹窗
    try:
        ps_script = f'''
        Add-Type -AssemblyName System.Windows.Forms
        $notify = New-Object System.Windows.Forms.NotifyIcon
        $notify.Icon = [System.Drawing.SystemIcons]::Information
        $notify.Visible = $true
        $notify.ShowBalloonTip({timeout * 1000}, "{title}", "{message}", "Info")
        '''
        subprocess.Popen(['powershell', '-Command', ps_script],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass
