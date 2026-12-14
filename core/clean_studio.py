import os
import subprocess
import sys
import time
from pathlib import Path
import pygame
from core.drop_play import DropPlayEngine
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
        pygame.display.set_caption("V13.0 Clean Studio")
        self.screen = pygame.display.set_mode(SIZE, pygame.RESIZABLE | pygame.DOUBLEBUF)
        self.clock = pygame.time.Clock()
        self.content = pygame.Surface(SIZE)
        self.engine = DropPlayEngine(self.content)
        root = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent.parent
        self.recorder = VideoRecorder(root / "exports")
        self.duration, self.quality = "15 sn", "1080p 60FPS"
        self.bar, self.running = True, True
        self.font = make_font(18)
        self.small = make_font(13)
        self.bold = make_font(18, True)
        self.buttons = []
        self.notice, self.notice_until = "", 0.0

    def notify(self, message, seconds=4):
        self.notice, self.notice_until = message, time.monotonic() + seconds

    def load_file(self, path):
        try:
            self.engine.load(path)
            self.notify("Çalıştırılıyor: " + Path(path).name)
        except Exception as exc:
            self.notify("Dosya açılamadı: " + str(exc), 6)

    def choose_file(self):
        try:
            import tkinter as tk
            from tkinter import filedialog
            root = tk.Tk()
            root.withdraw()
            root.attributes("-topmost", True)
            path = filedialog.askopenfilename(filetypes=[("Python dosyaları", "*.py")])
            root.destroy()
            if path:
                self.load_file(path)
        except Exception as exc:
            self.notify("Dosya seçici açılamadı: " + str(exc), 5)

    def start_recording(self):
        try:
            duration = self.duration.replace(" sn", "")
            self.recorder.start(self.content.get_size(), duration, self.quality)
            self.notify("Kayıt başladı", 2)
        except Exception as exc:
            self.notify("Kayıt başlatılamadı: " + str(exc), 5)

    def stop_recording(self):
        try:
            path = self.recorder.stop()
            if path and path.is_file():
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
        return rect.right + 5

    def draw_bar(self):
        self.buttons = []
        pygame.draw.rect(self.screen, (14, 17, 22), (0, 0, self.screen.get_width(), 58))
        pygame.draw.line(self.screen, (42, 48, 57), (0, 57), (self.screen.get_width(), 57))
        self.screen.blit(self.bold.render("CLEAN STUDIO", True, WHITE), (12, 20))
        x = 144
        for item in self.DURATIONS:
            x = self.button(x, 60 if item != "Manuel" else 68, item, item == self.duration, ("duration", item))
        x += 5
        for item, width in zip(self.QUALITIES, (104, 82, 112)):
            x = self.button(x, width, item, item == self.quality, ("quality", item))
        x += 5
        x = self.button(x, 120, "■ KAYDI DURDUR" if self.recorder.active else "● KAYDI BAŞLAT",
                        self.recorder.active, ("stop" if self.recorder.active else "record",))
        self.button(x, 66, "DOSYA O", False, ("open",))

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
        elif value[0] == "record":
            self.start_recording()
        elif value[0] == "stop":
            self.stop_recording()
        elif value[0] == "open":
            self.choose_file()

    def event(self, event):
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.DROPFILE:
            self.load_file(event.file)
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
            else:
                self.engine.send_event(event)
        elif event.type == pygame.MOUSEBUTTONDOWN:
            handled = False
            if event.button == 1:
                for rect, action in self.buttons:
                    if rect.collidepoint(event.pos):
                        self.action(action)
                        handled = True
                        break
            if not handled:
                self.engine.send_event(event)
        elif event.type in (pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION, pygame.MOUSEWHEEL):
            self.engine.send_event(event)

    def run(self):
        while self.running:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
            for event in pygame.event.get():
                self.event(event)
            if not self.running:
                break
            try:
                self.engine.update(dt)
                native_size = self.engine.native_size
                if native_size and self.content.get_size() != native_size:
                    self.content = pygame.Surface(native_size)
                    self.engine.surface = self.content
                self.content.fill(BG)
                self.engine.draw(self.content)
            except Exception as exc:
                self.engine.close()
                self.notify("Çalıştırma hatası: " + str(exc), 6)
            target = self.content
            if target.get_size() != self.screen.get_size():
                target = pygame.transform.smoothscale(target, self.screen.get_size())
            self.screen.fill(BG)
            self.screen.blit(target, (0, 0))
            if self.bar:
                self.draw_bar()
            else:
                self.buttons = []
            self.draw_status()
            if self.engine.adapter is None:
                a = self.font.render("Çalıştırmak istediğiniz .py dosyasını buraya sürükleyip bırakın", True, (190, 197, 207))
                b = self.small.render("(veya O tuşuyla seçin)", True, MUTED)
                cy = self.screen.get_height() // 2
                self.screen.blit(a, a.get_rect(center=(self.screen.get_width() // 2, cy - 10)))
                self.screen.blit(b, b.get_rect(center=(self.screen.get_width() // 2, cy + 22)))
            if self.recorder.active:
                try:
                    finished = self.recorder.write(self.content)
                    if finished:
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
