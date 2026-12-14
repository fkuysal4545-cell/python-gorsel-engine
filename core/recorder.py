import os
import subprocess
import time
from pathlib import Path
import imageio_ffmpeg
import pygame


class VideoRecorder:
    PRESETS = {"1080p 60FPS": (1920, 1080), "2K 60FPS": (2560, 1440), "Orijinal Boyut": None}

    def __init__(self, export_dir):
        self.export_dir = Path(export_dir)
        self.process = None
        self.path = None
        self.started = 0.0
        self.duration = 15
        self.size = (1920, 1080)
        self.error = None

    @property
    def active(self):
        return self.process is not None

    def start(self, source_size, duration, quality):
        if self.active:
            raise RuntimeError("Kayıt zaten açık.")
        self.export_dir.mkdir(parents=True, exist_ok=True)
        self.duration = None if duration == "Manuel" else int(duration)
        self.size = source_size if quality == "Orijinal Boyut" else self.PRESETS[quality]
        self.path = self.export_dir / ("CleanStudio_" + time.strftime("%Y%m%d_%H%M%S") + ".mp4")
        args = [imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-y",
                "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{self.size[0]}x{self.size[1]}",
                "-r", "60", "-i", "-", "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                "-crf", "16", "-movflags", "+faststart", str(self.path)]
        options = {"stdin": subprocess.PIPE, "stdout": subprocess.DEVNULL, "stderr": subprocess.PIPE}
        if os.name == "nt":
            options["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        self.process = subprocess.Popen(args, **options)
        self.started = time.monotonic()
        self.frames_written = 0
        self.error = None

    def elapsed(self):
        return max(0.0, time.monotonic() - self.started) if self.active else 0.0

    def write(self, surface):
        if not self.active:
            return False
        frame = surface if surface.get_size() == self.size else pygame.transform.smoothscale(surface, self.size)
        payload = pygame.image.tostring(frame, "RGB")
        target_frames = max(1, int(self.elapsed() * 60))
        while getattr(self, "frames_written", 0) < target_frames:
            self.process.stdin.write(payload)
            self.frames_written = getattr(self, "frames_written", 0) + 1
        if self.duration is not None and self.elapsed() >= self.duration:
            self.stop()
            return True
        return False

    def stop(self):
        if not self.active:
            return self.path
        process, self.process = self.process, None
        try:
            process.stdin.close()
            code = process.wait(timeout=40)
            if code:
                detail = process.stderr.read().decode("utf-8", "replace") if process.stderr else ""
                raise RuntimeError(detail or f"FFmpeg çıkış kodu {code}")
        except Exception as exc:
            self.error = str(exc)
            if process.poll() is None:
                process.kill()
            raise
        return self.path
