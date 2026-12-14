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

    @property
    def active(self):
        return self.process is not None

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

    def start(self, source_size, duration, quality, audio=False):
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
        self.audio_enabled = bool(audio)
        self.audio_error = None
        if self.audio_enabled:
            self.audio_path = self.path.with_suffix(".audio.wav")
            self.audio_stop.clear()
            self.audio_thread = threading.Thread(target=self._capture_system_audio, daemon=True)
            self.audio_thread.start()

    def elapsed(self):
        return max(0.0, time.monotonic() - self.started) if self.active else 0.0

    def write(self, surface):
        if not self.active:
            return False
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
            process.stdin.close()
            code = process.wait(timeout=40)
            if code:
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
