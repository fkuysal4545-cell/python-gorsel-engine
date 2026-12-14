import os
import subprocess
import sys
import time
from pathlib import Path
import pygame
from core.drop_play import DropPlayEngine, IMAGE_EXTENSIONS
from core.recorder import VideoRecorder

SIZE = (1280, 720)
FPS = 60
BG = (8, 9, 12)
WHITE = (220, 225, 233)
MUTED = (125, 134, 148)
RED = (239, 69, 77)


def make_font(size, bold=False):
    path = "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf"
    if os.path.isfile(path):
        return pygame.font.Font(path, size)
    return pygame.font.SysFont("segoeui", size, bold=bold)


class CleanStudio:
    DURATIONS = ("10 sn", "15 sn", "30 sn", "60 sn", "Manuel")
    QUALITIES = ("1080p 60FPS", "2K 60FPS", "Orijinal Boyut")

    def __init__(self):
        pygame.init()
        pygame.display.set_caption("V14.0 Clean Studio")
        self.screen = pygame.display.set_mode(SIZE, pygame.RESIZABLE | pygame.DOUBLEBUF)
        self.clock = pygame.time.Clock()
        self.content = pygame.Surface(SIZE)
        self.engine = DropPlayEngine(self.content)
        root = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent.parent
        self.recorder = VideoRecorder(root / "exports")
        self.duration, self.quality = "15 sn", "1080p 60FPS"
        self.aspect_mode = "cover"
        self.force_wide = False
        self.audio_enabled = True
        self.bar, self.running = True, True
        self.font = make_font(18)
        self.small = make_font(12)
        self.bold = make_font(17, True)
        self.buttons = []
        self.notice, self.notice_until = "", 0.0
        self.pending_image_path = None
        self.pending_preview = None

    def notify(self, message, seconds=4):
        self.notice, self.notice_until = message, time.monotonic() + seconds

    def load_file(self, path):
        try:
            self.engine.load(path, self.pending_image_path, force_wide=self.force_wide)
            self.pending_preview = None
            suffix = " · görsel bağlı" if self.pending_image_path else ""
            self.notify("Bağımsız süreç başlatıldı: " + Path(path).name + suffix)
        except Exception as exc:
            self.notify("Dosya açılamadı: " + str(exc), 6)

    def choose_file(self):
        try:
            import tkinter as tk
            from tkinter import filedialog
            root = tk.Tk()
            root.withdraw()
            root.attributes("-topmost", True)
            path = filedialog.askopenfilename(filetypes=[("Python ve Batch dosyaları", "*.py *.bat"), ("Python dosyaları", "*.py"), ("Batch dosyaları", "*.bat")])
            root.destroy()
            if path:
                self.load_file(path)
        except Exception as exc:
            self.notify("Dosya seçici açılamadı: " + str(exc), 5)

    def choose_folder(self):
        try:
            import tkinter as tk
            from tkinter import filedialog
            root = tk.Tk()
            root.withdraw()
            root.attributes("-topmost", True)
            folder = filedialog.askdirectory()
            root.destroy()
            if not folder:
                return
            base = Path(folder)
            excluded = {".git", ".venv", "venv", "__pycache__", "build", "dist", "node_modules"}
            candidates = [p for ext in ("*.py", "*.bat") for p in base.rglob(ext) if not any(part in excluded or part.startswith(".") for part in p.relative_to(base).parts[:-1])]
            if not candidates:
                self.notify("Bu klasörde Python veya BAT dosyası bulunamadı.")
                return
            priorities = ("main.py", "run.py", "app.py", "start.bat", "run.bat")
            chosen = next((min((p for p in candidates if p.name.lower() == name), key=lambda p: len(p.parts), default=None) for name in priorities if any(p.name.lower() == name for p in candidates)), None)
            if chosen is None:
                chosen = max(candidates, key=lambda p: p.stat().st_size)
            self.load_file(chosen)
        except Exception as exc:
            self.notify("Klasör açılamadı: " + str(exc), 6)

    def bind_image(self, path):
        try:
            image_path = Path(path).expanduser().resolve()
            if image_path.suffix.lower() not in IMAGE_EXTENSIONS or not image_path.is_file():
                raise ValueError("JPG, PNG veya WEBP görsel seçin.")
            self.pending_image_path = str(image_path)
            self.pending_preview = pygame.image.load(str(image_path)).copy()
            if self.engine.path:
                self.engine.bind_image(image_path, force_wide=self.force_wide)
                self.pending_preview = None
                self.notify("Görsel bağlandı, bağımsız süreç yeniden başlatıldı: " + image_path.name)
            else:
                self.notify("Görsel hazır · şimdi .py veya .bat dosyasını bırakın: " + image_path.name)
        except Exception as exc:
            self.notify("Görsel bağlanamadı: " + str(exc), 6)

    def choose_image(self):
        try:
            import tkinter as tk
            from tkinter import filedialog
            root = tk.Tk()
            root.withdraw()
            root.attributes("-topmost", True)
            path = filedialog.askopenfilename(filetypes=[("Görseller", "*.jpg *.jpeg *.png *.webp")])
            root.destroy()
            if path:
                self.bind_image(path)
        except Exception as exc:
            self.notify("Görsel seçici açılamadı: " + str(exc), 5)

    def start_recording(self):
        try:
            target_pid = self.engine.adapter.process.pid if self.engine.adapter and self.engine.adapter.alive else None
            self.bar = False
            self.buttons = []
            pygame.display.flip()
            pygame.event.pump()
            self.recorder.start_screen(self.duration.replace(" sn", ""), self.quality, audio=self.audio_enabled,
                                       target_pid=target_pid, aspect_mode=self.aspect_mode)
            self.notify("Saf pencere görüntüsü kaydediliyor · 60 FPS hedefi", 4)
        except Exception as exc:
            self.bar = True
            self.notify("Ekran kaydı başlatılamadı: " + str(exc), 6)

    def stop_recording(self):
        try:
            path = self.recorder.stop()
            self.bar = True
            if path and path.is_file():
                if self.audio_enabled and self.recorder.audio_error:
                    self.notify("Video kaydedildi, sistem sesi alınamadı.", 6)
                else:
                    self.notify("Video kaydedildi: " + path.name, 5)
                if os.name == "nt":
                    os.startfile(str(path.parent))
                elif sys.platform == "darwin":
                    subprocess.Popen(["open", str(path.parent)])
                else:
                    subprocess.Popen(["xdg-open", str(path.parent)])
        except Exception as exc:
            self.notify("Kayıt hatası: " + str(exc), 6)

    def button(self, x, width, label, active, action):
        rect = pygame.Rect(x, 12, width, 34)
        pygame.draw.rect(self.screen, (38, 58, 70) if active else (24, 29, 36), rect, border_radius=7)
        pygame.draw.rect(self.screen, (69, 103, 120), rect, 1, border_radius=7)
        text = self.small.render(label, True, WHITE if active else (178, 186, 196))
        self.screen.blit(text, text.get_rect(center=rect.center))
        self.buttons.append((rect, action))
        return rect.right + 3

    def draw_bar(self):
        self.buttons = []
        pygame.draw.rect(self.screen, (14, 17, 22), (0, 0, self.screen.get_width(), 58))
        pygame.draw.line(self.screen, (42, 48, 57), (0, 57), (self.screen.get_width(), 57))
        self.screen.blit(self.bold.render("CLEAN", True, WHITE), (9, 21))
        x = 68
        for item in self.DURATIONS:
            x = self.button(x, 48 if item != "Manuel" else 56, item, item == self.duration, ("duration", item))
        x += 3
        for item, width in zip(self.QUALITIES, (86, 58, 91)):
            x = self.button(x, width, item, item == self.quality, ("quality", item))
        x += 3
        x = self.button(x, 105, "16:9 COVER", self.aspect_mode == "cover", ("aspect", "cover"))
        x = self.button(x, 88, "ORANI KORU", self.aspect_mode == "fit", ("aspect", "fit"))
        x = self.button(x, 100, "ZORLA 16:9", self.force_wide, ("force_wide",))
        x = self.button(x, 96, "■ DURDUR" if self.recorder.active else "● KAYIT", self.recorder.active,
                        ("stop" if self.recorder.active else "record",))
        x = self.button(x, 49, "DOSYA", False, ("open",))
        x = self.button(x, 59, "KLASÖR", False, ("folder",))
        x = self.button(x, 75, "GÖRSEL BAĞLA", False, ("image",))
        self.button(x, 89, "SES: " + ("AÇIK" if self.audio_enabled else "KAPALI"), self.audio_enabled, ("audio",))

    def draw_status(self):
        if self.recorder.active:
            elapsed = self.recorder.elapsed()
            duration = "--:--" if self.recorder.duration is None else f"00:{self.recorder.duration:02d}"
            current = time.strftime("%M:%S", time.gmtime(elapsed))
            label = f"● KAYDEDİLİYOR ({current} / {duration})"
            text = self.font.render(label, True, RED)
            self.screen.blit(text, (self.screen.get_width() - text.get_width() - 18, 72))
        if self.notice and time.monotonic() < self.notice_until:
            text = self.small.render(self.notice, True, (124, 190, 212))
            self.screen.blit(text, (14, self.screen.get_height() - 26))

    def action(self, value):
        if value[0] == "duration":
            self.duration = value[1]
        elif value[0] == "quality":
            self.quality = value[1]
        elif value[0] == "aspect":
            self.aspect_mode = value[1]
        elif value[0] == "force_wide":
            self.force_wide = not self.force_wide
            if self.engine.path:
                self.load_file(self.engine.path)
        elif value[0] == "record":
            self.start_recording()
        elif value[0] == "stop":
            self.stop_recording()
        elif value[0] == "open":
            self.choose_file()
        elif value[0] == "folder":
            self.choose_folder()
        elif value[0] == "image":
            self.choose_image()
        elif value[0] == "audio":
            self.audio_enabled = not self.audio_enabled

    def event(self, event):
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.DROPFILE:
            path = Path(event.file)
            if path.suffix.lower() in (".py", ".bat"):
                self.load_file(path)
            elif path.suffix.lower() in IMAGE_EXTENSIONS:
                self.bind_image(path)
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_TAB:
                self.bar = not self.bar
            elif event.key == pygame.K_o:
                self.choose_file()
            elif event.key == pygame.K_F10:
                self.stop_recording() if self.recorder.active else self.start_recording()
            elif event.key == pygame.K_ESCAPE:
                if self.recorder.active:
                    self.stop_recording()
                else:
                    self.running = False
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                for rect, action in self.buttons:
                    if rect.collidepoint(event.pos):
                        self.action(action)
                        break

    def run(self):
        while self.running:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
            for event in pygame.event.get():
                self.event(event)
            if not self.running:
                break
            self.engine.update(dt)
            self.screen.fill(BG)
            if self.engine.adapter is None and self.pending_preview is not None:
                preview = self.pending_preview
                scale = min(self.screen.get_width() / preview.get_width(), self.screen.get_height() / preview.get_height(), 1.0)
                preview_size = (max(1, int(preview.get_width() * scale)), max(1, int(preview.get_height() * scale)))
                fitted = pygame.transform.smoothscale(preview, preview_size)
                self.screen.blit(fitted, fitted.get_rect(center=(self.screen.get_width() // 2, self.screen.get_height() // 2)))
            elif self.engine.adapter is None:
                a = self.font.render(".py veya .bat dosyasını sürükleyip bırakın", True, (190, 197, 207))
                b = self.small.render("Dosya kendi klasöründe, bağımsız penceresinde çalışır · O: seç", True, MUTED)
                cy = self.screen.get_height() // 2
                self.screen.blit(a, a.get_rect(center=(self.screen.get_width() // 2, cy - 10)))
                self.screen.blit(b, b.get_rect(center=(self.screen.get_width() // 2, cy + 22)))
            if self.bar:
                self.draw_bar()
            else:
                self.buttons = []
            self.draw_status()
            if self.recorder.active:
                try:
                    if self.recorder.write(self.content):
                        self.stop_recording()
                except Exception as exc:
                    self.notify("Kayıt durdu: " + str(exc), 6)
                    try:
                        self.recorder.stop()
                    except Exception:
                        pass
            pygame.display.flip()
        if self.recorder.active:
            self.stop_recording()
        self.engine.close()
        pygame.quit()
