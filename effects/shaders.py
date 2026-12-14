import numpy as np
import pygame

VERTEX_SHADER = """#version 330
in vec2 in_position;
in vec2 in_uv;
out vec2 uv;
void main() {
    uv = vec2(in_uv.x, 1.0 - in_uv.y);
    gl_Position = vec4(in_position, 0.0, 1.0);
}
"""

FRAGMENT_SHADER = """#version 330
uniform sampler2D source_texture;
uniform vec2 texel;
uniform float curvature;
uniform float bloom_strength;
in vec2 uv;
out vec4 fragColor;
void main() {
    vec2 p = uv * 2.0 - 1.0;
    p *= 1.0 + curvature * dot(p, p);
    vec2 q = p * 0.5 + 0.5;
    if (any(lessThan(q, vec2(0.0))) || any(greaterThan(q, vec2(1.0)))) {
        fragColor = vec4(0.0, 0.0, 0.0, 1.0);
        return;
    }
    vec3 base = texture(source_texture, q).rgb;
    vec3 bloom = vec3(0.0);
    float weights[5] = float[5](0.06136, 0.24477, 0.38774, 0.24477, 0.06136);
    for (int y = -2; y <= 2; ++y) {
        for (int x = -2; x <= 2; ++x) {
            vec3 sample_color = texture(source_texture, clamp(q + vec2(x,y) * texel * 2.0, 0.0, 1.0)).rgb;
            vec3 bright = max(sample_color - vec3(0.68), vec3(0.0));
            bloom += bright * weights[x+2] * weights[y+2];
        }
    }
    vec3 result = base + bloom * bloom_strength * 2.2;
    float vignette = 1.0 - 0.16 * smoothstep(0.45, 1.35, length(p));
    fragColor = vec4(result * vignette, 1.0);
}
"""

class ShaderPipeline:
    def __init__(self, curvature=0.08, bloom_strength=0.45):
        self.ctx = None
        self.program = None
        self.vao = None
        self.available = False
        self.error = None
        self.curvature = float(curvature)
        self.bloom_strength = float(bloom_strength)
        self._resources = []
        try:
            import moderngl
            try:
                self.ctx = moderngl.create_standalone_context(require=330, backend="egl")
            except Exception:
                self.ctx = moderngl.create_standalone_context(require=330)
            self.program = self.ctx.program(vertex_shader=VERTEX_SHADER, fragment_shader=FRAGMENT_SHADER)
            vertices = np.array([
                -1, -1, 0, 0,  1, -1, 1, 0,
                -1,  1, 0, 1,  1,  1, 1, 1
            ], dtype="f4")
            buffer = self.ctx.buffer(vertices.tobytes())
            self.vao = self.ctx.vertex_array(self.program, [(buffer, "2f 2f", "in_position", "in_uv")])
            self._resources.extend([buffer, self.vao, self.program])
            self.available = True
        except Exception as exc:
            self.error = f"{type(exc).__name__}: {exc}"
            self.close()

    def apply(self, surface):
        if not self.available or self.ctx is None:
            return surface
        texture = framebuffer = None
        try:
            w, h = surface.get_size()
            pixels = np.transpose(pygame.surfarray.array3d(surface), (1, 0, 2))
            texture = self.ctx.texture((w, h), 3, np.ascontiguousarray(pixels).tobytes(), alignment=1)
            texture.filter = (self.ctx.LINEAR, self.ctx.LINEAR)
            framebuffer = self.ctx.simple_framebuffer((w, h), components=3)
            framebuffer.use()
            self.ctx.viewport = (0, 0, w, h)
            texture.use(location=0)
            self.program["source_texture"].value = 0
            self.program["texel"].value = (1.0 / w, 1.0 / h)
            self.program["curvature"].value = self.curvature
            self.program["bloom_strength"].value = self.bloom_strength
            self.vao.render(mode=self.ctx.TRIANGLE_STRIP)
            raw = framebuffer.read(components=3, alignment=1)
            image = np.frombuffer(raw, dtype=np.uint8).reshape(h, w, 3)[::-1]
            pygame.surfarray.blit_array(surface, np.transpose(image, (1, 0, 2)).copy())
        except Exception as exc:
            self.error = f"render: {type(exc).__name__}: {exc}"
            self.available = False
        finally:
            if framebuffer is not None:
                framebuffer.release()
            if texture is not None:
                texture.release()
        return surface

    def close(self):
        for resource in reversed(self._resources):
            try:
                resource.release()
            except Exception:
                pass
        self._resources.clear()
        if self.ctx is not None:
            try:
                self.ctx.release()
            except Exception:
                pass
        self.ctx = None
        self.available = False
