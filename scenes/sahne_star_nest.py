import numpy as np
import pygame
from scenes.source_adapters import window_to_native
from pathlib import Path
from core.engine import Scene

VERTEX_SHADER = """#version 330
in vec2 in_pos;
void main() {
    gl_Position = vec4(in_pos, 0.0, 1.0);
}
"""

SOURCE_PATH = Path(__file__).resolve().parent.parent / "effects" / "shaders" / "star_nest_original.glsl"
STAR_NEST_FRAGMENT = """#version 330
uniform vec3 iResolution;
uniform float iTime;
uniform vec4 iMouse;
out vec4 fragColor;
""" + SOURCE_PATH.read_text(encoding="utf-8") + """
void main() {
    mainImage(fragColor, gl_FragCoord.xy);
}
"""


class StarNestScene(Scene):
    native_size = (960, 540)
    source_path = SOURCE_PATH

    def __init__(self, engine):
        super().__init__(engine)
        self.time = 0.0
        self.mouse = (0.0, 0.0)
        self.ctx = None
        self.program = None
        self.buffer = None
        self.vao = None
        self.available = False
        self.error = None
        try:
            import moderngl
            self.moderngl = moderngl
            self.ctx = moderngl.create_standalone_context(require=330)
            self.program = self.ctx.program(vertex_shader=VERTEX_SHADER, fragment_shader=STAR_NEST_FRAGMENT)
            self.buffer = self.ctx.buffer(np.array([-1,-1,1,-1,-1,1,1,1], dtype="f4").tobytes())
            self.vao = self.ctx.vertex_array(self.program, [(self.buffer, "2f", "in_pos")])
            self.available = True
        except Exception as exc:
            self.error = f"{type(exc).__name__}: {exc}"
            self.close()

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
        for resource in (self.vao, self.buffer, self.program, self.ctx):
            if resource is not None:
                try:
                    resource.release()
                except Exception:
                    pass
        self.vao = self.buffer = self.program = self.ctx = self.moderngl = None
        self.available = False

    def on_exit(self):
        self.close()
