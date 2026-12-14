from pathlib import Path

import numpy as np
import pygame
from scenes.source_adapters import window_to_native
from core.engine import Scene

VERTEX_SHADER = """#version 330
in vec2 in_pos;
void main() {
    gl_Position = vec4(in_pos, 0.0, 1.0);
}
"""

SOURCE_PATH = Path(__file__).resolve().parent.parent / "effects" / "shaders" / "black_hole_set111_original.glsl"
BLACK_HOLE_FRAGMENT = """#version 330
uniform vec3 iResolution;
uniform float iTime;
uniform vec4 iMouse;
uniform sampler2D iChannel0;
out vec4 fragColor;
""" + SOURCE_PATH.read_text(encoding="utf-8") + """
void main() {
    mainImage(fragColor, gl_FragCoord.xy);
}
"""


class BlackHoleScene(Scene):
    native_size = (960, 540)
    source_path = SOURCE_PATH

    def __init__(self, engine):
        super().__init__(engine)
        self.time = 0.0
        self.mouse = (engine.w * 0.5, engine.h * 0.5)
        self.ctx = self.program = self.buffer = self.vao = None
        self.texture = None
        self.available = False
        self.error = None
        self.texture_error = None
        try:
            import moderngl
            self.moderngl = moderngl
            self.ctx = moderngl.create_standalone_context(require=330)
            self.program = self.ctx.program(vertex_shader=VERTEX_SHADER, fragment_shader=BLACK_HOLE_FRAGMENT)
            self.buffer = self.ctx.buffer(np.array([-1,-1,1,-1,-1,1,1,1], dtype="f4").tobytes())
            self.vao = self.ctx.vertex_array(self.program, [(self.buffer, "2f", "in_pos")])
            self.texture = self._load_original_texture()
            self.texture.use(location=0)
            self.program["iChannel0"].value = 0
            self.available = True
        except Exception as exc:
            self.error = f"{type(exc).__name__}: {exc}"
            self.close()

    @staticmethod
    def _noise_texture_array(seed=111, size=256):
        rng = np.random.default_rng(seed)
        result = np.zeros((size, size, 3), dtype=np.float32)
        weights = (0.42, 0.25, 0.15, 0.09, 0.055, 0.035)
        for channel in range(3):
            channel_noise = np.zeros((size, size), dtype=np.float32)
            total = 0.0
            for octave, weight in zip((4, 8, 16, 32, 64, 128), weights):
                grid = rng.random((octave, octave), dtype=np.float32)
                axis = np.linspace(0, octave - 1, size, dtype=np.float32)
                lower = np.floor(axis).astype(np.int32)
                upper = np.minimum(lower + 1, octave - 1)
                blend = axis - lower
                horizontal = grid[:, lower] * (1.0 - blend)[None, :] + grid[:, upper] * blend[None, :]
                vertical = horizontal[lower, :] * (1.0 - blend)[:, None] + horizontal[upper, :] * blend[:, None]
                channel_noise += vertical * weight
                total += weight
            result[..., channel] = channel_noise / max(total, 1e-8)
        result = np.clip(result * 255.0, 0, 255).astype(np.uint8)
        return np.ascontiguousarray(result[::-1])

    def _load_original_texture(self):
        noise = self._noise_texture_array()
        self.texture_error = "Using deterministic NumPy-generated iChannel0 noise; no network access."
        return self.ctx.texture((noise.shape[1], noise.shape[0]), 3, noise.tobytes())

    def update(self, dt):
        self.time += min(0.05, max(0.0, float(dt)))

    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            self.mouse = window_to_native(self.engine, event.pos, self.native_size)
            self.mouse = (self.mouse[0], float(self.native_size[1] - self.mouse[1]))

    def draw(self, surface):
        if not self.available:
            surface.fill((0, 0, 0))
            return
        framebuffer = None
        try:
            width, height = surface.get_size()
            framebuffer = self.ctx.simple_framebuffer((width, height), components=3)
            framebuffer.use()
            self.texture.use(location=0)
            for uniform, value in (("iResolution", (float(width), float(height), 1.0)), ("iTime", self.time), ("iMouse", (self.mouse[0], self.mouse[1], 0.0, 0.0))):
                try:
                    self.program[uniform].value = value
                except KeyError:
                    pass
            self.vao.render(mode=self.moderngl.TRIANGLE_STRIP)
            frame = np.frombuffer(framebuffer.read(components=3), dtype=np.uint8).reshape(height, width, 3)[::-1].copy()
            pygame.surfarray.blit_array(surface, frame.transpose(1, 0, 2))
        except Exception as exc:
            self.error = f"{type(exc).__name__}: {exc}"
            self.available = False
            surface.fill((0, 0, 0))
        finally:
            if framebuffer is not None:
                framebuffer.release()

    def close(self):
        for resource in (self.vao, self.buffer, self.program, self.texture, self.ctx):
            if resource is not None:
                try:
                    resource.release()
                except Exception:
                    pass
        self.vao = self.buffer = self.program = self.texture = self.ctx = self.moderngl = None
        self.available = False

    def on_exit(self):
        self.close()
