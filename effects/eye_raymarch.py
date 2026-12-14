import numpy as np
import pygame

VERTEX = """#version 330
in vec2 in_position;
out vec2 v_uv;
void main() {
    v_uv = in_position * 0.5 + 0.5;
    gl_Position = vec4(in_position, 0.0, 1.0);
}
"""

FRAGMENT = """#version 330
uniform vec2 resolution;
uniform float time;
uniform vec2 look;
uniform float blink;
uniform int style;
in vec2 v_uv;
out vec4 fragColor;

float sdEllipsoid(vec3 p, vec3 radii) {
    float k0 = length(p / radii);
    float k1 = length(p / (radii * radii));
    return k0 * (k0 - 1.0) / max(k1, 0.0001);
}
float sceneSdf(vec3 p) {
    return sdEllipsoid(p, vec3(1.0, 0.60, 0.34));
}
float raymarch(vec3 ro, vec3 rd) {
    float distanceTravelled = 0.0;
    for (int i = 0; i < 80; i++) {
        vec3 p = ro + rd * distanceTravelled;
        float distanceToScene = sceneSdf(p);
        if (distanceToScene < 0.001) return distanceTravelled;
        distanceTravelled += max(distanceToScene, 0.0005);
        if (distanceTravelled > 8.0) break;
    }
    return -1.0;
}
vec3 calcNormal(vec3 p) {
    const float e = 0.001;
    return normalize(vec3(
        sceneSdf(p + vec3(e,0,0)) - sceneSdf(p - vec3(e,0,0)),
        sceneSdf(p + vec3(0,e,0)) - sceneSdf(p - vec3(0,e,0)),
        sceneSdf(p + vec3(0,0,e)) - sceneSdf(p - vec3(0,0,e))
    ));
}

void main() {
    vec2 uv = (gl_FragCoord.xy * 2.0 - resolution) / resolution.y;
    vec3 ro = vec3(0.0, 0.0, 1.95);
    vec3 rd = normalize(vec3(uv, -1.75));
    vec3 color = vec3(0.012, 0.018, 0.032);
    float t = raymarch(ro, rd);
    if (t > 0.0) {
        vec3 p = ro + rd*t;
        vec3 n = calcNormal(p);
        float lid = 0.19 + 0.72*sqrt(max(0.0, 1.0-p.x*p.x));
        float aperture = 1.0-smoothstep(lid-0.025, lid+0.025, abs(p.y)+blink*0.82);
        vec2 iris_p = p.xy - look*0.19;
        float r = length(iris_p);
        float angle = atan(iris_p.y, iris_p.x);
        float iris_mask = 1.0-smoothstep(0.405,0.425,r);
        float fibers = 0.5+0.5*sin(angle*79.0 + r*175.0 + sin(angle*13.0)*2.7);
        float radial = 0.5+0.5*cos(r*112.0-fibers*4.0);
        float iris_light = 0.36 + 0.42*fibers + 0.22*radial;
        vec3 iris = mix(vec3(0.075,0.018,0.008),vec3(0.95,0.16,0.045),iris_light);
        float tomoe = 1.0-smoothstep(0.012,0.035,length(vec2(fract(angle*0.477+0.5)-0.5,r-0.265)));
        float ring_pattern = 1.0-smoothstep(0.012,0.035,abs(sin(r*92.0)));
        float star_pattern = (1.0-smoothstep(0.0,0.08,abs(sin(angle*4.0))))*(1.0-smoothstep(0.18,0.30,r));
        float matrix_pattern = step(0.78,fract(angle*23.0+r*37.0));
        if(style==1) iris=mix(iris,vec3(0.92,0.015,0.035),tomoe);
        else if(style==2) iris=mix(iris,vec3(0.95,0.025,0.12),star_pattern);
        else if(style==3) iris=mix(iris,vec3(0.52,0.18,0.95),ring_pattern);
        else if(style==4) iris=mix(iris,vec3(0.96,0.20,0.025),tomoe*0.8);
        else if(style==5) iris=mix(iris,vec3(0.12,0.95,0.42),matrix_pattern);
        else if(style==6) iris=mix(iris,vec3(0.92,0.72,1.0),star_pattern);
        else if(style==7) iris=mix(iris,vec3(1.0,0.55,0.12),ring_pattern);
        iris *= 0.72+0.28*cos(r*17.0);
        float pupil = 1.0-smoothstep(0.145,0.17,r);
        vec3 sclera = vec3(0.78,0.83,0.86);
        float veins = pow(max(0.0,sin(angle*21.0+p.x*35.0+p.y*8.0)),18.0);
        sclera -= vec3(0.12,0.035,0.025)*veins*smoothstep(0.34,0.62,r);
        vec3 eye = mix(sclera,iris,iris_mask);
        eye = mix(eye,vec3(0.003,0.002,0.006),pupil);
        float diffuse = max(dot(n,normalize(vec3(-0.42,0.62,0.78))),0.0);
        vec3 halfv = normalize(normalize(vec3(-0.42,0.62,0.78))-rd);
        float spec = pow(max(dot(n,halfv),0.0),72.0);
        float rim = pow(1.0-max(dot(n,normalize(-rd)),0.0),2.0);
        eye *= 0.36+0.64*diffuse;
        eye += vec3(0.95,0.88,0.72)*spec*0.85;
        eye += vec3(0.08,0.13,0.2)*rim*0.32;
        float catch1 = 1.0-smoothstep(0.035,0.055,length(p.xy-vec2(-0.22,0.28)));
        float catch2 = 1.0-smoothstep(0.018,0.03,length(p.xy-vec2(-0.12,0.36)));
        eye += vec3(1.0)*max(catch1*0.72,catch2);
        float lid_shadow = exp(-abs(abs(p.y)-lid)*18.0);
        eye *= aperture;
        eye *= 1.0-0.46*lid_shadow;
        color = mix(color,eye,aperture);
        vec3 lid_color = vec3(0.095,0.036,0.031);
        color = mix(color,lid_color,1.0-aperture*0.98);
    }
    float vignette = 1.0-smoothstep(0.55,1.45,length(uv));
    color *= vignette;
    color = pow(max(color,vec3(0.0)),vec3(0.92));
    fragColor = vec4(color,1.0);
}
"""

