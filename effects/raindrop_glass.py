import numpy as np

RAINDROP_FRAG="""#version 330
uniform sampler2D iChannel0;
uniform float iTime;
uniform vec2 iResolution;
in vec2 uv;
out vec4 fragColor;
vec2 rainLayer(vec2 p,float t,float scale){
 vec2 a=vec2(3.0,1.0);vec2 st=p*a*scale;vec2 id=floor(st);st.y+=t*.25;
 float n=fract(sin(dot(id,vec2(127.1,311.7)))*43758.5453);st.y+=n;id=floor(st);
 vec2 gv=fract(st)-.5;float x=(fract(sin(dot(id,vec2(41.1,289.7)))*43758.5453)-.5)*.6;
 float y=-sin(t*2.0+n*6.28)*.35;vec2 dropPos=(gv-vec2(x,y))/a;float d=length(dropPos);
 float drop=1.0-smoothstep(.01,.06,d);return dropPos*drop*.18;
}
void main(){vec2 offset=rainLayer(uv,iTime,6.0)+rainLayer(uv+.37,iTime*1.15,11.0);fragColor=texture(iChannel0,clamp(uv+offset,.001,.999));}
"""

def apply_rain_glass(frame_rgb,time_value=0.0,strength=1.0):
    src=np.ascontiguousarray(np.asarray(frame_rgb)[...,:3],dtype=np.uint8)
    h,w=src.shape[:2]
    try:
        import cv2
        y,x=np.mgrid[:h,:w].astype(np.float32)
        dx=np.zeros((h,w),np.float32);dy=np.zeros_like(dx);shine=np.zeros_like(dx)
        count=max(10,w*h//42000)
        for i in range(count):
            cx=(i*127.1+time_value*9)%max(1,w);cy=(i*311.7+time_value*(20+i%5))%max(1,h)
            rx=5+(i*13)%16;ry=9+(i*17)%28
            nx=(x-cx)/rx;ny=(y-cy)/ry;r=nx*nx+ny*ny
            drop=np.exp(-r*3.5).astype(np.float32)
            dx+=-nx*drop;dy+=-ny*drop;shine=np.maximum(shine,drop)
        warped=cv2.remap(src,np.clip(x+dx*5*strength,0,w-1),np.clip(y+dy*5*strength,0,h-1),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
        return np.clip(warped.astype(np.float32)+shine[...,None]*np.array([18,23,30],np.float32),0,255).astype(np.uint8)
    except ImportError:return src

class RainDropGlass:
    def __init__(self):
        self.time=0.;self.ctx=self.program=self.buffer=self.vao=None;self.available=False
        try:
            import moderngl
            self.moderngl=moderngl
            self.ctx=moderngl.create_standalone_context(require=330)
            vertex="#version 330\nin vec2 in_pos;out vec2 uv;void main(){uv=in_pos*.5+.5;gl_Position=vec4(in_pos,0,1);}"
            self.program=self.ctx.program(vertex_shader=vertex,fragment_shader=RAINDROP_FRAG)
            self.buffer=self.ctx.buffer(np.array([-1,-1,1,-1,-1,1,1,1],dtype="f4").tobytes())
            self.vao=self.ctx.vertex_array(self.program,[(self.buffer,"2f","in_pos")]);self.available=True
        except Exception:self.close()
    def render(self,frame_rgb,time_value=0.0):
        src=np.ascontiguousarray(np.asarray(frame_rgb)[...,:3],dtype=np.uint8)
        if not self.available:return apply_rain_glass(src,time_value)
        h,w=src.shape[:2];texture=fbo=None
        try:
            texture=self.ctx.texture((w,h),3,src.tobytes());texture.filter=(self.moderngl.LINEAR,self.moderngl.LINEAR)
            fbo=self.ctx.simple_framebuffer((w,h),components=3);fbo.use();texture.use(0)
            self.program["iChannel0"].value=0;self.program["iTime"].value=float(time_value);self.program["iResolution"].value=(w,h)
            self.vao.render(mode=self.moderngl.TRIANGLE_STRIP)
            return np.frombuffer(fbo.read(components=3),np.uint8).reshape(h,w,3)[::-1].copy()
        except Exception:
            self.available=False
            return apply_rain_glass(src,time_value)
        finally:
            if fbo:fbo.release()
            if texture:texture.release()
    def close(self):
        for obj in (self.vao,self.buffer,self.program,self.ctx):
            if obj:
                try:obj.release()
                except Exception:pass
        self.vao=self.buffer=self.program=self.ctx=None;self.available=False
