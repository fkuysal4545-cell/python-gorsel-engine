import math
import random
import pygame
import numpy as np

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
        self.pool = [[0.0, 0.0, 0.0, 0.0, 0.0, 0.0, False] for _ in range(max_size)]
        self.max_size = max_size

    def spawn(self, x, y, vx, vy, life, size=1.0):
        for particle in self.pool:
            if not particle[6]:
                particle[0] = float(x)
                particle[1] = float(y)
                particle[2] = float(vx)
                particle[3] = float(vy)
                particle[4] = float(life)
                particle[5] = float(size)
                particle[6] = True
                return particle
        return None

    def update(self, dt, bounds_w, bounds_h):
        for particle in self.pool:
            if particle[6]:
                particle[0] += particle[2] * dt
                particle[1] += particle[3] * dt
                particle[4] -= dt
                if (particle[4] <= 0.0 or particle[1] > bounds_h or
                        particle[0] < 0.0 or particle[0] > bounds_w):
                    particle[6] = False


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
        z_depth = float(point[2])
        if z_depth <= self.near:
            return None
        factor = self.fov / z_depth
        sx = int(point[0] * factor + self.w * 0.5)
        sy = int(point[1] * factor + self.h * 0.5)
        return sx, sy, z_depth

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
            polygon = [transformed[index] for index in face]
            clipped = self.clip_polygon_near(polygon)
            if len(clipped) < 3:
                continue

            projected = []
            valid = True
            for point in clipped:
                screen_point = self.project_camera(point)
                if screen_point is None:
                    valid = False
                    break
                projected.append((screen_point[0], screen_point[1]))

            if not valid:
                continue

            average_depth = sum(float(point[2]) for point in clipped) / len(clipped)
            render_list.append((
                average_depth,
                projected,
                colors[face_index % len(colors)]
            ))

        render_list.sort(key=lambda item: item[0], reverse=True)

        for _, points_2d, color in render_list:
            if wireframe:
                pygame.draw.polygon(surface, color, points_2d, 1)
            else:
                pygame.draw.polygon(surface, color, points_2d)
                if outline_width > 0:
                    pygame.draw.polygon(surface, outline, points_2d, outline_width)

    def render_points(self, surface, points, color=(220, 255, 255), radius=2):
        projected = []
        for point in points:
            camera_point = self.world_to_camera(point)
            result = self.project_camera(camera_point)
            if result is not None:
                projected.append((result[2], result[0], result[1]))

        projected.sort(reverse=True)
        for _, x, y in projected:
            if -radius <= x < self.w + radius and -radius <= y < self.h + radius:
                pygame.draw.circle(surface, color, (x, y), radius)


class PostProcessor:
    def __init__(self, width, height):
        self.w = int(width)
        self.h = int(height)
        self.scanlines = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        for y in range(0, self.h, 3):
            pygame.draw.line(self.scanlines, (0, 0, 0, 118), (0, y), (self.w, y), 1)

        self.scratch = pygame.Surface((self.w, self.h)).convert()
        self.glitch_timer = 0
        self.glitch_band = pygame.Surface((self.w, 22), pygame.SRCALPHA)
        self.glitch_bands = []
        self.glitch_band_y = 0
        self.bayer_tiled = np.tile(
            BAYER_4X4, (self.w // 4 + 1, self.h // 4 + 1)
        )[:self.w, :self.h]

    def update(self, dt, auto_chance=0.0):
        if self.glitch_timer > 0:
            self.glitch_timer -= 1
        elif auto_chance > 0.0 and random.random() < auto_chance:
            self.glitch_timer = random.randint(3, 6)

        if self.glitch_timer > 0:
            self.glitch_bands = []
            for _ in range(random.randint(3, 5)):
                band_height = random.randint(4, min(18, self.h))
                y = random.randint(0, max(0, self.h - band_height))
                shift = random.randint(-20, 20)
                self.glitch_bands.append((y, band_height, shift))
            self.glitch_band_y = random.randint(0, max(0, self.h - 22))
        else:
            self.glitch_bands = []

    def apply_crt(self, surface):
        surface.blit(self.scanlines, (0, 0))

    def trigger_glitch(self, frames=4):
        self.glitch_timer = max(self.glitch_timer, int(frames))

    def apply_vhs_glitch(self, surface):
        if self.glitch_timer <= 0:
            return
        self.scratch.blit(surface, (0, 0))

        for y, band_height, shift in self.glitch_bands:
            source_rect = pygame.Rect(0, y, self.w, band_height)
            surface.blit(self.scratch, (shift, y), source_rect)

        self.glitch_band.fill((225, 245, 255, 0))
        pygame.draw.rect(self.glitch_band, (225, 245, 255, 75),
                         (0, 0, self.w, 14))
        for line_y in range(1, 14, 3):
            pygame.draw.line(self.glitch_band, (5, 12, 24, 90),
                             (0, line_y), (self.w, line_y), 1)
        surface.blit(self.glitch_band, (0, self.glitch_band_y))

    def apply_bayer_dither(self, surface, palette, spread=36.0):
        pixels = pygame.surfarray.array3d(surface).astype(np.float32)
        pixels += self.bayer_tiled[..., None] * float(spread)
        pixels = np.clip(pixels, 0.0, 255.0)

        palette_array = np.asarray(palette, dtype=np.float32)
        if palette_array.ndim != 2 or palette_array.shape[1] != 3 or len(palette_array) == 0:
            raise ValueError("palette, en az bir adet RGB renk içeren (N, 3) dizisi olmalı")

        difference = pixels[:, :, None, :] - palette_array[None, None, :, :]
        distance_squared = np.sum(difference * difference, axis=3)
        nearest = np.argmin(distance_squared, axis=2)
        output = palette_array[nearest].astype(np.uint8)
        pygame.surfarray.blit_array(surface, output)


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
    def __init__(self, width=960, height=640,
                 title="Custom Visual Engine V2.0", fps=24):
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
        self.frame_count = 0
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

    def run(self):
        self.running = True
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

            if self.active_scene is not None:
                self.active_scene.update(dt)
                auto_chance = 0.0
                if getattr(self.active_scene, "glitch_enabled", False):
                    auto_chance = float(getattr(self.active_scene, "glitch_auto_chance", 0.015))
                self.post.update(dt, auto_chance=auto_chance)
                self.active_scene.draw(self.screen)
            else:
                self.post.update(dt)

            pygame.display.flip()
            self.frame_count += 1

        if self.active_scene is not None:
            self.active_scene.on_exit()
        pygame.quit()