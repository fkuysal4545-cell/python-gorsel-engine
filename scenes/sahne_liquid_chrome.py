import numpy as np
import pygame
from core.engine import Scene
VERTEX="""#version 330
in vec2 in_pos;out vec2 uv;void main(){uv=in_pos*.5+.5;gl_Position=vec4(in_pos,0,1);}
"""
FRAGMENT="""#version 330
uniform vec2 resolution;uniform float time;uniform float bass;in vec2 uv;out vec4 fragColor;
float field(vec2 p){float v=0.;for(int i=0;i<6;i++){float f=float(i);float a=.31+f*.13;p=mat2(cos(a),-sin(a),sin(a),cos(a))*p;p+=.24*sin(p.yx*2.3+time*(.22+f*.03));v+=sin(p.x*3.1+time*.4)*cos(p.y*2.7-time*.32)/exp(f*.22);}return v;}
void main(){vec2 p=(gl_FragCoord.xy-.5*resolution)/resolution.y;float f=field(p*2.4);vec3 n=normalize(vec3(dFdx(f),dFdy(f),.24));vec3 v=vec3(0,0,1),l=normalize(vec3(-.4,.7,.8));float diff=max(dot(n,l),0.);float spec=pow(max(dot(reflect(-l,n),v),0.),48.);float fres=pow(1.-max(dot(n,v),0.),3.);vec3 base=mix(vec3(.015,.04,.08),vec3(.42,.68,.82),.5+.5*sin(f*5.+time*.4));base=mix(base,vec3(.8,.18,.7),.5+.5*sin(f*8.-time*.7));vec3 col=base*(.3+.7*diff)+vec3(spec)+vec3(.08,.7,1.)*fres*.6;col+=vec3(.06,.24,.42)*exp(-abs(f)*4.);fragColor=vec4(col*(1.+bass*.22),1.);}
"""
class LiquidChromeScene(Scene):
    def __init__(self,engine):
        super().__init__(engine);self.time=0.;self.bass=0.;self.available=False;self.ctx=self.program=self.vao=self.buffer=None
        try:
            import moderngl
            self.ctx=moderngl.create_standalone_context(require=330);self.program=self.ctx.program(vertex_shader=VERTEX,fragment_shader=FRAGMENT)
            self.buffer=self.ctx.buffer(np.array([-1,-1,1,-1,-1,1,1,1],dtype="f4").tobytes());self.vao=self.ctx.vertex_array(self.program,[(self.buffer,"2f","in_pos")]);self.available=True
        except Exception:self.close()
    def update(self,dt):
        self.time+=min(.05,max(0,float(dt)));self.bass=float(getattr(self.engine,"stem_state",{}).get("bass",0.))
    def draw(self,surface):
        if not self.available:surface.fill((4,6,16));return
        fbo=None
        try:
            w,h=surface.get_size();fbo=self.ctx.simple_framebuffer((w,h),components=3);fbo.use()
            self.program["resolution"].value=(w,h);self.program["time"].value=self.time;self.program["bass"].value=self.bass
            self.vao.render(mode=self.ctx.TRIANGLE_STRIP);pixels=np.frombuffer(fbo.read(components=3),np.uint8).reshape(h,w,3)[::-1].copy()
            pygame.surfarray.blit_array(surface,pixels.transpose(1,0,2))
        except Exception:surface.fill((4,6,16));self.available=False
        finally:
            if fbo:fbo.release()
    def close(self):
        for item in (self.vao,self.buffer,self.program,self.ctx):
            if item:
                try:item.release()
                except Exception:pass
        self.vao=self.buffer=self.program=self.ctx=None;self.available=False
    def on_exit(self):self.close()
