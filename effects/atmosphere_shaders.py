import numpy as np

VERTEX = """#version 330
in vec2 in_pos;
void main() {
    gl_Position = vec4(in_pos, 0.0, 1.0);
}
"""

FRAGMENTS = {
    "Rainier Mood Yağmur": """#version 330
uniform float iTime;
uniform vec2 iResolution;
out vec4 fragColor;
float hash(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453123); }
void main(){
    vec2 uv = gl_FragCoord.xy / iResolution.xy;
    vec3 col = vec3(0.0);
    for(int i=0; i<3; i++){
        float fi = float(i) + 1.0;
        vec2 st = uv * vec2(18.0 * fi, 2.2 * fi);
        st.y += iTime * (2.6 + fi * 0.9);
        st.x += st.y * 0.14;
        vec2 id = floor(st);
        vec2 f = fract(st);
        float h = hash(id + fi * 17.0);
        if(h > 0.78){
            float line = smoothstep(0.08, 0.0, abs(f.x - 0.5)) * smoothstep(0.0, 0.4, f.y) * smoothstep(1.0, 0.5, f.y);
            col += vec3(0.45, 0.65, 0.95) * line * (0.45 / fi);
        }
    }
    fragColor = vec4(col, 1.0);
}
""",
    "Depth Snowfall": """#version 330
uniform float iTime;
uniform vec2 iResolution;
out vec4 fragColor;
float hash(vec2 p){ return fract(sin(dot(p, vec2(41.1,289.7)))*43758.5453); }
void main(){
    vec2 uv = gl_FragCoord.xy / iResolution.xy;
    vec3 col = vec3(0.0);
    for(int i=0; i<4; i++){
        float fi = float(i) + 1.0;
        vec2 st = uv * vec2(14.0 * fi, 9.0 * fi);
        st.y += iTime * (0.45 + fi * 0.22);
        st.x += sin(iTime * 0.8 + st.y * 1.5) * 0.35;
        vec2 id = floor(st);
        vec2 f = fract(st) - 0.5;
        float h = hash(id + fi * 31.0);
        if(h > 0.72){
            float d = length(f);
            float flake = smoothstep(0.16, 0.02, d);
            col += vec3(0.85, 0.92, 1.0) * flake * (0.55 / fi);
        }
    }
    fragColor = vec4(col, 1.0);
}
""",
    "Matrix Rain": """#version 330
uniform float iTime;
uniform vec2 iResolution;
out vec4 fragColor;
float hash(float n){ return fract(sin(n)*43758.5453); }
void main(){
    vec2 uv = gl_FragCoord.xy / iResolution.xy;
    float cols = 64.0;
    float colId = floor(uv.x * cols);
    float speed = 0.35 + hash(colId) * 0.75;
    float y = fract(uv.y + iTime * speed + hash(colId * 3.1));
    float head = smoothstep(0.96, 1.0, y);
    float tail = pow(y, 8.0) * step(0.15, fract(uv.y * 45.0));
    vec3 col = vec3(0.05, 0.95, 0.28) * tail + vec3(0.75, 1.0, 0.8) * head;
    fragColor = vec4(col * 0.65, 1.0);
}
"""
}

class AtmosphereShaders:
    MODES = tuple(FRAGMENTS)

    def __init__(self):
        self.ctx = None
        self.programs = {}
        self.buffer = None
        self.vaos = {}
        self.framebuffer = None
        self.size = None
        self.available = False
        self.error = None
        self.moderngl = None
        try:
            import moderngl
            self.moderngl = moderngl
            self.ctx = moderngl.create_standalone_context(require=330)
            self.buffer = self.ctx.buffer(np.array([-1,-1,1,-1,-1,1,1,1], dtype="f4").tobytes())
            for name, fragment in FRAGMENTS.items():
                program = self.ctx.program(vertex_shader=VERTEX, fragment_shader=fragment)
                self.programs[name] = program
                self.vaos[name] = self.ctx.vertex_array(program, [(self.buffer, "2f", "in_pos")])
            self.available = True
        except Exception as exc:
            self.error = f"{type(exc).__name__}: {exc}"
            self.close()

    def _targets(self, size):
        if self.size == size and self.framebuffer is not None:
            return
        if self.framebuffer is not None:
            self.framebuffer.release()
        self.framebuffer = self.ctx.simple_framebuffer(size, components=3)
        self.size = size

    def apply(self, frame_rgb, mode, time_value=0.0):
        source = np.ascontiguousarray(np.asarray(frame_rgb)[..., :3], dtype=np.uint8)
        if source.ndim != 3 or source.shape[2] != 3:
            raise ValueError("frame_rgb must be an HxWx3 RGB array")
        if not self.available or mode not in self.programs:
            return source.copy()
        height, width = source.shape[:2]
        try:
            self._targets((width, height))
            self.framebuffer.use()
            program = self.programs[mode]
            program["iTime"].value = float(time_value)
            program["iResolution"].value = (float(width), float(height))
            self.vaos[mode].render(mode=self.moderngl.TRIANGLE_STRIP)
            pixels = np.frombuffer(self.framebuffer.read(components=3), dtype=np.uint8)
            overlay = pixels.reshape(height, width, 3)[::-1].copy()
            return np.clip(source.astype(np.uint16) + overlay.astype(np.uint16), 0, 255).astype(np.uint8)
        except Exception as exc:
            self.error = f"{type(exc).__name__}: {exc}"
            self.available = False
            return source.copy()

    def close(self):
        resources = list(self.vaos.values()) + list(self.programs.values()) + [self.framebuffer, self.buffer, self.ctx]
        for resource in resources:
            if resource is not None:
                try:
                    resource.release()
                except Exception:
                    pass
        self.vaos.clear()
        self.programs.clear()
        self.framebuffer = self.buffer = self.ctx = None
        self.size = None
        self.available = False
