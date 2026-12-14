import math
import random

import numpy as np
import pygame

from core.timeline import Timeline

BAYER_4X4 = (
    np.array([
        [0, 8, 2, 10],
        [12, 4, 14, 6],
        [3, 11, 1, 9],
        [15, 7, 13, 5]
    ], dtype=np.float32) / 16.0
) - 0.5


class Entity:
    def __init__(self, x=0.0, y=0.0, z=0.0):
        self.pos = np.array([x, y, z], dtype=np.float32)
        self.vel = np.zeros(3, dtype=np.float32)
        self.alive = True

    def update(self, dt):
        self.pos += self.vel * dt

    def draw(self, surface, renderer=None):
        return None


class ParticlePool:
    def __init__(self, max_size=300):
        self.max_size = int(max_size)
        self.positions = np.zeros((self.max_size, 2), dtype=np.float32)
        self.velocities = np.zeros((self.max_size, 2), dtype=np.float32)
        self.life = np.zeros(self.max_size, dtype=np.float32)
        self.size = np.ones(self.max_size, dtype=np.float32)
        self.active = np.zeros(self.max_size, dtype=bool)

    @property
    def pool(self):
        return [
            [float(self.positions[i, 0]), float(self.positions[i, 1]),
             float(self.velocities[i, 0]), float(self.velocities[i, 1]),
             float(self.life[i]), float(self.size[i]), bool(self.active[i])]
            for i in range(self.max_size)
        ]

    def spawn(self, x, y, vx, vy, life, size=1.0):
        free = np.flatnonzero(~self.active)
        if free.size == 0:
            return None
        index = int(free[0])
        self.positions[index] = (x, y)
        self.velocities[index] = (vx, vy)
        self.life[index] = life
        self.size[index] = size
        self.active[index] = True
        return index

    def update(self, dt, bounds_w, bounds_h):
        indices = np.flatnonzero(self.active)
        if indices.size == 0:
            return
        self.positions[indices] += self.velocities[indices] * float(dt)
        self.life[indices] -= float(dt)
        x = self.positions[indices, 0]
        y = self.positions[indices, 1]
        expired = (
            (self.life[indices] <= 0.0) |
            (y > bounds_h) | (x < 0.0) |
            (x > bounds_w) | (y < -40.0)
        )
        self.active[indices[expired]] = False

    def draw(self, surface, color=(90, 220, 255)):
        indices = np.flatnonzero(self.active)
        if indices.size == 0:
            return
        points = self.positions[indices].astype(np.int32)
        for point in points:
            pygame.draw.circle(surface, color, tuple(point), 1)


