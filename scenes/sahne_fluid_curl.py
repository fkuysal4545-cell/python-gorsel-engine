import math

import numpy as np
import pygame

from core.engine import Scene
from effects.advanced_math import curl_noise_2d, gravity_well_force, shockwave_impulse, vortex_force


class FluidCurlScene(Scene):
    def __init__(self, engine, particle_count=8000, seed=23):
        super().__init__(engine)
        self.w, self.h = engine.w, engine.h
        if self.w < 160 or self.h < 160:
            raise ValueError("Fluid Curl requires a display of at least 160x160")
        self.count = int(particle_count)
        if self.count < 1:
            raise ValueError("particle_count must be positive")
        rng = np.random.default_rng(seed)
        self.positions = np.column_stack((rng.uniform(0, self.w, self.count), rng.uniform(0, self.h, self.count))).astype(np.float32)
        angles = rng.uniform(0.0, math.tau, self.count)
        speeds = rng.uniform(8.0, 34.0, self.count)
        self.velocities = np.column_stack((np.cos(angles) * speeds, np.sin(angles) * speeds)).astype(np.float32)
        self.time = 0.0
        self.mouse_position = np.array([self.w * 0.5, self.h * 0.5], dtype=np.float64)
        self.mouse_velocity = np.zeros(2, dtype=np.float64)
        self.left_down = False
        self.right_down = False
        self.last_click_ms = -10000
        self.shock_center = self.mouse_position.copy()
        self.shock_age = 10.0
        self.shock_speed = 520.0
        self.trail_surface = pygame.Surface((self.w, self.h)).convert()
        self.trail_surface.fill((0, 0, 0))
        self.bloom_small = pygame.Surface((max(1, self.w // 4), max(1, self.h // 4))).convert()
        self.bloom_full = pygame.Surface((self.w, self.h)).convert()
        self.background = pygame.Surface((self.w, self.h)).convert()
        self._build_background()
        self._pixel_x = np.empty(self.count, dtype=np.int32)
        self._pixel_y = np.empty(self.count, dtype=np.int32)
        self._colors = np.empty((self.count, 3), dtype=np.uint8)
        self._accum = np.zeros((self.w, self.h, 3), dtype=np.uint32)
        self._draw_font = pygame.font.SysFont("consolas", 18, bold=True)
        self._small_font = pygame.font.SysFont("consolas", 12)
        self._field_scale = 0.0032
        self._field_strength = 1.0
        self._drag = 0.992
        self._max_speed = 245.0

    def _build_background(self):
        self.background.fill((2, 3, 12))
        for x in range(0, self.w, 64):
            pygame.draw.line(self.background, (7, 12, 28), (x, 0), (x, self.h))
        for y in range(0, self.h, 64):
            pygame.draw.line(self.background, (7, 12, 28), (0, y), (self.w, y))

    def _launch_shockwave(self, center):
        self.shock_center = np.asarray(center, dtype=np.float64).copy()
        self.shock_age = 0.0

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            self.mouse_position[:] = event.pos
            if event.button == 1:
                self.left_down = True
                now = int(getattr(event, "timestamp", pygame.time.get_ticks()))
                if now - self.last_click_ms <= 320:
                    self._launch_shockwave(event.pos)
                    self.last_click_ms = -10000
                else:
                    self.last_click_ms = now
            elif event.button == 3:
                self.right_down = True
        elif event.type == pygame.MOUSEBUTTONUP:
            if event.button == 1:
                self.left_down = False
            elif event.button == 3:
                self.right_down = False
        elif event.type == pygame.MOUSEMOTION:
            self.mouse_position[:] = event.pos
            self.mouse_velocity[:] = event.rel

    def update(self, dt):
        dt = float(dt)
        if not math.isfinite(dt) or dt < 0.0:
            raise ValueError("dt must be finite and non-negative")
        if dt == 0.0:
            return
        self.time += dt
        flow = curl_noise_2d(self.positions, self.time, self._field_scale, self._field_strength)
        self.velocities += flow.astype(np.float32) * (dt * 2.15)
        if self.left_down:
            force = vortex_force(self.positions, self.mouse_position, self.mouse_velocity, radius=205.0, strength=1.8)
            self.velocities += force.astype(np.float32) * (dt * 145.0)
        if self.right_down:
            force = gravity_well_force(self.positions, self.mouse_position, radius=245.0, strength=760.0)
            self.velocities += force.astype(np.float32) * (dt * 0.72)
        if self.shock_age < 0.9:
            self.shock_age += dt
            self.velocities += shockwave_impulse(self.positions, self.shock_center, self.shock_age * self.shock_speed, width=27.0, strength=780.0).astype(np.float32) * (dt * 0.10)
        self.velocities *= np.float32(self._drag ** (dt * 60.0))
        speed_sq = np.sum(self.velocities * self.velocities, axis=1)
        speed = np.sqrt(speed_sq)
        scale = np.minimum(1.0, self._max_speed / np.maximum(speed, 1e-6))
        self.velocities *= scale[:, None]
        self.positions += self.velocities * dt
        self.positions[:, 0] %= self.w
        self.positions[:, 1] %= self.h
        self.mouse_velocity *= 0.78

    def _color_particles(self):
        speed = np.sqrt(np.sum(self.velocities * self.velocities, axis=1))
        amount = np.clip(speed / 210.0, 0.0, 1.0)
        split = np.clip(amount / 0.62, 0.0, 1.0)
        blue = np.array([35.0, 145.0, 255.0])
        purple = np.array([190.0, 48.0, 255.0])
        white = np.array([245.0, 250.0, 255.0])
        first = blue[None, :] + (purple - blue)[None, :] * split[:, None]
        second = np.clip((amount - 0.62) / 0.38, 0.0, 1.0)
        colors = first + (white - first) * second[:, None]
        self._colors[:] = np.clip(colors, 0.0, 255.0).astype(np.uint8)

    def _rasterize_particles(self):
        self._pixel_x[:] = np.clip(self.positions[:, 0].astype(np.int32), 0, self.w - 1)
        self._pixel_y[:] = np.clip(self.positions[:, 1].astype(np.int32), 0, self.h - 1)
        pixels = pygame.surfarray.pixels3d(self.trail_surface)
        pixels[:] = (pixels.astype(np.float32) * 0.925).astype(np.uint8)
        self._accum.fill(0)
        np.add.at(self._accum[:, :, 0], (self._pixel_x, self._pixel_y), self._colors[:, 0].astype(np.uint16) // 5)
        np.add.at(self._accum[:, :, 1], (self._pixel_x, self._pixel_y), self._colors[:, 1].astype(np.uint16) // 5)
        np.add.at(self._accum[:, :, 2], (self._pixel_x, self._pixel_y), self._colors[:, 2].astype(np.uint16) // 5)
        pixels[:] = np.minimum(pixels.astype(np.uint16) + self._accum, 255).astype(np.uint8)
        del pixels

    def draw(self, surface):
        self._color_particles()
        self._rasterize_particles()
        surface.blit(self.background, (0, 0))
        surface.blit(self.trail_surface, (0, 0), special_flags=pygame.BLEND_ADD)
        pygame.transform.smoothscale(self.trail_surface, self.bloom_small.get_size(), self.bloom_small)
        pygame.transform.smoothscale(self.bloom_small, (self.w, self.h), self.bloom_full)
        surface.blit(self.bloom_full, (0, 0), special_flags=pygame.BLEND_ADD)
        if self.shock_age < 0.9:
            radius = int(self.shock_age * self.shock_speed)
            if radius > 1:
                pygame.draw.circle(surface, (100, 145, 255), self.shock_center.astype(int), radius, 1)
        surface.blit(self._draw_font.render("CURL / FLUID FIELD", True, (185, 215, 255)), (22, 18))
        surface.blit(self._small_font.render(f"{self.count:,} PARTICLES   t={self.time:06.2f}s", True, (115, 150, 195)), (24, 46))
        surface.blit(self._small_font.render("LMB: VORTEX   RMB: GRAVITY WELL   DOUBLE CLICK: SHOCKWAVE", True, (125, 145, 190)), (24, self.h - 26))


def main():
    from core.engine import VisualEngine
    engine = VisualEngine(1100, 760, "CURL / FLUID FIELD — Python Görsel Engine V3.0", fps=60)
    engine.set_scene(FluidCurlScene(engine, particle_count=8000, seed=23))
    engine.run()


if __name__ == "__main__":
    main()
