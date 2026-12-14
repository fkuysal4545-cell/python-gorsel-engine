import numpy as np

VERTEX = """#version 330
in vec2 in_pos;
out vec2 uv;
void main() {
    uv = vec2(in_pos.x * 0.5 + 0.5, 1.0 - (in_pos.y * 0.5 + 0.5));
    gl_Position = vec4(in_pos, 0.0, 1.0);
}
"""

COMMON = """
uniform sampler2D sourceTex;
uniform float iTime;
uniform vec2 iResolution;
in vec2 uv;
out vec4 fragColor;
float hash21(vec2 p) {
    p = fract(p * vec2(123.34, 456.21));
    p += dot(p, p + 45.32);
    return fract(p.x * p.y);
}
float noise2(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash21(i), hash21(i + vec2(1,0)), f.x),
               mix(hash21(i + vec2(0,1)), hash21(i + vec2(1,1)), f.x), f.y);
}
"""

FRAGMENTS = {
    "Snowfall": COMMON + """
void main() {
    vec3 base = texture(sourceTex, uv).rgb;
    vec2 p = uv * vec2(34.0, 22.0);
    float flakes = 0.0;
    for (int i=0; i<3; i++) {
        float fi=float(i);
        vec2 q=p*(0.55+fi*0.33);
        q.y += iTime*(0.55+fi*0.27);
        q.x += sin(q.y*0.7+fi*4.0)*0.6;
        vec2 cell=floor(q), f=fract(q)-0.5;
        float rnd=hash21(cell+fi*17.0);
        vec2 d=f-vec2((rnd-0.5)*0.65,0.0);
        float r=mix(0.025,0.09,rnd);
        flakes += (1.0-smoothstep(r,r+0.025,length(d)))*mix(0.35,0.9,rnd);
    }
    fragColor=vec4(mix(base,vec3(0.78,0.88,1.0),clamp(flakes,0.0,0.72)),1.0);
}
""",
    "Rainier Mood": COMMON + """
void main() {
    vec3 c=texture(sourceTex,uv).rgb;
    float cloud=noise2(uv*vec2(5.0,3.0)+vec2(iTime*0.025,-iTime*0.018));
    float haze=smoothstep(0.18,0.92,cloud)*(1.0-uv.y)*0.22;
    float vignette=1.0-smoothstep(0.25,0.92,length((uv-0.5)*vec2(0.9,1.0)));
    vec2 rainUV=uv*vec2(115.0,42.0);
    rainUV.y+=iTime*8.5;
    vec2 cell=floor(rainUV);
    vec2 local=fract(rainUV);
    float seed=hash21(cell);
    float streak=step(0.91,seed)*(1.0-smoothstep(0.012,0.045,abs(local.x-0.5)))*(1.0-smoothstep(0.12,0.92,local.y));
    float rain=streak*(0.35+0.65*hash21(cell+17.0));
    c=mix(c,c*vec3(0.48,0.62,0.78)+vec3(0.025,0.045,0.075),0.34+haze);
    c+=vec3(0.12,0.19,0.26)*haze+vec3(0.28,0.39,0.52)*rain*0.42;
    c*=mix(0.68,1.0,vignette);
    fragColor=vec4(c,1.0);
}
""",
    "Matrix Rain": COMMON + """
void main() {
    vec3 base=texture(sourceTex,uv).rgb;
    vec2 grid=uv*vec2(iResolution.x/13.0,iResolution.y/17.0);
    float col=floor(grid.x);
    float row=grid.y+iTime*(2.2+hash21(vec2(col,3.0))*5.0);
    float head=fract(row*0.085+hash21(vec2(col,7.0)));
    float glyph=step(0.83,hash21(vec2(floor(grid.x),floor(row))));
    float trail=pow(max(0.0,1.0-head),3.0)*glyph;
    float glow=trail*step(0.12,noise2(vec2(grid.x*0.8,row*0.2)));
    vec3 green=vec3(0.12,1.0,0.36)*glow*0.85;
    fragColor=vec4(base*(1.0-glow*0.35)+green,1.0);
}
""",
    "God Rays": COMMON + """
void main() {
    vec3 base=texture(sourceTex,uv).rgb;
    vec2 lightPos=vec2(0.5+0.16*sin(iTime*0.17),0.18);
    vec2 delta=(uv-lightPos);
    float angle=atan(delta.y,delta.x);
    float beams=pow(max(0.0,cos(angle*11.0+iTime*0.08)),22.0);
    float radial=1.0-smoothstep(0.08,0.95,length(delta));
    float shafts=beams*radial*(0.35+0.65*noise2(uv*vec2(7.0,2.0)+iTime*0.04));
    vec3 color=vec3(1.0,0.78,0.42)*shafts*0.48;
    fragColor=vec4(base+color,1.0);
}
""",

}

class AtmosphereShaders:
    MODES = tuple(FRAGMENTS)

    def __init__(self):
        self.ctx = None
        self.programs = {}
        self.buffer = None
        self.vaos = {}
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
            self.buffer = self.ctx.buffer(np.array([-1,-1,1,-1,-1,1,1,1], dtype="f4").tobytes())
            for name, fragment in FRAGMENTS.items():
                program = self.ctx.program(vertex_shader=VERTEX, fragment_shader="#version 330\n" + fragment)
                program["sourceTex"].value = 0
                self.programs[name] = program
                self.vaos[name] = self.ctx.vertex_array(program, [(self.buffer, "2f", "in_pos")])
            self.available = True
        except Exception as exc:
            self.error = f"{type(exc).__name__}: {exc}"
            self.close()

    def _targets(self, size):
        if self.size == size and self.texture is not None:
            return
        if self.framebuffer is not None:
            self.framebuffer.release()
        if self.texture is not None:
            self.texture.release()
        self.texture = self.ctx.texture(size, 3, dtype="f1")
        self.texture.filter = (self.moderngl.LINEAR, self.moderngl.LINEAR)
        self.texture.repeat_x = False
        self.texture.repeat_y = False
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
            self.texture.write(source.tobytes())
            self.texture.use(location=0)
            self.framebuffer.use()
            program = self.programs[mode]
            program["iTime"].value = float(time_value)
            try:
                program["iResolution"].value = (float(width), float(height))
            except KeyError:
                pass
            self.vaos[mode].render(mode=self.moderngl.TRIANGLE_STRIP)
            pixels = np.frombuffer(self.framebuffer.read(components=3), dtype=np.uint8)
            return pixels.reshape(height, width, 3)[::-1].copy()
        except Exception as exc:
            self.error = f"{type(exc).__name__}: {exc}"
            self.available = False
            return source.copy()

    def close(self):
        for resource in list(self.vaos.values()) + list(self.programs.values()) + [self.framebuffer, self.texture, self.buffer, self.ctx]:
            if resource is not None:
                try:
                    resource.release()
                except Exception:
                    pass
        self.vaos.clear()
        self.programs.clear()
        self.framebuffer = self.texture = self.buffer = self.ctx = None
        self.size = None
        self.available = False
