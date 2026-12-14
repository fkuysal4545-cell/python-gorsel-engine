import importlib
import inspect
import math
import os
import random
import sys
from pathlib import Path

import numpy as np
import pygame
from core.studio import resource_path

from core.timeline import Timeline
from core.wallpaper_publisher import WallpaperPublisher
from core.studio import SettingsStore, StudioMenu
from core.plugin_loader import PluginManager
from core.themes import ThemeManager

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
        self.dither_pixels=np.empty((self.w,self.h,3),dtype=np.float32)
        self.dither_noise=np.empty((self.w,self.h),dtype=np.float32)
        self.dither_distance=np.empty((self.w,self.h),dtype=np.float32)
        self.dither_temp=np.empty((self.w,self.h),dtype=np.float32)
        self.dither_best=np.empty((self.w,self.h),dtype=np.float32)
        self.dither_index=np.empty((self.w,self.h),dtype=np.int16)
        self.dither_output=np.empty((self.w,self.h,3),dtype=np.uint8)
        self.vhs_buffer=np.empty((self.w,self.h,3),dtype=np.uint8)
        self.vhs_output=np.empty((self.w,self.h,3),dtype=np.uint8)
        self.vhs_red_indices=np.roll(np.arange(self.w),3)
        self.vhs_blue_indices=np.roll(np.arange(self.w),-3)
        self.feedback_buffers = [pygame.Surface((self.w, self.h)).convert() for _ in range(2)]
        for buffer in self.feedback_buffers:
            buffer.fill((0, 0, 0))
        self.feedback_index = 0
        self.feedback_valid = False
        self.feedback_zoom = 1.01
        self.feedback_decay = 0.92
        self.feedback_rotation = 0.12

    def clear_feedback(self):
        for buffer in self.feedback_buffers:
            buffer.fill((0, 0, 0))
        self.feedback_index = 0
        self.feedback_valid = False

    def apply_feedback(self, surface, enabled=True, zoom=None, decay=None, rotation=None):
        if not enabled:
            self.clear_feedback()
            return surface
        zoom = self.feedback_zoom if zoom is None else float(zoom)
        decay = self.feedback_decay if decay is None else float(decay)
        rotation = self.feedback_rotation if rotation is None else float(rotation)
        if not math.isfinite(zoom) or zoom <= 0.0:
            raise ValueError("feedback zoom must be positive and finite")
        if not math.isfinite(decay) or not 0.0 <= decay <= 1.0:
            raise ValueError("feedback decay must be between zero and one")
        if not math.isfinite(rotation):
            raise ValueError("feedback rotation must be finite")
        previous = self.feedback_buffers[self.feedback_index]
        target_index = 1 - self.feedback_index
        target = self.feedback_buffers[target_index]
        target.fill((0, 0, 0))
        if self.feedback_valid and decay > 0.0:
            transformed = pygame.transform.rotozoom(previous, rotation, zoom)
            transformed.set_alpha(round(decay * 255))
            rect = transformed.get_rect(center=(self.w // 2, self.h // 2))
            target.blit(transformed, rect)
        target.blit(surface, (0, 0), special_flags=pygame.BLEND_ADD)
        surface.blit(target, (0, 0))
        self.feedback_index = target_index
        self.feedback_valid = True
        return surface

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
        pixels=pygame.surfarray.pixels3d(surface)
        np.copyto(self.vhs_buffer,pixels)
        np.copyto(self.vhs_output,self.vhs_buffer)
        np.take(self.vhs_buffer[:,:,0],self.vhs_red_indices,axis=0,out=self.vhs_output[:,:,0])
        np.take(self.vhs_buffer[:,:,2],self.vhs_blue_indices,axis=0,out=self.vhs_output[:,:,2])
        pixels[:]=self.vhs_output
        del pixels
        self.scratch.blit(surface,(0,0))
        for y, height, offset in self.glitch_bands:
            surface.blit(self.scratch, (offset, y), pygame.Rect(0, y, self.w, height))

    def apply_bayer_dither(self, surface, palette, spread=36.0):
        palette_array=np.asarray(palette,dtype=np.float32)
        if palette_array.ndim!=2 or palette_array.shape[1]!=3 or len(palette_array)==0 or len(palette_array)>32767:
            raise ValueError("palette must have shape (N, 3) with 1..32767 colors")
        pixels=pygame.surfarray.pixels3d(surface)
        np.copyto(self.dither_pixels,pixels,casting="unsafe")
        del pixels
        np.multiply(self.bayer_tiled,float(spread),out=self.dither_noise)
        self.dither_pixels[:,:,0]+=self.dither_noise
        self.dither_pixels[:,:,1]+=self.dither_noise
        self.dither_pixels[:,:,2]+=self.dither_noise
        np.clip(self.dither_pixels,0.0,255.0,out=self.dither_pixels)
        self.dither_best.fill(np.inf)
        for index,color in enumerate(palette_array):
            self.dither_distance.fill(0.0)
            for channel in range(3):
                np.subtract(self.dither_pixels[:,:,channel],color[channel],out=self.dither_temp)
                np.square(self.dither_temp,out=self.dither_temp)
                np.add(self.dither_distance,self.dither_temp,out=self.dither_distance)
            mask=self.dither_distance<self.dither_best
            self.dither_best[mask]=self.dither_distance[mask]
            self.dither_index[mask]=index
        self.dither_output[:,:,0]=palette_array[self.dither_index,0].astype(np.uint8)
        self.dither_output[:,:,1]=palette_array[self.dither_index,1].astype(np.uint8)
        self.dither_output[:,:,2]=palette_array[self.dither_index,2].astype(np.uint8)
        pixels=pygame.surfarray.pixels3d(surface)
        pixels[:]=self.dither_output
        del pixels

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
        self.settings = SettingsStore()
        self.fps = int(fps)
        self.export_format = self.settings.values.get('export_format','landscape')
        if width>=800 and height>=600:
            width,height=(540,960) if self.export_format=='portrait' else (960,540)
        self.w = int(width)
        self.h = int(height)
        try:
            self.screen = pygame.display.set_mode((self.w, self.h), pygame.RESIZABLE | pygame.DOUBLEBUF)
        except pygame.error:
            self.screen = pygame.display.set_mode((self.w, self.h), pygame.RESIZABLE)
        self.scene_surface = pygame.Surface((self.w, self.h)).convert()
        self._present_surface = pygame.Surface((self.w, self.h)).convert()
        self._gallery_frame = None
        pygame.display.set_caption('Phlox Visual Studio // V6.3')
        try:
            from PIL import Image
            with Image.open(resource_path('assets/phlox_icon.ico')) as icon_image:
                icon_image=icon_image.convert("RGBA").resize((64,64))
                icon_surface=pygame.image.fromstring(icon_image.tobytes(),icon_image.size,"RGBA")
            pygame.display.set_icon(icon_surface)
        except Exception:
            pass
        self.clock = pygame.time.Clock()
        self.active_scene = None
        self.current_image_path = None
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
        self.feedback_enabled = False
        self._watched_scene_module = None
        self._watched_scene_class_name = None
        self._watched_scene_path = None
        self._watched_scene_mtime_ns = None
        self._hot_reload_poll_interval = 0.5
        self._hot_reload_elapsed = 0.0
        self.hot_reload_error = None
        self.wallpaper_publisher = WallpaperPublisher()
        from core.gallery import GalleryVault
        self.gallery = GalleryVault()
        self.gallery_entries = self.gallery.snapshot()
        self.borderless_preview = False
        self._windowed_size = (self.w, self.h)
        self._publisher_font = pygame.font.Font(None, 22)
        self.studio_menu = StudioMenu()
        self.dpg_studio = None
        self.v9_pipeline = None
        self.gpu_shader = None
        self.soft_atmosphere = None
        self._recording_started_at = None
        self._sidebar_pointer_capture = False
        self.plugin_manager = PluginManager(self)
        self.global_exporter = None
        self.theme_manager = ThemeManager(self.settings.values.get("theme","CYBERPUNK"))
        self._atmosphere_time = 0.0
        self._atmosphere_surface=pygame.Surface((self.w,self.h),pygame.SRCALPHA).convert_alpha()
        self.stem_state = {}

    def set_scene(self, scene):
        if self.active_scene is not None:
            self.active_scene.on_exit()
        self.active_scene = scene
        self.settings.values['scene'] = type(scene).__name__ if scene is not None else 'master'
        try:
            self.settings.save()
        except OSError:
            pass
        self._configure_hot_reload(scene)
        if self.active_scene is not None:
            self.active_scene.on_enter()
        self._sync_sidebar_effects()

    def _configure_hot_reload(self, scene):
        self._watched_scene_module = None
        self._watched_scene_class_name = None
        self._watched_scene_path = None
        self._watched_scene_mtime_ns = None
        if scene is None:
            return False
        module_name = type(scene).__module__
        module = sys.modules.get(module_name)
        try:
            path = inspect.getsourcefile(type(scene)) or getattr(module, "__file__", None)
            if module_name == "__main__":
                if not path:
                    return False
                source_path = Path(path).resolve()
                package_parts = []
                cursor = source_path.parent
                while (cursor / "__init__.py").is_file():
                    package_parts.insert(0, cursor.name)
                    cursor = cursor.parent
                if not package_parts:
                    return False
                module_name = ".".join(package_parts + [source_path.stem])
                module = importlib.import_module(module_name)
            elif module is None:
                return False
            if not path or not os.path.isfile(path):
                return False
            self._watched_scene_module = module
            self._watched_scene_class_name = type(scene).__name__
            self._watched_scene_path = os.path.abspath(path)
            self._watched_scene_mtime_ns = os.stat(path).st_mtime_ns
            return True
        except (OSError, TypeError):
            self._watched_scene_module = None
            self._watched_scene_class_name = None
            self._watched_scene_path = None
            self._watched_scene_mtime_ns = None
            return False

    def watch_scene_file(self, path, module_name, class_name, poll_interval=0.5):
        path = os.path.abspath(os.fspath(path))
        if not os.path.isfile(path):
            raise FileNotFoundError(path)
        if module_name not in sys.modules:
            raise ValueError("module_name must already be imported and present in sys.modules")
        if not hasattr(sys.modules[module_name], class_name):
            raise AttributeError(f"{class_name} was not found in {module_name}")
        self._watched_scene_module = sys.modules[module_name]
        self._watched_scene_class_name = str(class_name)
        self._watched_scene_path = path
        self._watched_scene_mtime_ns = os.stat(path).st_mtime_ns
        self._hot_reload_poll_interval = max(0.05, float(poll_interval))
        self._hot_reload_elapsed = 0.0
        return True

    def _check_hot_reload(self, force=False):
        if self._watched_scene_path is None or self._watched_scene_module is None:
            return False
        try:
            current_mtime = os.stat(self._watched_scene_path).st_mtime_ns
            if not force and current_mtime == self._watched_scene_mtime_ns:
                return False
            module = importlib.reload(self._watched_scene_module)
            replacement = getattr(module, self._watched_scene_class_name)
            if not isinstance(replacement, type) or not issubclass(replacement, Scene):
                raise TypeError("reloaded scene class must inherit from Scene")
            if self.active_scene is not None and type(self.active_scene).__name__ == self._watched_scene_class_name:
                self.active_scene.__class__ = replacement
                callback = getattr(self.active_scene, "on_hot_reload", None)
                if callable(callback):
                    callback()
            self._watched_scene_module = module
            self._watched_scene_mtime_ns = current_mtime
            self.hot_reload_error = None
            return True
        except Exception as exc:
            self.hot_reload_error = f"{type(exc).__name__}: {exc}"
            return False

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
        self._hot_reload_elapsed += dt
        if self._hot_reload_elapsed >= self._hot_reload_poll_interval:
            self._hot_reload_elapsed = 0.0
            self._check_hot_reload()
        auto_chance = 0.0
        if self.active_scene is not None:
            if getattr(self.active_scene, "glitch_enabled", False):
                auto_chance = float(getattr(self.active_scene, "glitch_auto_chance", 0.025))
        self.post.update(dt, auto_chance=auto_chance)
        self.plugin_manager.update(dt)
        return steps


    def apply_export_format(self,value):
        value="portrait" if value in ("portrait","Dikey 9:16 Reels-TikTok") else "landscape"
        if value==self.export_format:return
        self.export_format=value
        self.settings.values["export_format"]=value
        if self.borderless_preview:self.toggle_borderless_preview()
        width,height=(540,960) if value=="portrait" else (960,540)
        try:self.screen=pygame.display.set_mode((width,height),pygame.DOUBLEBUF)
        except pygame.error:self.screen=pygame.display.set_mode((width,height))
        self.w,self.h=width,height
        self.scene_surface=pygame.Surface((width,height)).convert()
        self._present_surface=pygame.Surface((width,height)).convert()
        self._windowed_size=(width,height)
        self.renderer=Renderer3D(width,height)
        self.post=PostProcessor(width,height)
        if self.active_scene is not None:
            callback=getattr(self.active_scene,"on_resize",None)
            if callable(callback):callback(width,height)
        self.settings.save()
        return value

    def toggle_borderless_preview(self):
        if not self.borderless_preview:
            self._windowed_size = (self.w, self.h)
            info = pygame.display.Info()
            width = int(info.current_w or self.w)
            height = int(info.current_h or self.h)
            try:self.screen = pygame.display.set_mode((width, height), pygame.NOFRAME | pygame.DOUBLEBUF)
            except pygame.error:self.screen = pygame.display.set_mode((width, height), pygame.NOFRAME)
            self._present_surface=pygame.Surface((width,height)).convert()
            self.borderless_preview = True
        else:
            width, height = self._windowed_size
            try:self.screen = pygame.display.set_mode((width, height), pygame.RESIZABLE | pygame.DOUBLEBUF)
            except pygame.error:self.screen = pygame.display.set_mode((width, height), pygame.RESIZABLE)
            self._present_surface=pygame.Surface((width,height)).convert()
            self.borderless_preview = False
        pygame.display.set_caption('Phlox Visual Studio // V6.3')
        if self.active_scene is not None:
            callback = getattr(self.active_scene, "on_resize", None)
            if callable(callback):
                callback(self.w, self.h)
        return self.borderless_preview


    def _toggle_global_mp4(self):
        if self.global_exporter is not None:
            exporter=self.global_exporter
            self.global_exporter=None
            return exporter.close()
        from core.exporter import VideoExporter
        profile=self.settings.values
        portrait={"720p":(720,1280),"1080p":(1080,1920),"2K":(1440,2560),"4K":(2160,3840)}
        landscape={"720p":(1280,720),"1080p":(1920,1080),"2K":(2560,1440),"4K":(3840,2160)}
        sizes=portrait if profile.get("export_format","landscape")=="portrait" else landscape
        width,height=sizes.get(profile.get("quality","1080p"),(1920,1080))
        exporter=VideoExporter(width,height,int(profile.get("export_fps",60)))
        exporter.start("phlox_scene.mp4")
        self.global_exporter=exporter
        return exporter.path

    def _start_wallpaper_capture(self):
        if self.active_scene is None:
            return False
        state=self.wallpaper_publisher.state
        if state=="capturing":
            return self.wallpaper_publisher.stop()
        if state=="processing":
            return False
        scene_name = type(self.active_scene).__name__
        profile=self.settings.values
        manual=profile.get("duration")=="Manuel"
        duration=12 if manual else int(str(profile.get("duration","12s")).rstrip("s"))
        landscape={"720p":(1280,720),"1080p":(1920,1080),"2K":(2560,1440),"4K":(3840,2160)}
        portrait={"720p":(720,1280),"1080p":(1080,1920),"2K":(1440,2560),"4K":(2160,3840)}
        sizes=portrait if profile.get("export_format","portrait")=="portrait" else landscape
        self.wallpaper_publisher.width,self.wallpaper_publisher.height=sizes.get(profile.get("quality","1080p"),(1080,1920) if profile.get("export_format","portrait")=="portrait" else (1920,1080))
        self.wallpaper_publisher.fps=int(profile.get("export_fps",60))
        self.wallpaper_publisher.duration=float(duration)
        return self.wallpaper_publisher.start(scene_name,manual=manual)


    def _sync_sidebar_effects(self):
        effects=self.settings.values.setdefault("effects",{})
        scene=self.active_scene
        if scene is None:return
        scene.vhs=bool(effects.get("VHS Glitch",False))
        scene.glitch=bool(effects.get("VHS Glitch",False))
        scene.dither=bool(effects.get("Bayer Dithering",False))
        scene.feedback=bool(effects.get("Ping-Pong Tünel",False))
        if hasattr(scene,"shader_enabled"):
            scene.shader_enabled=bool(effects.get("GPU Shader",False)) and bool(getattr(scene,"shader",None) and scene.shader.available)
        if hasattr(scene,"media_loader"):
            scene.media_loader.set_effects(ascii_mode=bool(effects.get("ASCII Modu",False)))
        if hasattr(scene,"theme") and hasattr(scene.theme,"select"):
            scene.theme.select(self.settings.values.get("theme","CYBERPUNK"))
        if hasattr(scene,"director"):scene.director.enabled=bool(effects.get("Otomatik Yönetmen",False))
        if hasattr(scene,"lyrics"):scene.lyrics.enabled=bool(effects.get("Kinetik Şarkı Sözleri",False))
        self.settings.values["watermark"]=bool(effects.get("Phlox Filigranı",effects.get("Engine by Phlox Filigranı",True)))

    def _draw_atmosphere(self,surface,dt):
        mode=self.settings.values.get("atmosphere","Kapalı")
        if mode=="Kapalı":return
        self._atmosphere_time+=dt
        output_size=surface.get_size()
        width,height=output_size[0]*2,output_size[1]*2
        if self._atmosphere_surface.get_size()!=(width,height):
            self._atmosphere_surface=pygame.Surface((width,height),pygame.SRCALPHA).convert_alpha()
        overlay=self._atmosphere_surface
        overlay.fill((0,0,0,0))
        count=max(35,width*height//72000)
        if mode=="Loş Kar":
            for i in range(count):
                x=(i*73+int(self._atmosphere_time*(8+i%13)))%width
                y=(i*127+int(self._atmosphere_time*(18+i%22)))%height
                pygame.draw.circle(overlay,(185,215,235,75),(x,y),1+(i%4==0))
        elif mode in ("Siberpunk Yağmur","Matrix Dijital Yağmuru"):
            color=(60,210,230,100) if mode=="Siberpunk Yağmur" else (55,255,115,115)
            for i in range(count*2):
                x=(i*47+int(self._atmosphere_time*17))%width
                y=(i*83+int(self._atmosphere_time*240))%height
                pygame.draw.line(overlay,color,(x,y),(x-3,y+15),1)
        elif mode=="Ateş Kıvılcımları":
            for i in range(count):
                x=(i*97+int(math.sin(self._atmosphere_time+i)*18))%width
                y=height-((i*131+int(self._atmosphere_time*(55+i%45)))%height)
                pygame.draw.circle(overlay,(255,120+i%90,35,110),(x,y),1+i%3)
        elif mode=="Kozmik Yıldızlar":
            for i in range(count*2):
                x=(i*139)%width
                y=(i*83)%height
                pulse=int(45+45*(.5+.5*math.sin(self._atmosphere_time*1.7+i)))
                pygame.draw.circle(overlay,(145,175,255,pulse),(x,y),1+i%2)
        elif mode=="Büyülü Ateşböcekleri":
            for i in range(max(18,count//2)):
                x=int((i*97+math.sin(self._atmosphere_time*.55+i)*38)%width)
                y=int((i*67+math.cos(self._atmosphere_time*.42+i*1.7)*30)%height)
                pulse=int(35+125*(.5+.5*math.sin(self._atmosphere_time*2.1+i)))
                pygame.draw.circle(overlay,(130,255,170,pulse//3),(x,y),9)
                pygame.draw.circle(overlay,(185,255,190,pulse),(x,y),2)
        elif mode=="Sinematik Işık Hüzmeleri":
            origin=(width//2,-height//5)
            for i in range(13):
                spread=int((i-6)*width*.085)
                points=[origin,(width//2+spread,-height//5),(width//2+spread*2,height)]
                pygame.draw.polygon(overlay,(135,190,255,12+int(8*(.5+.5*math.sin(self._atmosphere_time+i)))),points)
        elif mode=="Sakura / Kızıl Yapraklar":
            for i in range(count//2+12):
                x=int((i*89+math.sin(self._atmosphere_time*.7+i)*42)%width)
                y=int((i*113+self._atmosphere_time*(24+i%23))%height)
                cx,cy=x,y
                color=(245,120+i%65,150,125)
                pygame.draw.ellipse(overlay,color,(cx-4,cy-2,9,5))
                pygame.draw.line(overlay,(255,205,210,100),(cx-3,cy),(cx+3,cy),1)
        elif mode=="Şimşek ve Fırtına":
            phase=self._atmosphere_time%6.5
            flash=0
            if .22<phase<.34:flash=95
            elif .41<phase<.47:flash=55
            if flash:
                overlay.fill((170,205,255,flash))
                x=int(width*(.36+.08*math.sin(self._atmosphere_time*3)))
                points=[(x,0),(x-18,height//5),(x+8,height//5+18),(x-22,height//2),(x+26,height//2-12),(x+5,height)]
                pygame.draw.lines(overlay,(230,245,255,245),False,points,3)
                pygame.draw.lines(overlay,(145,210,255,130),False,points,8)
            for i in range(count):
                x=(i*43+int(self._atmosphere_time*95))%width
                y=(i*97+int(self._atmosphere_time*330))%height
                pygame.draw.line(overlay,(155,190,225,90),(x,y),(x-3,y+12),1)
        antialiased=pygame.transform.smoothscale(overlay,output_size)
        surface.blit(antialiased,(0,0))

    def _load_gallery_entry(self,entry_id):
        data=self.gallery.load(entry_id)
        saved=data.get("settings",{})
        if isinstance(saved,dict):
            self.settings.values.update(saved)
            effects=dict(SettingsStore.DEFAULTS["effects"])
            effects.update(saved.get("effects",{}) if isinstance(saved.get("effects"),dict) else {})
            self.settings.values["effects"]=effects
        target="portrait" if self.settings.values.get("export_format","landscape")=="portrait" else "landscape"
        current="portrait" if self.h>self.w else "landscape"
        if target!=current:
            self.export_format=current
            self.apply_export_format(target)
        else:
            self.export_format=target
        from scenes.welcome import WelcomeScene
        from scenes.sahne_contour_reveal import ContourRevealScene
        from scenes.sahne_ascii_eye import ASCIIEyeScene
        from scenes.sahne_black_hole import BlackHoleScene
        from scenes.sahne_crawler import CyberCrawlerScene
        from scenes.sahne_liquid_chrome import LiquidChromeScene
        classes={"ContourRevealScene":ContourRevealScene,"ASCIIEyeScene":ASCIIEyeScene,"BlackHoleScene":BlackHoleScene,"CyberCrawlerScene":CyberCrawlerScene,"LiquidChromeScene":LiquidChromeScene,"WelcomeScene":WelcomeScene}
        scene_class=classes.get(data.get("scene"),WelcomeScene)
        scene=scene_class(self)
        self.theme_manager.select(self.settings.values.get("theme","CYBERPUNK"))
        self.set_scene(scene)
        image_path=data.get("image_path")
        loader=getattr(scene,"media_loader",None)
        if image_path and os.path.isfile(image_path):
            try:
                if loader is not None:loader.load(image_path)
                elif hasattr(scene,"load_image"):scene.load_image(image_path)
                self.current_image_path=image_path
            except Exception as exc:self.gallery_error=str(exc)
        self._sync_sidebar_effects()
        self.settings.save()
        self.studio_menu.tab=0
        return scene

    def _sidebar_consumes_event(self,event):
        if not self.studio_menu.open:
            return False
        if event.type not in (pygame.MOUSEBUTTONDOWN,pygame.MOUSEBUTTONUP,pygame.MOUSEMOTION,pygame.MOUSEWHEEL):
            return False
        position=getattr(event,"pos",pygame.mouse.get_pos())
        return self.studio_menu.rect.collidepoint(position)

    def _studio_action(self, index):
        scene=self.active_scene
        if isinstance(index,tuple):
            kind=index[0]
            if kind=="tab":
                self.studio_menu.tab=index[1]
                self.studio_menu.scroll=0
                return
            if kind=="home":
                from scenes.welcome import WelcomeScene
                self.set_scene(WelcomeScene(self))
                return
            if kind=="scene":
                from scenes.sahne_ascii_eye import ASCIIEyeScene
                from scenes.sahne_black_hole import BlackHoleScene
                from scenes.sahne_crawler import CyberCrawlerScene
                from scenes.sahne_liquid_chrome import LiquidChromeScene
                from scenes.sahne_contour_reveal import ContourRevealScene
                classes=(ASCIIEyeScene,BlackHoleScene,CyberCrawlerScene,LiquidChromeScene,ContourRevealScene)
                selected=classes[index[1]]
                if scene is not None and type(scene) is selected:
                    from scenes.welcome import WelcomeScene
                    self.set_scene(WelcomeScene(self))
                else:
                    if selected is ContourRevealScene:
                        image_path=getattr(scene,"path",None) or self.current_image_path
                        self.set_scene(selected(self,image_path=image_path))
                    else:
                        self.set_scene(selected(self))
                return
            if kind=="theme":
                key=StudioMenu.THEME_KEYS[index[1]]
                self.settings.values["theme"]=key
                self.theme_manager.select(key)
                if scene is not None and hasattr(scene,"theme") and hasattr(scene.theme,"select"):scene.theme.select(key)
                self.settings.save()
                return
            if kind=="atmosphere":
                self.settings.values["atmosphere"]=index[1]
                self.settings.save()
                return
            if kind=="selector":
                key=index[1]
                if key=="format":self.apply_export_format("landscape" if self.export_format=="portrait" else "portrait")
                elif key=="duration":
                    values=StudioMenu.DURATIONS
                    current=self.settings.values.get("duration","12s")
                    self.settings.values["duration"]=values[(values.index(current)+1)%len(values) if current in values else 0]
                elif key=="quality":
                    values=StudioMenu.QUALITIES
                    current=self.settings.values.get("quality","1080p")
                    self.settings.values["quality"]=values[(values.index(current)+1)%len(values) if current in values else 0]
                elif key=="fps":self.settings.values["export_fps"]=30 if self.settings.values.get("export_fps",60)==60 else 60
                self.settings.save()
                return
            if kind=="switch":
                key=index[1]
                self.settings.values[key]=not bool(self.settings.values.get(key,False))
                self.settings.save()
                return
            if kind=="effect":
                effects=self.settings.values.setdefault("effects",{})
                effects[index[1]]=not bool(effects.get(index[1],False))
                self._sync_sidebar_effects()
                self.settings.save()
                return
            if kind=="plugin":
                plugin=self.plugin_manager.plugins.get(index[1])
                if plugin is not None:self.plugin_manager.set_enabled(index[1],not plugin.enabled)
                return
            if kind=="action":
                action=index[1]
                if action=="file":self._studio_action(0)
                elif action=="mp4":pygame.event.post(pygame.event.Event(pygame.KEYDOWN,{"key":pygame.K_F12,"unicode":"","mod":0}))
                elif action=="wallpaper":self._start_wallpaper_capture()
                elif action=="gallery_save":
                    if scene is not None:
                        try:
                            frame=self._gallery_frame if self._gallery_frame is not None else self.scene_surface
                            self.gallery.save(scene,frame,self.settings.values)
                            self.gallery_entries=self.gallery.snapshot()
                            self.studio_menu.scroll=0
                            self.gallery_error=None
                        except Exception as exc:self.gallery_error=str(exc)
                return
            if kind=="gallery_delete":
                try:
                    self.gallery.delete(index[1])
                    self.gallery_entries=self.gallery.snapshot()
                    self.gallery_error=None
                except Exception as exc:self.gallery_error=str(exc)
                return
            if kind=="gallery_load":
                try:self._load_gallery_entry(index[1])
                except Exception as exc:self.gallery_error=str(exc)
                return

        if index==0:
            try:
                import tkinter as tk
                from tkinter import filedialog
                root=tk.Tk()
                root.withdraw()
                path=filedialog.askopenfilename(filetypes=[('Preset JSON','*.json'),('Images','*.png *.jpg *.jpeg *.gif')])
                root.destroy()
                if path:
                    pygame.event.post(pygame.event.Event(pygame.DROPFILE,{'file':path}))
            except Exception:
                pass
        elif index==1:
            from scenes.master_showcase import MasterShowcase
            from scenes.sahne_contour_reveal import ContourRevealScene
            from scenes.sahne_fraktal import FractalNatureScene
            from scenes.sahne_ascii_eye import ASCIIEyeScene
            scenes=[MasterShowcase,ContourRevealScene,FractalNatureScene,ASCIIEyeScene]
            current=type(scene)
            position=next((i for i,item in enumerate(scenes) if item is current),-1)
            self.set_scene(scenes[(position+1)%len(scenes)](self))
        elif index==2 and scene is not None and hasattr(scene,'director'):
            scene.director.enabled=not scene.director.enabled
            self.settings.values['director']=scene.director.enabled
            self.settings.save()
        elif index==3 and scene is not None and hasattr(scene,'lyrics'):
            scene.lyrics.enabled=not scene.lyrics.enabled
            self.settings.values['lyrics']=scene.lyrics.enabled
            self.settings.save()
        elif index==4:
            self._start_wallpaper_capture()
        elif index==5:
            pygame.event.post(pygame.event.Event(pygame.KEYDOWN,{'key':pygame.K_F12,'unicode':'','mod':0}))
        elif index==6 and scene is not None and hasattr(scene,'export_preset'):
            scene.export_preset()
        elif index==7:
            self.settings.values['clean_export']=not self.settings.values.get('clean_export',True)
            self.settings.save()
        elif index==8:
            choices=['12s','20s','30s','60s','Manuel']
            current=self.settings.values.get('duration','12s')
            self.settings.values['duration']=choices[(choices.index(current)+1)%len(choices)]
            self.settings.save()
        elif index==9:
            choices=['720p','1080p','2K','4K']
            current=self.settings.values.get('quality','1080p')
            self.settings.values['quality']=choices[(choices.index(current)+1)%len(choices)]
            self.settings.save()
        elif index==10:
            self.settings.values['export_fps']=60 if self.settings.values.get('export_fps',60)==30 else 30
            self.settings.save()
        elif index==11:
            self.settings.values['fit_mode']='Fill' if self.settings.values.get('fit_mode','Fit')=='Fit' else 'Fit'
            self.settings.save()
        elif index==12:
            choices=['Sistem Sesi','Mikrofon','Oto-Ritim']
            current=self.settings.values.get('audio_source','Sistem Sesi')
            self.settings.values['audio_source']=choices[(choices.index(current)+1)%len(choices)]
            self.settings.save()
            if scene is not None and hasattr(scene,'set_audio_source'):
                scene.set_audio_source(self.settings.values['audio_source'])
        elif index==13:
            self.settings.values['watermark']=not self.settings.values.get('watermark',True)
            self.settings.save()

    def _process_dpg_commands(self):
        if self.dpg_studio is None or not self.dpg_studio.created:return
        for kind,value in self.dpg_studio.poll():
            if kind=="scene":
                from scenes.welcome import WelcomeScene
                from scenes.sahne_ascii_eye import ASCIIEyeScene
                from scenes.sahne_black_hole import BlackHoleScene
                from scenes.sahne_crawler import CyberCrawlerScene
                from scenes.sahne_liquid_chrome import LiquidChromeScene
                from scenes.sahne_contour_reveal import ContourRevealScene
                classes=(ASCIIEyeScene,BlackHoleScene,CyberCrawlerScene,LiquidChromeScene,ContourRevealScene)
                if value==5:self.set_scene(WelcomeScene(self))
                elif 0<=int(value)<len(classes):
                    selected=classes[int(value)]
                    if self.active_scene is not None and type(self.active_scene) is selected:self.set_scene(WelcomeScene(self))
                    elif selected is ContourRevealScene:self.set_scene(selected(self,image_path=self.current_image_path))
                    else:self.set_scene(selected(self))
            elif kind=="theme":
                self.settings.values["color_theme"]=str(value);self.settings.save()
            elif kind=="atmosphere":
                self.settings.values["atmosphere"]=str(value);self.settings.save()
            elif kind=="effect":
                name,enabled=value;self.settings.values.setdefault("effects",{})[name]=bool(enabled);self._sync_sidebar_effects();self.settings.save()
            elif kind=="action":
                if value=="file":self._studio_action(0)
                elif value=="mp4":
                    try:self._toggle_global_mp4()
                    except Exception as exc:self.hot_reload_error=f"MP4: {type(exc).__name__}: {exc}"
                elif value=="wallpaper":
                    try:self._start_wallpaper_capture()
                    except Exception as exc:self.wallpaper_publisher.error=f"{type(exc).__name__}: {exc}"

    def run(self):
        self.running = True
        try:
            while self.running:
                dt = min(self.clock.tick(self.fps) / 1000.0, 0.05)
                self.mouse_delta = (0.0, 0.0)
                for event in pygame.event.get():
                    event_consumed=self._sidebar_pointer_capture or self._sidebar_consumes_event(event)
                    if event.type==pygame.MOUSEBUTTONDOWN and event.button in (1,3) and self._sidebar_consumes_event(event):
                        self._sidebar_pointer_capture=True
                    if event.type==pygame.MOUSEBUTTONUP and event.button in (1,3):
                        self._sidebar_pointer_capture=False
                    if event.type == pygame.QUIT:
                        self.running = False
                    elif event.type == pygame.VIDEORESIZE and not self.borderless_preview:
                        width=max(640,int(event.w));height=max(420,int(event.h))
                        try:self.screen=pygame.display.set_mode((width,height),pygame.RESIZABLE|pygame.DOUBLEBUF)
                        except pygame.error:self.screen=pygame.display.set_mode((width,height),pygame.RESIZABLE)
                        self._present_surface=pygame.Surface((width,height)).convert()
                    elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                        self.running = False
                    elif event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                        self.timeline.toggle_pause()
                    elif event.type == pygame.KEYDOWN and event.key == pygame.K_F12 and self.active_scene is not None and not hasattr(self.active_scene,"recording"):
                        try:self._toggle_global_mp4()
                        except Exception as exc:self.hot_reload_error=f"MP4: {type(exc).__name__}: {exc}"
                    elif event.type == pygame.KEYDOWN and event.key == pygame.K_F10:
                        try:
                            self._start_wallpaper_capture()
                        except Exception as exc:
                            self.wallpaper_publisher.error = f"{type(exc).__name__}: {exc}"
                            self.wallpaper_publisher.status = self.wallpaper_publisher.error
                    elif event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
                        self.toggle_borderless_preview()
                    elif event.type == pygame.KEYDOWN and event.key == pygame.K_TAB:
                        if self.dpg_studio is None:
                            try:
                                from core.dpg_studio import DearPyGuiStudio
                                candidate=DearPyGuiStudio(self)
                                if candidate.create():self.dpg_studio=candidate;self.studio_menu.open=False
                                else:self.studio_menu.toggle()
                            except Exception:self.studio_menu.toggle()
                        elif self.dpg_studio.created:
                            self.dpg_studio.toggle();self.studio_menu.open=False
                    elif event.type == pygame.MOUSEWHEEL and self.studio_menu.open and self.studio_menu.rect.collidepoint(pygame.mouse.get_pos()):
                        event_consumed=True
                        self.studio_menu.scroll_by(event.y)
                    elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.studio_menu.open and self.studio_menu.rect.collidepoint(event.pos):
                        event_consumed=True
                        action=self.studio_menu.hit_test(event.pos)
                        if action is not None:
                            self._studio_action(action)
                    elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 3 and self.studio_menu.open and self.studio_menu.rect.collidepoint(event.pos):
                        event_consumed=True
                        if self.studio_menu.tab==4:
                            action=self.studio_menu.hit_test(event.pos)
                            if action is not None and action[0] in ("gallery_load","gallery_delete"):
                                self._studio_action(("gallery_delete",action[1]))
                    elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                        self.mouse_dragging = True
                        self.mouse_position = (int(event.pos[0]*self.w/max(1,self.screen.get_width())),int(event.pos[1]*self.h/max(1,self.screen.get_height())))
                    elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                        self.mouse_dragging = False
                        event_consumed=bool(self.studio_menu.open and self.studio_menu.rect.collidepoint(event.pos))
                    elif event.type == pygame.MOUSEMOTION:
                        self.mouse_position = (int(event.pos[0]*self.w/max(1,self.screen.get_width())),int(event.pos[1]*self.h/max(1,self.screen.get_height())))
                        if self.mouse_dragging:
                            dx, dy = self.mouse_delta
                            self.mouse_delta = (dx + event.rel[0]*self.w/max(1,self.screen.get_width()), dy + event.rel[1]*self.h/max(1,self.screen.get_height()))
                    if self.active_scene is not None and not event_consumed:
                        if event.type!=pygame.KEYDOWN or event.key in (pygame.K_F12,pygame.K_a,pygame.K_g,pygame.K_1,pygame.K_2,pygame.K_3,pygame.K_4,pygame.K_5,pygame.K_6,pygame.K_7,pygame.K_8):
                            if not (event.type==pygame.MOUSEWHEEL and self.studio_menu.open and self.studio_menu.rect.collidepoint(pygame.mouse.get_pos())):
                                self.active_scene.handle_event(event)
                self._process_dpg_commands()
                self.step(dt)
                self.clean_capture=bool((self.wallpaper_publisher.state=="capturing" or self.global_exporter is not None) and self.settings.values.get("clean_export",True))
                if self.active_scene is not None:
                    self.active_scene.draw(self.scene_surface)
                else:
                    self.scene_surface.fill((0,0,0))
                color_theme=self.settings.values.get("color_theme","Orijinal (Temasız)")
                if self.current_image_path and type(self.active_scene).__name__!="WelcomeScene" and color_theme!="Orijinal (Temasız)":
                    try:
                        from core.color_lut import apply_lut
                        pixels=pygame.surfarray.array3d(self.scene_surface).transpose(1,0,2)
                        graded=apply_lut(pixels,color_theme)
                        pygame.surfarray.blit_array(self.scene_surface,graded.transpose(1,0,2))
                    except Exception as exc:self.hot_reload_error=f"Color LUT: {type(exc).__name__}: {exc}"
                v9_effects=self.settings.values.get("effects",{})
                active_v9=[name for name in ("Yağmurlu Pencere Camı","3D Derinlik Paralaksı","Bas Şok Dalgası","Sinematik VHS","Kavisli CRT","Renkli ASCII","Bayer Dithering","Ping-Pong Işık Tüneli") if v9_effects.get(name,False)]
                if active_v9 and self.current_image_path:
                    try:
                        from effects.v9_pipeline import V9ImagePipeline
                        if self.v9_pipeline is None:self.v9_pipeline=V9ImagePipeline()
                        frame=pygame.surfarray.array3d(self.scene_surface).transpose(1,0,2)
                        transformed=self.v9_pipeline.apply(frame,active_v9,pygame.time.get_ticks()/1000.0,float(self.stem_state.get("bass",0.0)))
                        pygame.surfarray.blit_array(self.scene_surface,transformed.transpose(1,0,2))
                    except Exception as exc:self.hot_reload_error=f"Image effects: {type(exc).__name__}: {exc}"
                if v9_effects.get("GPU Shader",False) and self.current_image_path:
                    try:
                        if self.gpu_shader is None:
                            from effects.shaders import ShaderPipeline
                            self.gpu_shader=ShaderPipeline()
                        if self.gpu_shader.available:self.gpu_shader.apply(self.scene_surface)
                        else:
                            from effects.v9_pipeline import bloom
                            frame=pygame.surfarray.array3d(self.scene_surface).transpose(1,0,2)
                            fallback=bloom(frame)
                            pygame.surfarray.blit_array(self.scene_surface,fallback.transpose(1,0,2))
                    except Exception as exc:self.hot_reload_error=f"GPU Shader: {type(exc).__name__}: {exc}"
                if self.active_scene is not None and getattr(self.active_scene,'recording',False):
                    exporter=getattr(self.active_scene,'exporter',None)
                    if exporter is not None:
                        duration=self.settings.values.get('duration','12s')
                        target={'12s':12,'20s':20,'30s':30,'60s':60}.get(duration,0)
                        percent=min(99,int(exporter.frames/max(1,target*exporter.fps)*100)) if target else 0
                        label=self._publisher_font.render(f'Rendering: {percent:02d}%',True,(100,245,220))
                        self.scene_surface.blit(label,(self.w-label.get_width()-18,18))
                if type(self.active_scene).__name__ not in ("MasterShowcase","ASCIIEyeScene"):
                    tint=pygame.Surface(self.scene_surface.get_size(),pygame.SRCALPHA).convert_alpha()
                    tint.fill((*self.theme_manager.current["primary"],18))
                    self.scene_surface.blit(tint,(0,0))
                if type(self.active_scene).__name__ not in ("MasterShowcase","ASCIIEyeScene"):self.plugin_manager.draw(self.scene_surface)
                if type(self.active_scene).__name__!="ASCIIEyeScene":self._draw_atmosphere(self.scene_surface,dt)
                is_master=type(self.active_scene).__name__=="MasterShowcase" if self.active_scene is not None else False
                clean_hud=bool(self.settings.values.get("clean_export",True) and (self.clean_capture or (self.active_scene is not None and getattr(self.active_scene,"recording",False)) or self.global_exporter is not None))
                if not is_master and type(self.active_scene).__name__!="ASCIIEyeScene" and self.settings.values.get("watermark",True) and not clean_hud:
                    mark=self._publisher_font.render("Engine by Phlox",True,(150,190,205))
                    mark.set_alpha(125)
                    self.scene_surface.blit(mark,(self.w-mark.get_width()-16,self.h-28))
                effects=self.settings.values.get("effects",{})
                if effects.get("VHS Glitch",False) and not is_master and type(self.active_scene).__name__!="ASCIIEyeScene":
                    self.post.trigger_glitch(1)
                    self.post.apply_vhs_glitch(self.scene_surface)
                if effects.get("Bayer Dithering",False) and not is_master and type(self.active_scene).__name__!="ASCIIEyeScene":
                    palette=getattr(getattr(self.active_scene,"theme",None),"current",{}).get("palette",((0,0,0),(70,180,210),(245,245,255)))
                    self.post.apply_bayer_dither(self.scene_surface,palette,22)
                if effects.get("CRT Çizgileri",False) and not is_master and type(self.active_scene).__name__!="ASCIIEyeScene":self.post.apply_crt(self.scene_surface)
                if effects.get("Ping-Pong Tünel",False) and not is_master and type(self.active_scene).__name__!="ASCIIEyeScene":self.post.apply_feedback(self.scene_surface,True)
                if self.global_exporter is not None:
                    try:
                        self.global_exporter.write(self.scene_surface)
                        duration=self.settings.values.get("duration","12s")
                        target={"12s":12,"20s":20,"30s":30,"60s":60}.get(duration,0)
                        if target and self.global_exporter.frames>=target*self.global_exporter.fps:
                            self.global_exporter.close()
                            self.global_exporter=None
                    except Exception as exc:
                        try:self.global_exporter.close()
                        except Exception:pass
                        self.global_exporter=None
                        self.hot_reload_error=f"MP4: {type(exc).__name__}: {exc}"
                self.wallpaper_publisher.capture(self.scene_surface,dt)
                if self.studio_menu.open and self.studio_menu.tab==4:
                    self._gallery_frame=self.scene_surface.copy()
                self.screen.fill((0,0,0))
                if self.scene_surface.get_size()==self.screen.get_size():
                    self.screen.blit(self.scene_surface,(0,0))
                else:
                    pygame.transform.smoothscale(self.scene_surface,self.screen.get_size(),self._present_surface)
                    self.screen.blit(self._present_surface,(0,0))
                gallery_rows=self.gallery_entries if self.studio_menu.tab==4 else None
                self.studio_menu.draw(self.screen,self.settings.values,self.plugin_manager.snapshot(),gallery_rows)
                publish_state = self.wallpaper_publisher.poll()
                recording_active=self.global_exporter is not None or publish_state["state"] in ("capturing","processing") or bool(self.active_scene is not None and getattr(self.active_scene,"recording",False))
                if recording_active:
                    if self._recording_started_at is None:self._recording_started_at=pygame.time.get_ticks()
                    elapsed=max(0,(pygame.time.get_ticks()-self._recording_started_at)//1000)
                    label=self._publisher_font.render(f"● KAYIT DEVAM EDİYOR   {elapsed//60:02d}:{elapsed%60:02d}",True,(255,78,88))
                    panel=pygame.Surface((label.get_width()+24,label.get_height()+12),pygame.SRCALPHA).convert_alpha();panel.fill((24,5,12,210))
                    self.screen.blit(panel,(self.screen.get_width()-panel.get_width()-16,14));self.screen.blit(label,(self.screen.get_width()-panel.get_width()-4,20))
                if self.dpg_studio is not None and self.dpg_studio.created:self.dpg_studio.render()
                if publish_state["state"] in ("capturing", "processing", "complete", "error"):
                    label = self._publisher_font.render(f"WALLPAPER {publish_state.get('progress',0):02d}%  " + publish_state["status"][:80], True, (110, 245, 225))
                    panel = pygame.Surface((min(self.screen.get_width() - 20, label.get_width() + 24), 34), pygame.SRCALPHA).convert_alpha()
                    panel.fill((2, 8, 18, 190))
                    self.screen.blit(panel, (10, self.screen.get_height() - 44))
                    self.screen.blit(label, (20, self.screen.get_height() - 37))
                pygame.display.flip()
                self.frame_count += 1
        finally:
            if self.active_scene is not None:
                self.active_scene.on_exit()
            if self.global_exporter is not None:
                try:self.global_exporter.close()
                except Exception:pass
                self.global_exporter=None
            self.wallpaper_publisher.close(wait=True)
            if self.dpg_studio is not None:self.dpg_studio.close()
            if self.gpu_shader is not None:self.gpu_shader.close()
            try:
                self.settings.save()
            except OSError:
                pass
            pygame.quit()