class Renderer3D:
    def __init__(self, width, height, fov=430.0, near_plane=0.2):
        self.w = int(width)
        self.h = int(height)
        self.fov = float(fov)
        self.near = max(0.001, float(near_plane))
        self.cam_pos = np.array([0.0, 0.0, -5.0], dtype=np.float32)

    def rotate_point(self, point, rx, ry, rz):
        x, y, z = point
        cy, sy = math.cos(ry), math.sin(ry)
        x, z = x * cy + z * sy, -x * sy + z * cy
        cx, sx = math.cos(rx), math.sin(rx)
        y, z = y * cx - z * sx, y * sx + z * cx
        cz, sz = math.cos(rz), math.sin(rz)
        x, y = x * cz - y * sz, x * sz + y * cz
        return np.array([x, y, z], dtype=np.float32)

    def world_to_camera(self, point):
        return np.asarray(point, dtype=np.float32) - self.cam_pos

    def clip_polygon_near(self, polygon):
        if not polygon:
            return []
        output = []
        previous = polygon[-1]
        previous_inside = previous[2] >= self.near
        for current in polygon:
            current_inside = current[2] >= self.near
            if current_inside:
                if not previous_inside:
                    denominator = current[2] - previous[2]
                    if abs(denominator) > 1e-12:
                        t = (self.near - previous[2]) / denominator
                        output.append(previous + t * (current - previous))
                output.append(current)
            elif previous_inside:
                denominator = current[2] - previous[2]
                if abs(denominator) > 1e-12:
                    t = (self.near - previous[2]) / denominator
                    output.append(previous + t * (current - previous))
            previous = current
            previous_inside = current_inside
        return output

    def project_camera(self, point):
        depth = float(point[2])
        if depth <= self.near:
            return None
        factor = self.fov / depth
        return (
            int(point[0] * factor + self.w * 0.5),
            int(point[1] * factor + self.h * 0.5),
            depth
        )

    def project(self, point):
        return self.project_camera(self.world_to_camera(point))

    def render_mesh(self, surface, vertices, faces, colors,
                    rot=(0.0, 0.0, 0.0), offset=(0.0, 0.0, 0.0),
                    wireframe=False, outline=(210, 245, 255), outline_width=1):
        if not colors:
            return
        offset_array = np.asarray(offset, dtype=np.float32)
        transformed = [
            self.world_to_camera(self.rotate_point(vertex, *rot) + offset_array)
            for vertex in vertices
        ]
        render_list = []
        for face_index, face in enumerate(faces):
            clipped = self.clip_polygon_near([transformed[index] for index in face])
            if len(clipped) < 3:
                continue
            projected = [self.project_camera(point) for point in clipped]
            if any(point is None for point in projected):
                continue
            average_depth = sum(float(point[2]) for point in clipped) / len(clipped)
            render_list.append((
                average_depth,
                [(point[0], point[1]) for point in projected],
                colors[face_index % len(colors)]
            ))
        render_list.sort(key=lambda item: item[0], reverse=True)
        for _, points, color in render_list:
            if wireframe:
                pygame.draw.polygon(surface, color, points, 1)
            else:
                pygame.draw.polygon(surface, color, points)
                if outline_width > 0:
                    pygame.draw.polygon(surface, outline, points, outline_width)


