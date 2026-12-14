import numpy as np

RAINDROP_FRAG = """#version 330
uniform sampler2D iChannel0;
uniform float iTime;
uniform vec2 iResolution;
in vec2 uv;
out vec4 fragColor;

vec2 rainLayer(vec2 p, float t, float scale) {
    vec2 a = vec2(3.0, 1.0);
    vec2 st = p * a * scale;
    vec2 id = floor(st);
    st.y += t * 0.25;
    float n = fract(sin(dot(id, vec2(127.1, 311.7))) * 43758.5453);
    st.y += n;
    id = floor(st);
    vec2 gv = fract(st) - 0.5;
    float x = (fract(sin(dot(id, vec2(41.1, 289.7))) * 43758.5453) - 0.5) * 0.6;
    float y = -sin(t * 2.0 + n * 6.28) * 0.35;
    vec2 dropPos = (gv - vec2(x, y)) / a;
    float d = length(dropPos);
    float drop = 1.0 - smoothstep(0.01, 0.06, d);
    return dropPos * drop * 0.18;
}

void main() {
    vec2 offset = rainLayer(uv, iTime, 6.0) + rainLayer(uv + 0.37, iTime * 1.15, 11.0);
    fragColor = texture(iChannel0, clamp(uv + offset, 0.001, 0.999));
}
"""


class RainDropGlass:
    def __init__(self):
        self.time = 0.0
        self.ctx = None
        self.program = None
        self.buffer = None
        self.vao = None
        self.texture = None
        self.framebuffer = None
        self.size = None
        self.available = False
        self.error = None
        self.moderngl = None
        try:
            import moderngl
            self.moderngl = moderngl
            self.ctx = moderngl.create_standalone_context(require=330)
            vertex = """#version 330
in vec2 in_pos;
out vec2 uv;
void main() {
    uv = vec2(in_pos.x * 0.5 + 0.5, 1.0 - (in_pos.y * 0.5 + 0.5));
    gl_Position = vec4(in_pos, 0.0, 1.0);
}
"""
            self.program = self.ctx.program(vertex_shader=vertex, fragment_shader=RAINDROP_FRAG)
            self.buffer = self.ctx.buffer(np.array([-1,-1,1,-1,-1,1,1,1], dtype="f4").tobytes())
            self.vao = self.ctx.vertex_array(self.program, [(self.buffer, "2f", "in_pos")])
            self.program["iChannel0"].value = 0
            self.available = True
        except Exception as exc:
            self.error = f"{type(exc).__name__}: {exc}"
            self.close()

    def _ensure_targets(self, size):
        if self.size == size and self.texture is not None and self.framebuffer is not None:
            return
        if self.framebuffer is not None:
            self.framebuffer.release()
        if self.texture is not None:
            self.texture.release()
        width, height = size
        self.texture = self.ctx.texture(size, 3, dtype="f1")
        self.texture.filter = (self.moderngl.LINEAR, self.moderngl.LINEAR)
        self.texture.repeat_x = False
        self.texture.repeat_y = False
        self.framebuffer = self.ctx.simple_framebuffer(size, components=3)
        self.size = size

    def render(self, frame_rgb, time_value=0.0):
        source = np.ascontiguousarray(np.asarray(frame_rgb)[..., :3], dtype=np.uint8)
        if source.ndim != 3 or source.shape[2] != 3:
            raise ValueError("frame_rgb must be an HxWx3 RGB array")
        if not self.available:
            return source.copy()
        height, width = source.shape[:2]
        try:
            self._ensure_targets((width, height))
            self.texture.write(source.tobytes())
            self.texture.use(location=0)
            self.framebuffer.use()
            self.program["iTime"].value = float(time_value)
            try:
                self.program["iResolution"].value = (float(width), float(height))
            except KeyError:
                pass
            self.vao.render(mode=self.moderngl.TRIANGLE_STRIP)
            result = np.frombuffer(self.framebuffer.read(components=3), dtype=np.uint8)
            return result.reshape(height, width, 3)[::-1].copy()
        except Exception as exc:
            self.error = f"{type(exc).__name__}: {exc}"
            self.available = False
            return source.copy()

    def close(self):
        for resource in (self.framebuffer, self.texture, self.vao, self.buffer, self.program, self.ctx):
            if resource is not None:
                try:
                    resource.release()
                except Exception:
                    pass
        self.framebuffer = self.texture = self.vao = self.buffer = self.program = self.ctx = None
        self.size = None
        self.available = False
