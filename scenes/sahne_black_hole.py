import io
import urllib.request
from pathlib import Path

import numpy as np
import pygame
from scenes.source_adapters import window_to_native
from PIL import Image
from core.engine import Scene

VERTEX_SHADER = """#version 330
in vec2 in_pos;
void main() {
    gl_Position = vec4(in_pos, 0.0, 1.0);
}
"""

SOURCE_PATH = Path(__file__).resolve().parent.parent / "effects" / "shaders" / "black_hole_set111_original.glsl"
TEXTURE_URL = "https://www.shadertoy.com/media/a/e6e5631ce1237ae4c05b3563eda686400a401df4548d0f9fad40ecac1659c46c.jpg"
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

    def _load_original_texture(self):
        cache = Path.home() / ".cache" / "phlox" / "set111_iChannel0.jpg"
        image = None
        if cache.is_file():
            try:
                image = Image.open(cache).convert("RGB")
            except Exception:
                image = None
        if image is None:
            try:
                request = urllib.request.Request(TEXTURE_URL, headers={"User-Agent": "PhloxVisualStudio/10.0"})
                with urllib.request.urlopen(request, timeout=6) as response:
                    raw = response.read()
                image = Image.open(io.BytesIO(raw)).convert("RGB")
                cache.parent.mkdir(parents=True, exist_ok=True)
                cache.write_bytes(raw)
            except Exception as exc:
                self.texture_error = f"Original Shadertoy iChannel0 unavailable: {type(exc).__name__}: {exc}"
                image = Image.new("RGB", (1, 1), (0, 0, 0))
        image = image.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        return self.ctx.texture(image.size, 3, image.tobytes())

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
