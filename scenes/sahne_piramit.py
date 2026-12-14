import numpy as np
import math
import random
from pathlib import Path

import pygame

from core.engine import ParticlePool, Scene


class CyberpunkPyramidScene(Scene):
    def __init__(self, engine):
        super().__init__(engine)
        self.w, self.h = engine.w, engine.h
        self.renderer, self.post = engine.renderer, engine.post
        self.vertices = [
            (-1.55, 1.10, -1.35), (1.55, 1.10, -1.35),
            (1.55, 1.10, 1.35), (-1.55, 1.10, 1.35),
            (0.0, -1.65, 0.0)
        ]
        self.faces = [(0, 1, 2, 3), (0, 4, 1), (1, 4, 2), (2, 4, 3), (3, 4, 0)]
        self.face_colors = [(8, 18, 35), (12, 54, 82), (18, 38, 76), (12, 70, 88), (36, 28, 76)]
        self.angle_x = self.angle_y = self.angle_z = 0.0
        self.elapsed = 0.0
        self.pulse = 0.0
        self.paused = False
        self.wireframe = False
        self.dither_enabled = False
        self.glitch_enabled = True
        self.glitch_auto_chance = 0.025
        self.particles = ParticlePool(220)
        self.background = pygame.Surface((self.w, self.h)).convert()
        self.glow = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        self.code_panel = pygame.Surface((self.w - 48, 150), pygame.SRCALPHA)
        self.code_font = pygame.font.SysFont("consolas", 13)
        self.hud_font = pygame.font.SysFont("consolas", 15, bold=True)
        self.title_font = pygame.font.SysFont("consolas", 25, bold=True)
        self.small_font = pygame.font.SysFont("consolas", 11)
        self.code_lines = self._load_code_lines()
        self.code_surfaces = [self.code_font.render(line[:110], True, self._code_color(line)) for line in self.code_lines]
        self.code_scroll = 0.0
        self.code_line_height = 17
        self.code_panel_rect = pygame.Rect(24, self.h - 174, self.w - 48, 150)
        self._build_background()
        self._seed_particles()

    def _load_code_lines(self):
        candidates = [Path(__file__), Path(__file__).parents[1] / "core" / "engine.py"]
        lines = []
        for path in candidates:
            try:
                lines.extend(path.read_text(encoding="utf-8").splitlines())
            except OSError:
                pass
        return lines or ["V3.0 CYBERPYRAMID", "TIMELINE / SUBSTEP SIMULATION", "NUMPY PARTICLE SYSTEM"]

    def _code_color(self, line):
        if line.lstrip().startswith(("class ", "def ", "import ", "from ", "return ", "for ", "if ")):
            return (205, 142, 255)
        if "self." in line:
            return (105, 225, 245)
        return (150, 180, 205)

    def _build_background(self):
        self.background.fill((3, 5, 16))
        for y in range(self.h):
            t = y / max(1, self.h - 1)
            pygame.draw.line(self.background, (int(3 + 5*t), int(5 + 8*t), int(17 + 20*t)), (0, y), (self.w, y))
        horizon = int(self.h * 0.68)
        for x in range(-self.w, self.w * 2, 54):
            pygame.draw.line(self.background, (10, 45, 65), (self.w // 2, horizon), (x, self.h), 1)
        for y in range(horizon, self.h, 23):
            pygame.draw.line(self.background, (8, 35, 55), (0, y), (self.w, y), 1)
        for _ in range(125):
            x, y, b = random.randrange(self.w), random.randrange(int(self.h * 0.65)), random.randrange(35, 115)
            pygame.draw.circle(self.background, (b // 3, b // 2, b), (x, y), 1)

    def _seed_particles(self):
        for _ in range(180):
            self.particles.spawn(random.uniform(0, self.w), random.uniform(0, self.h),
                                 random.uniform(-4, 4), random.uniform(-14, -3),
                                 random.uniform(2.0, 8.0), random.uniform(1.0, 2.0))

    def _draw_glow(self, surface, points):
        self.glow.fill((0, 0, 0, 0))
        for x, y, color, radius in points:
            pygame.draw.circle(self.glow, (*color, 22), (x, y), radius * 5)
            pygame.draw.circle(self.glow, (*color, 42), (x, y), radius * 3)
            pygame.draw.circle(self.glow, (*color, 170), (x, y), radius)
        surface.blit(self.glow, (0, 0), special_flags=pygame.BLEND_ADD)

    def _draw_code_panel(self, surface):
        line_count = len(self.code_surfaces)
        total_height = line_count * self.code_line_height
        if total_height:
            self.code_scroll %= total_height
        self.code_panel.fill((4, 8, 18, 218))
        pygame.draw.rect(self.code_panel, (35, 180, 220, 115), self.code_panel.get_rect(), 1)
        for pos, color in (((15, 14), (255, 92, 92)), ((30, 14), (255, 190, 65)), ((45, 14), (60, 220, 125))):
            pygame.draw.circle(self.code_panel, color, pos, 4)
        rows = (self.code_panel.get_height() - 28) // self.code_line_height + 2
        first = int(self.code_scroll // self.code_line_height)
        fractional = self.code_scroll % self.code_line_height
        if line_count:
            for row in range(rows):
                index = (first + row) % line_count
                self.code_panel.blit(self.code_surfaces[index], (14, 27 + row * self.code_line_height - int(fractional)))
        surface.blit(self.code_panel, self.code_panel_rect.topleft)

    def update(self, dt):
        dx, dy = self.engine.mouse_delta
        if self.engine.mouse_dragging:
            self.angle_y += dx * self.engine.mouse_sensitivity
            self.angle_x += dy * self.engine.mouse_sensitivity
        self.code_scroll += 22.0 * dt
        if self.code_surfaces:
            self.code_scroll %= len(self.code_surfaces) * self.code_line_height
        if self.paused:
            return
        self.elapsed += dt
        self.angle_x += dt * 0.34
        self.angle_y += dt * 0.72
        self.angle_z += dt * 0.19
        self.pulse = 1.0 + math.sin(self.elapsed * 2.2) * 0.035
        self.particles.update(dt, self.w, self.h)
        if np_any_inactive(self.particles.active):
            self.particles.spawn(random.uniform(0, self.w), self.h + random.uniform(0, 30),
                                 random.uniform(-5, 5), random.uniform(-22, -7),
                                 random.uniform(3.0, 7.0), random.uniform(1.0, 2.0))

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE:
                self.paused = not self.paused
            elif event.key == pygame.K_w:
                self.wireframe = not self.wireframe
            elif event.key == pygame.K_g:
                self.glitch_enabled = not self.glitch_enabled
                if self.glitch_enabled:
                    self.post.trigger_glitch(5)
            elif event.key == pygame.K_d:
                self.dither_enabled = not self.dither_enabled
            elif event.key == pygame.K_r:
                self.angle_x = self.angle_y = self.angle_z = self.elapsed = 0.0
            elif event.key == pygame.K_v:
                self.post.trigger_glitch(8)

    def draw(self, surface):
        surface.blit(self.background, (0, 0))
        self.particles.draw(surface)
        offset = (0.0, 0.05, 5.0)
        scaled = [(x*self.pulse, y*self.pulse, z*self.pulse) for x, y, z in self.vertices]
        glow_points = []
        for vertex in scaled:
            rotated = self.renderer.rotate_point(vertex, self.angle_x, self.angle_y, self.angle_z)
            world = (rotated[0] + offset[0], rotated[1] + offset[1], rotated[2] + offset[2])
            projected = self.renderer.project(world)
            if projected and -30 < projected[0] < self.w + 30 and -30 < projected[1] < self.h + 30:
                glow_points.append((projected[0], projected[1],
                                    (40, 225, 255) if vertex[1] < 0 else (190, 75, 255),
                                    3 if vertex[1] < 0 else 2))
        self._draw_glow(surface, glow_points)
        self.renderer.render_mesh(surface, scaled, self.faces, self.face_colors,
                                  rot=(self.angle_x, self.angle_y, self.angle_z),
                                  offset=offset, wireframe=self.wireframe,
                                  outline=(90, 245, 255), outline_width=2)
        for x, y, color, radius in glow_points:
            pygame.draw.circle(surface, (220, 255, 255), (x, y), radius)
        pygame.draw.line(surface, (20, 160, 205), (0, int(self.h*0.68)), (self.w, int(self.h*0.68)), 1)
        surface.blit(self.title_font.render("N E O N   /   P Y R A M I D", True, (130, 235, 255)), (28, 22))
        status = f"ROT X {self.angle_x % math.tau:05.2f}  Y {self.angle_y % math.tau:05.2f}  Z {self.angle_z % math.tau:05.2f}"
        surface.blit(self.hud_font.render(status, True, (180, 125, 255)), (28, 75))
        indicators = f"GLITCH {'ON' if self.glitch_enabled else 'OFF'}   DITHER {'ON' if self.dither_enabled else 'OFF'}   WIRE {'ON' if self.wireframe else 'OFF'}   {'PAUSED' if self.paused else 'RUNNING'}"
        surface.blit(self.small_font.render(indicators, True, (120, 230, 190)), (28, 96))
        controls = "DRAG ROTATE  SPACE PAUSE  W WIRE  G GLITCH  D DITHER  V VHS  R RESET  ESC EXIT"
        surface.blit(self.small_font.render(controls, True, (105, 170, 195)), (28, self.h - 194))
        self._draw_code_panel(surface)
        if self.dither_enabled:
            self.post.apply_bayer_dither(surface, [(3, 7, 18), (12, 48, 70), (28, 150, 165), (185, 245, 240)], 28.0)
        if self.glitch_enabled or self.post.glitch_timer > 0:
            self.post.apply_vhs_glitch(surface)
        self.post.apply_crt(surface)


def np_any_inactive(active):
    return bool((~active).any())


def main():
    from core.engine import VisualEngine
    engine = VisualEngine(960, 640, "NEON PYRAMID // Creative Coding Engine V3.0", fps=30)
    engine.set_scene(CyberpunkPyramidScene(engine))
    engine.run()


if __name__ == "__main__":
    main()
