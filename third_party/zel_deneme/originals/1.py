import pygame
import random
import numpy as np
import os

with open(__file__, "r", encoding="utf-8") as f:
    code_lines = [line.rstrip() for line in f.readlines()]

W, H = 720, 600
SCENE_H = 420

pygame.init()
screen = pygame.display.set_mode((W, H))
pygame.display.set_caption("ascii_kale.py")
clock = pygame.time.Clock()

font = pygame.font.SysFont("consolas", 13)
header_font = pygame.font.SysFont("consolas", 12, bold=True)
ascii_font = pygame.font.SysFont("consolas", 6, bold=True)

CELL_W, CELL_H = 3, 4
COLS = W // CELL_W
ROWS = SCENE_H // CELL_H

ASCII_CHARS = " .:-=+*#%@"

resim_yolu = os.path.join(os.path.dirname(__file__), "kar.jpg")
raw_bg = pygame.image.load(resim_yolu).convert()
small_bg = pygame.transform.smoothscale(raw_bg, (COLS, ROWS))

char_cache = {}
for ch in ASCII_CHARS:
    char_cache[ch] = ascii_font.render(ch, True, (255, 255, 255))

ascii_canvas = pygame.Surface((W, SCENE_H))
ascii_canvas.fill((0, 0, 0))

for r in range(ROWS):
    for c in range(COLS):
        col = small_bg.get_at((c, r))
        rgb = np.array([col.r, col.g, col.b], dtype=np.float32)

        if np.max(rgb) > 12:
            rgb = 255.0 * ((rgb / 255.0) ** 0.48)
        rgb = np.clip(rgb * 1.25, 0, 255)

        lum = 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]
        if lum < 15:
            continue

        idx = min(len(ASCII_CHARS) - 1, int((lum / 255.0) * len(ASCII_CHARS)))
        ch = ASCII_CHARS[idx]

        glyph = char_cache[ch].copy()
        glyph.fill((int(rgb[0]), int(rgb[1]), int(rgb[2])), special_flags=pygame.BLEND_MULT)
        ascii_canvas.blit(glyph, (c * CELL_W, r * CELL_H))

snowflakes = [
    [
        random.randint(0, W),
        random.randint(0, SCENE_H),
        random.uniform(0.9, 2.2),
        random.randint(1, 2),
        random.randint(90, 175)
    ]
    for _ in range(150)
]

panel_y = 390
panel_h = H - panel_y
code_panel = pygame.Surface((W - 20, panel_h - 10), pygame.SRCALPHA)
scroll_offset = 0.0
glitch_timer = 0

scene_surf = pygame.Surface((W, SCENE_H))

running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    scene_surf.blit(ascii_canvas, (0, 0))

    snow_layer = pygame.Surface((W, SCENE_H), pygame.SRCALPHA)
    for flake in snowflakes:
        flake[1] += flake[2]
        flake[0] += random.uniform(-0.35, 0.35)
        if flake[1] > SCENE_H:
            flake[1] = 0
            flake[0] = random.randint(0, W)
        pygame.draw.rect(snow_layer, (205, 215, 230, flake[4]), (int(flake[0]), int(flake[1]), flake[3], flake[3]))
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
            bar_h = random.randint(8, 16)
            vhs_bar = pygame.Surface((W, bar_h), pygame.SRCALPHA)
            vhs_bar.fill((225, 225, 235, random.randint(80, 140)))
            for ny in range(0, bar_h, 2):
                pygame.draw.line(vhs_bar, (40, 40, 50, 140), (0, ny), (W, ny), 1)
            scene_surf.blit(vhs_bar, (0, bar_y))

    screen.fill((12, 14, 20))
    screen.blit(scene_surf, (0, 0))

    code_panel.fill((18, 20, 28, 225))
    pygame.draw.circle(code_panel, (255, 95, 86), (16, 14), 5)
    pygame.draw.circle(code_panel, (255, 189, 46), (32, 14), 5)
    pygame.draw.circle(code_panel, (39, 201, 63), (48, 14), 5)

    fps = clock.get_fps()
    title_surf = header_font.render("ascii_kale.py", True, (200, 205, 215))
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