class PostProcessor:
    def __init__(self, width, height):
        self.w = int(width)
        self.h = int(height)
        self.scanlines = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        for y in range(0, self.h, 3):
            pygame.draw.line(self.scanlines, (0, 0, 0, 118), (0, y), (self.w, y), 1)
        self.scratch = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        self.glitch_timer = 0
        self.glitch_bands = []
        self.glitch_band_y = 0
        self.bayer_tiled = np.tile(BAYER_4X4, (self.w // 4 + 1, self.h // 4 + 1))[:self.w, :self.h]

    def update(self, dt, auto_chance=0.0):
        if self.glitch_timer > 0:
            self.glitch_timer -= 1
        elif auto_chance > 0.0 and random.random() < auto_chance:
            self.glitch_timer = random.randint(3, 6)
        self.glitch_bands = []
        if self.glitch_timer > 0:
            for _ in range(random.randint(3, 5)):
                band_height = random.randint(4, min(18, self.h))
                y = random.randint(0, max(0, self.h - band_height))
                self.glitch_bands.append((y, band_height, random.randint(-24, 24)))
            self.glitch_band_y = random.randint(0, max(0, self.h - min(22, self.h)))

    def trigger_glitch(self, frames=4):
        self.glitch_timer = max(self.glitch_timer, int(frames))

    def apply_vhs_glitch(self, surface):
        if self.glitch_timer <= 0:
            return
        pixels = pygame.surfarray.array3d(surface)
        shift = 3
        red = np.roll(pixels[:, :, 0], shift, axis=0)
        blue = np.roll(pixels[:, :, 2], -shift, axis=0)
        pixels[:, :, 0] = red
        pixels[:, :, 2] = blue
        pygame.surfarray.blit_array(surface, pixels)
        self.scratch.blit(surface, (0, 0))
        for y, height, offset in self.glitch_bands:
            surface.blit(self.scratch, (offset, y), pygame.Rect(0, y, self.w, height))

    def apply_bayer_dither(self, surface, palette, spread=36.0):
        pixels = pygame.surfarray.array3d(surface).astype(np.float32)
        pixels += self.bayer_tiled[..., None] * float(spread)
        pixels = np.clip(pixels, 0.0, 255.0)
        palette_array = np.asarray(palette, dtype=np.float32)
        if palette_array.ndim != 2 or palette_array.shape[1] != 3 or len(palette_array) == 0:
            raise ValueError("palette must have shape (N, 3)")
        difference = pixels[:, :, None, :] - palette_array[None, None, :, :]
        nearest = np.argmin(np.sum(difference * difference, axis=3), axis=2)
        pygame.surfarray.blit_array(surface, palette_array[nearest].astype(np.uint8))

    def apply_crt(self, surface):
        surface.blit(self.scanlines, (0, 0))


class Scene:
    def __init__(self, engine):
        self.engine = engine

    def update(self, dt):
        return None

    def draw(self, surface):
        return None

    def handle_event(self, event):
        return None

    def on_enter(self):
        return None

    def on_exit(self):
        return None


class VisualEngine:
    def __init__(self, width=960, height=640, title="Creative Coding Engine V3.0",
                 fps=30, fixed_step=1.0 / 120.0, max_substeps=8,
                 timeline=None, time_scale=1.0):
        pygame.init()
        self.w = int(width)
        self.h = int(height)
        self.fps = int(fps)
        self.screen = pygame.display.set_mode((self.w, self.h))
        pygame.display.set_caption(title)
        self.clock = pygame.time.Clock()
        self.active_scene = None
        self.running = False
        self.renderer = Renderer3D(self.w, self.h)
        self.post = PostProcessor(self.w, self.h)
        self.timeline = timeline or Timeline(time_scale=time_scale)
        self.frame_count = 0
        self.fixed_step = float(fixed_step)
        self.max_substeps = int(max_substeps)
        if self.fixed_step <= 0.0 or self.max_substeps < 1:
            raise ValueError("fixed_step and max_substeps must be positive")
        self.accumulator = 0.0
        self.interpolation_alpha = 0.0
        self.last_frame_dt = 0.0
        self.last_substep_count = 0
        self.mouse_position = (self.w // 2, self.h // 2)
        self.mouse_dragging = False
        self.mouse_delta = (0.0, 0.0)
        self.mouse_sensitivity = 0.008

    def set_scene(self, scene):
        if self.active_scene is not None:
            self.active_scene.on_exit()
        self.active_scene = scene
        if self.active_scene is not None:
            self.active_scene.on_enter()

    def step(self, frame_dt):
        dt = min(max(float(frame_dt), 0.0), 0.05)
        self.last_frame_dt = dt
        self.accumulator += dt
        steps = 0
        while self.accumulator >= self.fixed_step and steps < self.max_substeps:
            self.timeline.update(self.fixed_step)
            scaled_dt = self.fixed_step * self.timeline.time_scale
            if self.active_scene is not None and not self.timeline.paused and scaled_dt > 0.0:
                self.active_scene.update(scaled_dt)
            self.accumulator -= self.fixed_step
            steps += 1
        if steps == self.max_substeps and self.accumulator >= self.fixed_step:
            self.accumulator = min(self.accumulator, self.fixed_step)
        self.last_substep_count = steps
        self.interpolation_alpha = self.accumulator / self.fixed_step
        auto_chance = 0.0
        if self.active_scene is not None:
            if getattr(self.active_scene, "glitch_enabled", False):
                auto_chance = float(getattr(self.active_scene, "glitch_auto_chance", 0.025))
        self.post.update(dt, auto_chance=auto_chance)
        return steps

    def run(self):
        self.running = True
        try:
            while self.running:
                dt = min(self.clock.tick(self.fps) / 1000.0, 0.05)
                self.mouse_delta = (0.0, 0.0)
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        self.running = False
                    elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                        self.running = False
                    elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                        self.mouse_dragging = True
                        self.mouse_position = event.pos
                    elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                        self.mouse_dragging = False
                    elif event.type == pygame.MOUSEMOTION:
                        self.mouse_position = event.pos
                        if self.mouse_dragging:
                            dx, dy = self.mouse_delta
                            self.mouse_delta = (dx + event.rel[0], dy + event.rel[1])
                    if self.active_scene is not None:
                        self.active_scene.handle_event(event)
                self.step(dt)
                if self.active_scene is not None:
                    self.active_scene.draw(self.screen)
                else:
                    self.screen.fill((0, 0, 0))
                pygame.display.flip()
                self.frame_count += 1
        finally:
            if self.active_scene is not None:
                self.active_scene.on_exit()
            pygame.quit()
