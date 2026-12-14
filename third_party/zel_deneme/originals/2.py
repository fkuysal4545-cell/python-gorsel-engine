import pygame
import random
import threading
import asyncio
import time
import os
from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as MediaManager

with open(__file__, "r", encoding="utf-8") as f:
    code_lines = [line.rstrip() for line in f.readlines()]

W, H = 640, 560
SCENE_H = 380

pygame.init()
screen = pygame.display.set_mode((W, H))
pygame.display.set_caption("last_night_of_the_year.py")
clock = pygame.time.Clock()

font = pygame.font.SysFont("consolas", 13)
header_font = pygame.font.SysFont("consolas", 12, bold=True)
song_font = pygame.font.SysFont("consolas", 12, bold=True)

resim_yolu = os.path.join(os.path.dirname(__file__), "kar.jpg")
bg_surface = pygame.image.load(resim_yolu).convert()
bg_surface = pygame.transform.scale(bg_surface, (W, SCENE_H))

scanlines = pygame.Surface((W, SCENE_H), pygame.SRCALPHA)
for y in range(0, SCENE_H, 3):
    pygame.draw.line(scanlines, (0, 0, 0, 145), (0, y), (W, y), 1)

current_song = ""

async def fetch_media_info():
    sessions = await MediaManager.request_async()
    current_session = sessions.get_current_session()
    if current_session:
        info = await current_session.try_get_media_properties_async()
        playback = current_session.get_playback_info()
        if playback and playback.playback_status == 4:
            title = info.title or ""
            artist = info.artist or ""
            if artist and title:
                return f"{artist} - {title}"
            return title or artist
    return ""

def media_watcher():
    global current_song
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    while True:
        try:
            current_song = loop.run_until_complete(fetch_media_info())
        except Exception:
            current_song = ""
        time.sleep(2)

threading.Thread(target=media_watcher, daemon=True).start()

snowflakes = [
    [
        random.randint(0, W),
        random.randint(0, SCENE_H),
        random.uniform(0.8, 2.0),
        random.randint(1, 2),
        random.randint(70, 145)
    ]
    for _ in range(140)
]

panel_y = 350
panel_h = H - panel_y
code_panel = pygame.Surface((W - 20, panel_h - 10), pygame.SRCALPHA)
scroll_offset = 0.0
glitch_timer = 0
song_scroll = 0.0

scene_surf = pygame.Surface((W, SCENE_H))

running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    scene_surf.blit(bg_surface, (0, 0))

    snow_layer = pygame.Surface((W, SCENE_H), pygame.SRCALPHA)
    for flake in snowflakes:
        flake[1] += flake[2]
        flake[0] += random.uniform(-0.35, 0.35)
        if flake[1] > SCENE_H:
            flake[1] = 0
            flake[0] = random.randint(0, W)
        pygame.draw.rect(snow_layer, (185, 195, 210, flake[4]), (int(flake[0]), int(flake[1]), flake[3], flake[3]))
    scene_surf.blit(snow_layer, (0, 0))

    if glitch_timer <= 0 and random.random() < 0.03:
        glitch_timer = random.randint(3, 6)

    if glitch_timer > 0:
        glitch_timer -= 1

        rgb_shift = scene_surf.copy()
        rgb_shift.fill((255, 60, 60), special_flags=pygame.BLEND_MULT)
        scene_surf.blit(rgb_shift, (random.choice([-5, 5]), 0), special_flags=pygame.BLEND_ADD)

        for _ in range(random.randint(3, 6)):
            gy = random.randint(0, SCENE_H - 25)
            gh = random.randint(4, 20)
            offset = random.randint(-22, 22)
            slice_rect = pygame.Rect(0, gy, W, gh)
            slice_sub = scene_surf.subsurface(slice_rect).copy()
            scene_surf.blit(slice_sub, (offset, gy))

        for _ in range(random.randint(1, 2)):
            bar_y = random.randint(10, SCENE_H - 30)
            bar_h = random.randint(8, 18)
            vhs_bar = pygame.Surface((W, bar_h), pygame.SRCALPHA)
            vhs_bar.fill((225, 225, 235, random.randint(85, 145)))
            for ny in range(0, bar_h, 2):
                pygame.draw.line(vhs_bar, (40, 40, 50, 140), (0, ny), (W, ny), 1)
            scene_surf.blit(vhs_bar, (0, bar_y))

    scene_surf.blit(scanlines, (0, 0))

    if current_song:
        box_w = 270
        box_h = 26
        music_box = pygame.Surface((box_w, box_h), pygame.SRCALPHA)
        music_box.fill((14, 16, 24, 195))
        pygame.draw.rect(music_box, (110, 220, 140, 140), (0, 0, box_w, box_h), 1)

        note_surf = song_font.render("♪", True, (110, 220, 140))
        music_box.blit(note_surf, (8, 5))

        text_surf = song_font.render(current_song, True, (225, 232, 245))
        text_area = pygame.Surface((box_w - 28, box_h), pygame.SRCALPHA)

        if text_surf.get_width() > box_w - 32:
            song_scroll += 1.2
            if song_scroll > text_surf.get_width() + 40:
                song_scroll = 0
            text_area.blit(text_surf, (4 - int(song_scroll), 5))
            text_area.blit(text_surf, (4 - int(song_scroll) + text_surf.get_width() + 40, 5))
        else:
            song_scroll = 0
            text_area.blit(text_surf, (4, 5))

        music_box.blit(text_area, (22, 0))
        scene_surf.blit(music_box, (14, 14))

    screen.fill((12, 14, 20))
    screen.blit(scene_surf, (0, 0))

    code_panel.fill((18, 20, 28, 225))
    pygame.draw.circle(code_panel, (255, 95, 86), (16, 14), 5)
    pygame.draw.circle(code_panel, (255, 189, 46), (32, 14), 5)
    pygame.draw.circle(code_panel, (39, 201, 63), (48, 14), 5)

    fps = clock.get_fps()
    title_surf = header_font.render("last_night_of_the_year.py", True, (200, 205, 215))
    fps_surf = header_font.render(f"● running  {fps:.0f} fps", True, (110, 220, 140))
    code_panel.blit(title_surf, (68, 8))
    code_panel.blit(fps_surf, (code_panel.get_width() - 155, 8))

    scroll_offset += 6.0
    line_height = 18
    total_height = len(code_lines) * line_height

    if scroll_offset > total_height:
        scroll_offset = 0

    for i, line in enumerate(code_lines):
        y_pos = 32 + (i * line_height) - scroll_offset
        if y_pos < 25:
            y_pos += total_height

        if 25 <= y_pos <= panel_h:
            num_surf = font.render(f"{i+1:2d}", True, (90, 100, 120))
            code_panel.blit(num_surf, (12, y_pos))

            if "def " in line or "import " in line or "for " in line or "if " in line:
                text_color = (197, 134, 192)
            else:
                text_color = (180, 210, 240)

            code_surf = font.render(line, True, text_color)
            code_panel.blit(code_surf, (42, y_pos))

    screen.blit(code_panel, (10, panel_y))
    pygame.display.flip()
    clock.tick(24)

pygame.quit()
