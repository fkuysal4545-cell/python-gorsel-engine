import numpy as np
import pygame
from core.engine import Scene

VERTEX="""#version 330
in vec2 in_pos; out vec2 uv;
void main(){uv=in_pos*.5+.5;gl_Position=vec4(in_pos,0,1);}
"""
FRAGMENT="""#version 330
uniform vec2 resolution;uniform float time;uniform vec2 pointer;uniform float pulse;uniform int mode;in vec2 uv;out vec4 fragColor;
float hash(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
void main(){
 vec2 p=(gl_FragCoord.xy-.5*resolution)/resolution.y;vec2 delta=p-pointer;float pull=exp(-length(delta)*5.0)*pulse;p+=normalize(delta+vec2(0.00001))*sin(time*9.0)*pull*.055;float r=length(p);float a=atan(p.y,p.x);
 if(mode==3){
  vec2 q=p/.43;float rr=dot(q,q);
  if(rr<1.0){
   float z=sqrt(max(0.0,1.0-rr));vec3 normal=normalize(vec3(q,z));
   float longitude=atan(q.y,q.x);float latitude=asin(clamp(q.y,-1.0,1.0));
   float turbulence=sin(longitude*7.0+sin(latitude*19.0+time*.08)*1.8)*.08+sin(longitude*17.0-latitude*11.0)*.035;
   float bands=sin(latitude*54.0+turbulence*9.0+sin(latitude*9.0)*2.0);
   vec3 jupiter=mix(vec3(.28,.105,.045),vec3(.92,.66,.39),smoothstep(-.25,.32,bands));
   float spot=exp(-pow((longitude-.62)*3.2,2.0)-pow((latitude+.16)*8.0,2.0));
   jupiter=mix(jupiter,vec3(.62,.16,.075),spot*.92);
   float diffuse=max(dot(normal,normalize(vec3(-.5,.6,.8))),0.0);
   float rim=pow(1.0-max(dot(normal,vec3(0,0,1)),0.0),2.0);
   vec3 planet=jupiter*(.22+.78*diffuse)+vec3(.16,.23,.34)*rim*.35;
   fragColor=vec4(planet,1.0);return;
  }
  fragColor=vec4(vec3(.003,.006,.016),1.0);return;
 }
 float disk=exp(-pow((r-.34)-.035*sin(a*3.+time*.7),2.)*850.);
 float ring=exp(-pow((r-.39)*38.,2.));float swirl=sin(a*18.+time*2.+r*55.);
 vec3 col=vec3(.002,.003,.009);vec3 dc=mix(vec3(.08,.23,.95),vec3(1.,.31,.045),clamp(.5+.5*swirl,0.,1.));
 col+=dc*disk*(.7+.3*sin(time*1.8))+vec3(1.,.68,.28)*ring*.42+vec3(.1,.25,.8)*exp(-pow((r-.48)*13.,2.))*.25;
 col=mix(col,vec3(0.),1.-smoothstep(.19,.205,r));float star=step(.997,hash(floor(gl_FragCoord.xy*.7)));col+=star*vec3(.55,.72,1.);
 if(mode==1)col+=vec3(.1,.8,.6)*step(.7,fract(r*50.-time*.6))*.12;
 if(mode==2)col=pow(max(col,vec3(0)),vec3(.72))*vec3(.3,.85,1.15);
 if(mode==3)col=mix(col,vec3(.82,.48,.18),(.5+.5*sin(a*14.+r*80.+time))*.32);
 col+=vec3(.15,.38,.9)*exp(-length(p-pointer)*9.)*(.16+.42*pulse);col*=1.-smoothstep(.6,1.4,r);fragColor=vec4(col,1.);
}
"""
class BlackHoleScene(Scene):
    MODES=("Silky 3D Gargantua","Live ASCII Telemetry HUD","Cyber Singularity","3D ASCII Jupiter Storm")
    def __init__(self,engine):
        super().__init__(engine);self.time=0.;self.mode=0;self.pointer=(0.,0.);self.pulse=0.;self.available=False;self.error=None
        self.ctx=self.program=self.vao=self.buffer=None;self._ascii_surface=None;self._ascii_renderer=None
        try:
            import moderngl
            self.ctx=moderngl.create_standalone_context(require=330);self.program=self.ctx.program(vertex_shader=VERTEX,fragment_shader=FRAGMENT)
            self.buffer=self.ctx.buffer(np.array([-1,-1,1,-1,-1,1,1,1],dtype="f4").tobytes());self.vao=self.ctx.vertex_array(self.program,[(self.buffer,"2f","in_pos")]);self.available=True
        except Exception as exc:self.error=str(exc);self.close()
    def update(self,dt):
        delta=min(.05,max(0,float(dt)));self.time+=delta;self.pulse*=np.exp(-delta*2.8)
    def handle_event(self,event):
        if event.type==pygame.KEYDOWN and pygame.K_1<=event.key<=pygame.K_4:self.mode=event.key-pygame.K_1
        if event.type==pygame.MOUSEMOTION:self.pointer=((event.pos[0]/max(1,self.engine.w)-.5)*2,(.5-event.pos[1]/max(1,self.engine.h))*2)
        if event.type==pygame.MOUSEBUTTONDOWN and event.button==1:self.pulse=1.0;self.pointer=((event.pos[0]/max(1,self.engine.w)-.5)*2,(.5-event.pos[1]/max(1,self.engine.h))*2)
    def draw(self,surface):
        if not self.available:surface.fill((2,3,12));return
        fbo=None
        try:
            w,h=surface.get_size()
            target=surface
            ascii_mode=self.mode in (1,3)
            if ascii_mode:
                if self._ascii_surface is None or self._ascii_surface.get_size()!=(w,h):self._ascii_surface=pygame.Surface((w,h)).convert()
                target=self._ascii_surface
            fbo=self.ctx.simple_framebuffer((w,h),components=3);fbo.use()
            self.program["resolution"].value=(w,h);self.program["time"].value=self.time;self.program["pointer"].value=self.pointer;self.program["pulse"].value=float(self.pulse);self.program["mode"].value=self.mode
            self.vao.render(mode=self.ctx.TRIANGLE_STRIP)
            data=np.frombuffer(fbo.read(components=3),np.uint8).reshape(h,w,3)[::-1].copy();pygame.surfarray.blit_array(target,data.transpose(1,0,2))
            if ascii_mode:
                from effects.ascii_renderer import ColorASCII
                if self._ascii_renderer is None:self._ascii_renderer=ColorASCII(6,8)
                surface.blit(self._ascii_renderer.render(target,(w,h),True),(0,0))
        except Exception as exc:self.error=str(exc);self.available=False;surface.fill((2,3,12))
        finally:
            if fbo:fbo.release()
    def close(self):
        for item in (self.vao,self.buffer,self.program,self.ctx):
            if item:
                try:item.release()
                except Exception:pass
        self.vao=self.buffer=self.program=self.ctx=None;self.available=False
    def on_exit(self):self.close()