class EyeRaymarchRenderer:
    def __init__(self):
        self.ctx = None
        self.program = None
        self.vao = None
        self.available = False
        self.error = None
        self._buffer = None
        try:
            import moderngl
            try:
                self.ctx = moderngl.create_standalone_context(require=330, backend="egl")
            except Exception:
                self.ctx = moderngl.create_standalone_context(require=330)
            self.program = self.ctx.program(vertex_shader=VERTEX, fragment_shader=FRAGMENT)
            vertices = np.array([-1,-1, 1,-1, -1,1, 1,1], dtype="f4")
            self._buffer = self.ctx.buffer(vertices.tobytes())
            self.vao = self.ctx.vertex_array(self.program, [(self._buffer,"2f","in_position")])
            self.available = True
        except Exception as exc:
            self.error = f"{type(exc).__name__}: {exc}"
            self.close()

    def render(self, surface, time_value, look=(0.0,0.0), blink=0.0, style=0):
        if not self.available:
            return False
        width,height=surface.get_size()
        framebuffer=None
        try:
            framebuffer=self.ctx.simple_framebuffer((width,height),components=3)
            framebuffer.use()
            self.ctx.viewport=(0,0,width,height)
            self.program["resolution"].value=(float(width),float(height))
            self.program["time"].value=float(time_value)
            self.program["look"].value=(float(look[0]),float(look[1]))
            self.program["blink"].value=float(blink)
            self.program["style"].value=int(style)
            self.vao.render(mode=self.ctx.TRIANGLE_STRIP)
            pixels=np.frombuffer(framebuffer.read(components=3,alignment=1),dtype=np.uint8).reshape(height,width,3)[::-1].copy()
            pygame.surfarray.blit_array(surface,np.transpose(pixels,(1,0,2)))
            return True
        except Exception as exc:
            self.error=f"{type(exc).__name__}: {exc}"
            self.available=False
            return False
        finally:
            if framebuffer is not None:
                framebuffer.release()

    def close(self):
        for resource in (self.vao,self._buffer,self.program):
            if resource is not None:
                try: resource.release()
                except Exception: pass
        self.vao=None
        self._buffer=None
        self.program=None
        if self.ctx is not None:
            try:self.ctx.release()
            except Exception:pass
        self.ctx=None
        self.available=False
