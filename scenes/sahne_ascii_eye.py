import math
import pygame
import numpy as np
from core.engine import Scene

ASCII_RAMP = "$@B%8&WM#*oahkbdpqwmZO0QLCJUYXzcvunxrjft/\\|()1{}[]?-_+~<>i!lI;:,\"^`" + "'. "
AMBER_PALETTE = np.array([[18,7,3],[48,19,7],[91,39,12],[145,70,20],[202,119,35],[239,174,65],[255,218,123],[255,244,194]],dtype=np.uint8)


def smoothstep(edge0, edge1, value):
    t=np.clip((value-edge0)/max(1e-8,edge1-edge0),0.0,1.0)
    return t*t*(3.0-2.0*t)


class ASCIIEyeScene(Scene):
    def __init__(self,engine,columns=144):
        super().__init__(engine)
        self.columns=max(80,int(columns))
        self.rows=max(48,int(self.columns*engine.h/max(1,engine.w)*0.58))
        self.time=0.0
        self.blink=0.0
        self.blink_phase="idle"
        self.next_blink=2.2
        self.blink_duration=0.24
        self.blink_progress=0.0
        self.inverted=False
        self.invert_mix=0.0
        self.pupil=np.zeros(2,dtype=np.float32)
        self.pupil_target=np.zeros(2,dtype=np.float32)
        self.font=pygame.font.SysFont("consolas",9,bold=True)
        self.small=pygame.font.SysFont("consolas",14,bold=True)
        self.exporter=None
        self.recording=False
        self.export_error=None
        self._row_surface_cache={}
        self.raymarch=None
        self.ascii_renderer=None
        try:
            from effects.eye_raymarch import EyeRaymarchRenderer
            self.raymarch=EyeRaymarchRenderer()
            if self.raymarch.available:
                from effects.ascii_renderer import ColorASCII
                self.ascii_renderer=ColorASCII(6,8)
        except Exception:
            self.raymarch=None
        self._raymarch_surface=None
        self._grid_x,self._grid_y=np.meshgrid(np.linspace(-1.0,1.0,self.columns,dtype=np.float32),np.linspace(-1.0,1.0,self.rows,dtype=np.float32),indexing="ij")

    def on_resize(self,width,height):
        self.rows=max(48,int(self.columns*height/max(1,width)*0.58))
        self._grid_x,self._grid_y=np.meshgrid(np.linspace(-1.0,1.0,self.columns,dtype=np.float32),np.linspace(-1.0,1.0,self.rows,dtype=np.float32),indexing="ij")

    def update(self,dt):
        dt=min(max(float(dt),0.0),0.05)
        self.time+=dt
        mouse=np.asarray(self.engine.mouse_position,dtype=np.float32)
        w,h=max(1,self.engine.w),max(1,self.engine.h)
        self.pupil_target[:]=(np.clip((mouse[0]-w*.5)/(w*.5),-1,1)*.34,np.clip((mouse[1]-h*.5)/(h*.5),-1,1)*.27)
        follow=1.0-math.exp(-dt/.19)
        self.pupil+=(self.pupil_target-self.pupil)*follow
        self.next_blink-=dt
        if self.next_blink<=0 and self.blink_phase=="idle":
            self.blink_phase="closing"
            self.blink_progress=0.0
            self.blink=0.0
        if self.blink_phase=="closing":
            self.blink_progress=min(1.0,self.blink_progress+dt/self.blink_duration)
            self.blink=float(smoothstep(0.0,1.0,self.blink_progress))
            if self.blink_progress>=1.0:
                self.blink_phase="opening"
                self.blink_progress=0.0
                self.inverted=not self.inverted
        elif self.blink_phase=="opening":
            self.blink_progress=min(1.0,self.blink_progress+dt/self.blink_duration)
            self.blink=1.0-float(smoothstep(0.0,1.0,self.blink_progress))
            if self.blink_progress>=1.0:
                self.blink_phase="idle"
                self.next_blink=2.8+2.8*(.5+.5*math.sin(self.time*.37))
        target=1.0 if self.inverted else 0.0
        self.invert_mix+=(target-self.invert_mix)*(1.0-math.exp(-dt/.16))

    def _luminance(self):
        x,y=self._grid_x,self._grid_y
        lid_open=1.0-self.blink
        half_height=(.002+.78*lid_open)*np.sqrt(np.maximum(0.0,1.0-x*x))
        aperture=np.abs(y)<=half_height
        sx=x*.96
        sy=y*1.55
        r2=sx*sx+sy*sy
        sphere=r2<=1.0
        z=np.sqrt(np.maximum(0.0,1.0-r2))
        ix=sx-self.pupil[0]*.62
        iy=sy-self.pupil[1]*.62
        ir=np.sqrt(ix*ix+iy*iy)
        angle=np.arctan2(iy,ix)
        fibers=.5+.5*np.sin(angle*43.0+ir*115.0+np.sin(angle*9.0)*2.0)
        rings=.5+.5*np.cos(ir*118.0+fibers*2.5)
        iris=(.42+.34*fibers+.24*rings)*np.clip(1.0-ir/.36*.42,0,1)
        value=.42+.42*z+.16*np.maximum(0.0,-sx*.7-sy*.4)
        value+=.10*np.exp(-((sx+.42)**2+(sy+.44)**2)/.035)
        value=np.where(ir<.36,.27+iris*.62,value)
        value=np.where(ir<.145,.015+.025*z,value)
        catchlight=((ix+.085)**2+(iy+.105)**2)<.0018
        value=np.where(catchlight,1.0,value)
        outside=np.clip(.12+.20*(1.0-np.abs(y))+.08*np.sin(x*18.0+self.time*.5),0,.42)
        value=np.where(sphere,value,outside)
        lid_edge=np.abs(y)-half_height
        lid_shadow=np.exp(-np.maximum(0.0,lid_edge)*16.0)
        value=np.where(aperture,value,.045+.12*lid_shadow)
        value*=np.where(aperture,1.0,.72)
        value=np.clip(value,0,1)
        inverted=np.clip(1.0-value*.96,0,1)
        mixed=value*(1.0-self.invert_mix)+inverted*self.invert_mix
        return np.where(ir<.145,mixed*(1.0-self.invert_mix),mixed)

    def draw(self,surface):
        surface.fill((8,3,2))
        rendered_gpu=False
        if self.raymarch is not None and self.raymarch.available and self.ascii_renderer is not None:
            if self._raymarch_surface is None or self._raymarch_surface.get_size()!=surface.get_size():
                self._raymarch_surface=pygame.Surface(surface.get_size()).convert()
            rendered_gpu=self.raymarch.render(self._raymarch_surface,self.time,self.pupil,self.blink)
            if rendered_gpu:
                ascii_surface=self.ascii_renderer.render(self._raymarch_surface,surface.get_size(),True)
                surface.blit(ascii_surface,(0,0))
        if not rendered_gpu:
            luminance=self._luminance()
            indices=np.clip((luminance*(len(ASCII_RAMP)-1)).astype(np.int32),0,len(ASCII_RAMP)-1)
            line_height=self.font.get_linesize()
            y0=(surface.get_height()-self.rows*line_height)//2
            for row in range(self.rows):
                line="".join(ASCII_RAMP[index] for index in indices[:,row])
                shade=int(np.clip(np.mean(luminance[:,row]),0,1)*(len(AMBER_PALETTE)-1))
                color=tuple(int(channel) for channel in AMBER_PALETTE[shade])
                cache_key=(line,color)
                glyph=self._row_surface_cache.get(cache_key)
                if glyph is None:
                    glyph=self.font.render(line,True,color)
                    self._row_surface_cache[cache_key]=glyph
                    if len(self._row_surface_cache)>512:
                        self._row_surface_cache.clear()
                        self._row_surface_cache[cache_key]=glyph
                surface.blit(glyph,((surface.get_width()-glyph.get_width())//2,y0+row*line_height))
        if self.invert_mix>.03:
            overlay=pygame.Surface(surface.get_size(),pygame.SRCALPHA)
            overlay.fill((255,168,70,int(24*self.invert_mix)))
            surface.blit(overlay,(0,0))
        theme=self.engine.theme_manager.current
        tint=pygame.Surface(surface.get_size(),pygame.SRCALPHA)
        tint.fill((*theme["primary"],18))
        surface.blit(tint,(0,0))
        effects=self.engine.settings.values.get("effects",{})
        if effects.get("VHS Glitch",False):
            self.engine.post.trigger_glitch(1)
            self.engine.post.apply_vhs_glitch(surface)
        if effects.get("Bayer Dithering",False):
            self.engine.post.apply_bayer_dither(surface,theme["palette"],22)
        if effects.get("CRT Çizgileri",False):self.engine.post.apply_crt(surface)
        if effects.get("Ping-Pong Tünel",False):self.engine.post.apply_feedback(surface,True)
        clean=(self.recording or getattr(self.engine,"clean_capture",False)) and self.engine.settings.values.get("clean_export",True)
        if not clean:
            surface.blit(self.small.render("PHLOX // ASCII EYE",True,(255,194,105)),(22,18))
            surface.blit(self.font.render("TAB: STUDIO   MOVE MOUSE: TRACK",True,(164,103,45)),(22,surface.get_height()-28))
            if self.engine.settings.values.get("watermark",True):
                mark=self.small.render("Engine by Phlox",True,(180,135,85))
                mark.set_alpha(130)
                surface.blit(mark,(surface.get_width()-mark.get_width()-16,surface.get_height()-26))
        self.engine._draw_atmosphere(surface,self.engine.last_frame_dt)
        self.engine.plugin_manager.draw(surface)
        if self.recording and self.exporter:
            try:
                self.exporter.write(surface)
                duration=self.engine.settings.values.get("duration","12s")
                target={"12s":12,"20s":20,"30s":30,"60s":60}.get(duration,0)
                if target and self.exporter.frames>=target*self.exporter.fps:
                    self.exporter.close()
                    self.exporter=None
                    self.recording=False
            except Exception as exc:
                self.export_error=str(exc)
                try:
                    self.exporter.close()
                except Exception:
                    pass
                self.exporter=None
                self.recording=False

    def handle_event(self,event):
        if event.type==pygame.KEYDOWN and event.key==pygame.K_F12:
            try:
                if not self.recording:
                    from core.exporter import VideoExporter
                    profile=self.engine.settings.values
                    portrait={"720p":(720,1280),"1080p":(1080,1920),"2K":(1440,2560),"4K":(2160,3840)}
                    landscape={"720p":(1280,720),"1080p":(1920,1080),"2K":(2560,1440),"4K":(3840,2160)}
                    sizes=portrait if profile.get("export_format","portrait")=="portrait" else landscape
                    width,height=sizes.get(profile.get("quality","1080p"),(1080,1920))
                    self.exporter=VideoExporter(width=width,height=height,fps=int(profile.get("export_fps",60)))
                    self.exporter.start("ascii_eye.mp4")
                    self.recording=True
                else:
                    output_dir=self.exporter.output_dir
                    self.exporter.close()
                    self.exporter=None
                    self.recording=False
                    if __import__("os").name=="nt":
                        try:
                            __import__("os").startfile(str(output_dir.resolve()))
                        except OSError:
                            pass
            except Exception as exc:
                self.export_error=str(exc)
                self.recording=False
        elif event.type==pygame.MOUSEMOTION:
            self.engine.mouse_position=event.pos

    def on_exit(self):
        if self.raymarch is not None:
            self.raymarch.close()
        if self.exporter:
            try:
                self.exporter.close()
            finally:
                self.exporter=None
                self.recording=False


def main():
    from core.engine import VisualEngine
    engine=VisualEngine(1080,720,"Phlox Visual Studio // ASCII Eye",30)
    engine.set_scene(ASCIIEyeScene(engine))
    engine.run()


if __name__=="__main__":
    main()
