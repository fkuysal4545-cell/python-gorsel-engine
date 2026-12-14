import math
import random

import numpy as np
import pygame

from audio.synth import SynthEngine
from core.engine import Scene


class NeonEnergyCircleScene(Scene):
    def __init__(self, engine, seed=17):
        super().__init__(engine)
        self.w, self.h = engine.w, engine.h
        if self.w < 64 or self.h < 64:
            raise ValueError("The energy circle scene requires a surface of at least 64x64")
        self.rng = random.Random(seed)
        self.center = np.array([self.w * 0.5, self.h * 0.49], dtype=np.float64)
        self.radius = min(self.w, self.h) * 0.34
        self.position = self.center + np.array([self.radius * 0.35, 0.0])
        self.velocity = np.array([185.0, 245.0], dtype=np.float64)
        self.particle_radius = max(7.0, min(self.w, self.h) * 0.018)
        self.gravity = np.array([0.0, 115.0], dtype=np.float64)
        self.restitution = 0.985
        self.elapsed = 0.0
        self.energy = 0.0
        self.collision_count = 0
        self.trail = np.zeros((48, 2), dtype=np.float64)
        self.trail[:] = self.position
        self.trail_cursor = 0
        self.background = pygame.Surface((self.w, self.h)).convert()
        self.glow = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        self.font = pygame.font.SysFont("consolas", 20, bold=True)
        self.small_font = pygame.font.SysFont("consolas", 13)
        self.synth = SynthEngine()
        self.muted = not self.synth.enabled
        self._build_background()

    def _build_background(self):
        self.background.fill((4, 5, 18))
        for y in range(self.h):
            k = y / max(1, self.h - 1)
            pygame.draw.line(self.background, (int(4 + 4*k), int(5 + 5*k), int(18 + 16*k)), (0, y), (self.w, y))
        for x in range(0, self.w, 48):
            pygame.draw.line(self.background, (10, 20, 42), (x, 0), (x, self.h), 1)
        for y in range(0, self.h, 48):
            pygame.draw.line(self.background, (10, 20, 42), (0, y), (self.w, y), 1)

    def _collide_boundary(self):
        offset = self.position - self.center
        distance = float(np.linalg.norm(offset))
        limit = self.radius - self.particle_radius
        if distance <= limit or distance <= 1e-9:
            return False
        normal = offset / distance
        self.position = self.center + normal * limit
        normal_speed = float(np.dot(self.velocity, normal))
        if normal_speed <= 0.0:
            return False
        self.velocity -= (1.0 + self.restitution) * normal_speed * normal
        self.energy = min(1.0, 0.25 + abs(normal_speed) / 520.0)
        self.collision_count += 1
        if not self.muted:
            self.synth.play_collision(self.collision_count - 1, self.energy)
        return True

    def update(self, dt):
        dt = float(dt)
        if not math.isfinite(dt) or dt < 0.0:
            raise ValueError("dt must be finite and non-negative")
        if dt == 0.0:
            return
        self.elapsed += dt
        self.velocity += self.gravity * dt
        self.position += self.velocity * dt
        self._collide_boundary()
        self.energy *= math.exp(-2.8 * dt)
        self.trail[self.trail_cursor] = self.position
        self.trail_cursor = (self.trail_cursor + 1) % len(self.trail)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_m:
            self.muted = not self.muted
            if self.muted:
                for channel in self.synth._owned_channels:
                    channel.stop()
            elif not self.synth.enabled:
                self.synth = SynthEngine()
                self.muted = not self.synth.enabled

    def _draw_ring(self, surface):
        pulse = 1.0 + self.energy * 0.035
        ring_radius = int(self.radius * pulse)
        center = tuple(self.center.astype(int))
        pygame.draw.circle(self.glow, (20, 190, 255, 18), center, ring_radius + 18, 16)
        pygame.draw.circle(self.glow, (35, 210, 255, 48), center, ring_radius + 5, 5)
        pygame.draw.circle(self.glow, (95, 235, 255, 220), center, ring_radius, 2)
        surface.blit(self.glow, (0, 0), special_flags=pygame.BLEND_ADD)

    def draw(self, surface):
        surface.blit(self.background, (0, 0))
        self.glow.fill((0, 0, 0, 0))
        self._draw_ring(surface)
        ordered = np.roll(self.trail, -self.trail_cursor, axis=0)
        for index, point in enumerate(ordered):
            alpha = int(18 + 190 * (index / max(1, len(ordered) - 1)))
            radius = max(1, int(self.particle_radius * (0.12 + 0.32 * index / len(ordered))))
            pygame.draw.circle(self.glow, (30, 170, 255, alpha), point.astype(int), radius)
        surface.blit(self.glow, (0, 0), special_flags=pygame.BLEND_ADD)
        p = tuple(self.position.astype(int))
        pygame.draw.circle(surface, (80, 220, 255), p, int(self.particle_radius * 1.65))
        pygame.draw.circle(surface, (235, 255, 255), p, int(self.particle_radius))
        pygame.draw.circle(surface, (255, 255, 255), p, max(2, int(self.particle_radius * 0.35)))
        surface.blit(self.font.render("NEON / RESONANCE", True, (160, 235, 255)), (28, 24))
        status = f"COLLISIONS {self.collision_count:04d}   AUDIO {'ON' if not self.muted else 'MUTED'}"
        surface.blit(self.small_font.render(status, True, (110, 205, 235)), (30, 55))
        surface.blit(self.small_font.render("M  TOGGLE AUDIO     ESC  EXIT", True, (100, 150, 180)), (30, self.h - 34))

    def on_exit(self):
        self.synth.close()


def main():
    from core.engine import VisualEngine
    engine = VisualEngine(900, 900, "NEON RESONANCE // Creative Coding Engine V3.0", fps=60)
    engine.set_scene(NeonEnergyCircleScene(engine))
    engine.run()


if __name__ == "__main__":
    main()
