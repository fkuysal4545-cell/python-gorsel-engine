import ctypes
import ctypes.wintypes
import os
import subprocess
import threading
import time
import wave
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
        self.audio_enabled = False
        self.audio_thread = None
        self.audio_stop = threading.Event()
        self.audio_path = None
        self.audio_error = None
        self.capture_mode = "frames"
        self.aspect_mode = "cover"
        self.capture_region = None

    @property
    def active(self):
        return self.process is not None

    @staticmethod
    def client_area_for_pid(pid):
        if os.name != "nt" or not pid:
            return None
        user32 = ctypes.windll.user32
        try:
            user32.SetProcessDPIAware()
        except Exception:
            pass
        matches = []
        enum_callback_type = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

        @enum_callback_type
        def visit(hwnd, extra):
            if not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
                return True
            owner = ctypes.c_ulong()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
            if owner.value != int(pid):
                return True
            rect = ctypes.wintypes.RECT()
            if not user32.GetClientRect(hwnd, ctypes.byref(rect)):
                return True
            width = rect.right - rect.left
            height = rect.bottom - rect.top
            if width < 2 or height < 2:
                return True
            point = ctypes.wintypes.POINT(0, 0)
            if not user32.ClientToScreen(hwnd, ctypes.byref(point)):
                return True
            matches.append((width * height, (point.x, point.y, width, height)))
            return True

        user32.EnumWindows(visit, 0)
        return max(matches, key=lambda item: item[0])[1] if matches else None

    @staticmethod
    def screen_capture_command(region, output, size, ffmpeg=None, aspect_mode="cover"):
        ffmpeg = ffmpeg or imageio_ffmpeg.get_ffmpeg_exe()
        x, y, width, height = region
        if aspect_mode == "fit":
            vf = f"scale={size[0]}:{size[1]}:force_original_aspect_ratio=decrease,pad={size[0]}:{size[1]}:(ow-iw)/2:(oh-ih)/2:black,setsar=1"
        else:
            vf = f"scale={size[0]}:{size[1]}:force_original_aspect_ratio=increase,crop={size[0]}:{size[1]},setsar=1"
        return [ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
                "-f", "gdigrab", "-framerate", "60", "-draw_mouse", "0",
                "-offset_x", str(x), "-offset_y", str(y), "-video_size", f"{width}x{height}",
                "-i", "desktop", "-an", "-vf", vf, "-r", "60", "-fps_mode", "cfr",
                "-c:v", "libx264", "-preset", "ultrafast", "-tune", "zerolatency",
                "-pix_fmt", "yuv420p", "-crf", "16", "-movflags", "+faststart", str(output)]

    def _capture_system_audio(self):
        try:
            import numpy as np
            import soundcard as sc
            speaker = sc.default_speaker()
            if speaker is None:
                raise RuntimeError("Varsayılan ses çıkışı bulunamadı.")
            microphone = sc.get_microphone(speaker.name, include_loopback=True)
            with wave.open(str(self.audio_path), "wb") as wav:
                wav.setnchannels(2)
                wav.setsampwidth(2)
                wav.setframerate(48000)
                with microphone.recorder(samplerate=48000, channels=2) as recorder:
                    while not self.audio_stop.is_set():
                        samples = recorder.record(numframes=4800)
                        if samples is None or not len(samples):
                            continue
                        samples = np.asarray(samples, dtype=np.float32)
                        if samples.ndim == 1:
                            samples = np.column_stack((samples, samples))
                        if samples.shape[1] > 2:
                            samples = samples[:, :2]
                        pcm = (np.clip(samples, -1.0, 1.0) * 32767).astype("<i2")
                        wav.writeframesraw(pcm.tobytes())
        except Exception as exc:
            self.audio_error = str(exc)
            self.audio_stop.set()

    def _start_audio(self, audio):
        self.audio_enabled = bool(audio)
        self.audio_error = None
        self.audio_thread = None
        if self.audio_enabled:
            self.audio_path = self.path.with_suffix(".audio.wav")
            self.audio_stop.clear()
            self.audio_thread = threading.Thread(target=self._capture_system_audio, daemon=True)
            self.audio_thread.start()

    def _start_process(self, args):
        options = {"stdin": subprocess.PIPE, "stdout": subprocess.DEVNULL, "stderr": subprocess.PIPE}
        if os.name == "nt":
            options["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        self.process = subprocess.Popen(args, **options)
        self.started = time.monotonic()
        self.frames_written = 0
        self.error = None

    def start(self, source_size, duration, quality, audio=False):
        if self.active:
            raise RuntimeError("Kayıt zaten açık.")
        self.export_dir.mkdir(parents=True, exist_ok=True)
        self.duration = None if duration == "Manuel" else int(duration)
        self.size = source_size if quality == "Orijinal Boyut" else self.PRESETS[quality]
        self.path = self.export_dir / ("CleanStudio_" + time.strftime("%Y%m%d_%H%M%S") + ".mp4")
        self.capture_mode = "frames"
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        args = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
                "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{self.size[0]}x{self.size[1]}",
                "-r", "60", "-i", "-", "-an", "-c:v", "libx264", "-preset", "ultrafast",
                "-pix_fmt", "yuv420p", "-crf", "16", "-movflags", "+faststart", str(self.path)]
        self._start_process(args)
        self._start_audio(audio)

    def start_screen(self, duration, quality, audio=False, target_pid=None, aspect_mode="cover"):
        if os.name != "nt":
            raise OSError("Windows pencere yakalama yalnızca Windows üzerinde kullanılabilir.")
        if self.active:
            raise RuntimeError("Kayıt zaten açık.")
        user32 = ctypes.windll.user32
        try:
            user32.SetProcessDPIAware()
        except Exception:
            pass
        region = self.client_area_for_pid(target_pid)
        if target_pid and region is None:
            raise RuntimeError("Harici sahnenin görünür pencere alanı bulunamadı. Sahnenin penceresini açıp yeniden deneyin.")
        if region is None:
            x = user32.GetSystemMetrics(76)
            y = user32.GetSystemMetrics(77)
            width = user32.GetSystemMetrics(78)
            height = user32.GetSystemMetrics(79)
            region = (x, y, width, height)
        if region[2] < 1 or region[3] < 1:
            raise RuntimeError("Yakalanacak pencerenin iç alanı bulunamadı.")
        self.export_dir.mkdir(parents=True, exist_ok=True)
        self.duration = None if duration == "Manuel" else int(duration)
        requested = self.PRESETS.get(quality)
        self.size = requested or (region[2], region[3])
        self.aspect_mode = aspect_mode
        self.capture_region = region
        self.path = self.export_dir / ("CleanStudio_" + time.strftime("%Y%m%d_%H%M%S") + ".mp4")
        self.capture_mode = "screen"
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        args = self.screen_capture_command(region, self.path, self.size, ffmpeg, aspect_mode)
        self._start_process(args)
        self._start_audio(audio)

    def elapsed(self):
        return max(0.0, time.monotonic() - self.started) if self.active else 0.0

    def write(self, surface):
        if not self.active:
            return False
        if self.capture_mode == "screen":
            if self.process.poll() is not None:
                detail = self.process.stderr.read().decode("utf-8", "replace") if self.process.stderr else ""
                raise RuntimeError(detail or "FFmpeg pencere yakalama süreci beklenmedik şekilde kapandı.")
            if self.duration is not None and self.elapsed() >= self.duration:
                self.stop()
                return True
            return False
        if self.process.poll() is not None:
            detail = self.process.stderr.read().decode("utf-8", "replace") if self.process.stderr else ""
            raise RuntimeError(detail or "FFmpeg video kodlayıcısı kapandı.")
        frame = surface if surface.get_size() == self.size else pygame.transform.smoothscale(surface, self.size)
        payload = pygame.image.tostring(frame, "RGB")
        target_frames = max(1, int(self.elapsed() * 60))
        while self.frames_written < target_frames:
            self.process.stdin.write(payload)
            self.frames_written += 1
        if self.duration is not None and self.elapsed() >= self.duration:
            self.stop()
            return True
        return False

    def _finish_audio(self):
        if not self.audio_enabled:
            return
        self.audio_stop.set()
        if self.audio_thread:
            self.audio_thread.join(3)
        if self.audio_error or not self.audio_path or not self.audio_path.is_file() or self.audio_path.stat().st_size < 44:
            if self.audio_path and self.audio_path.exists():
                self.audio_path.unlink()
            return
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        muxed = self.path.with_name(self.path.stem + ".mux.mp4")
        args = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-i", str(self.path),
                "-i", str(self.audio_path), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
                "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(muxed)]
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
        result = subprocess.run(args, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, creationflags=flags)
        if result.returncode == 0 and muxed.is_file():
            os.replace(muxed, self.path)
        elif muxed.exists():
            muxed.unlink()
        self.audio_path.unlink(missing_ok=True)

    def stop(self):
        if not self.active:
            return self.path
        process, self.process = self.process, None
        try:
            if self.capture_mode == "screen":
                process.stdin.write(b"q\n")
                process.stdin.flush()
                process.stdin.close()
            else:
                process.stdin.close()
            try:
                code = process.wait(timeout=40)
            except subprocess.TimeoutExpired:
                process.terminate()
                code = process.wait(timeout=5)
            if code != 0:
                detail = process.stderr.read().decode("utf-8", "replace") if process.stderr else ""
                raise RuntimeError(detail or f"FFmpeg çıkış kodu {code}")
            self._finish_audio()
        except Exception as exc:
            self.error = str(exc)
            if process.poll() is None:
                process.kill()
            self.audio_stop.set()
            raise
        return self.path
