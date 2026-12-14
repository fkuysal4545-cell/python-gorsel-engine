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
    STYLE_NAMES=("Crimson Eye Bloom","3-Tomoe Sharingan","Mangekyou","Rinnegan","Kurama","Cyber Matrix","Eternal Star","Amber CRT")
    def __init__(self,engine,columns=480):
        super().__init__(engine)
        self.columns=max(80,min(640,int(columns)))
        self.rows=max(90,min(360,int(self.columns*engine.h/max(1,engine.w))))
        self.time=0.0
        self.blink=0.0
        self.blink_phase="idle"
        self.next_blink=2.2
        self.blink_duration=0.24
        self.blink_progress=0.0
        self.inverted=False
        self.invert_mix=0.0
        self.eye_style=0
        self.ascii_mode=False
        self.gpu_enabled=True
        self._ascii_renderer=None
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
                self.ascii_renderer=None
        except Exception:
            self.raymarch=None
        self._raymarch_surface=None
        self._grid_x,self._grid_y=np.meshgrid(np.linspace(-1.0,1.0,self.columns,dtype=np.float32),np.linspace(-1.0,1.0,self.rows,dtype=np.float32),indexing="ij")
        self.beat_phase=0.0
        self.click_glitch=0.0
        self.setup()

    def setup(self):
        x,y=self._grid_x,self._grid_y
        radius=np.sqrt(x*x+y*y)
        angle=np.arctan2(y,x)
        veins=np.maximum(0.0,np.sin(angle*29.0+radius*31.0+np.sin(angle*7.0)*2.0))
        veins*=np.clip((radius-.58)/.28,0.0,1.0)
        pores=.5+.5*np.sin(x*173.0+np.sin(y*119.0)*2.0)*np.sin(y*157.0)
        self._veins=np.ascontiguousarray(veins.astype(np.float32))
        self._lid_pores=np.ascontiguousarray(pores.astype(np.float32))
        self.lut=AMBER_PALETTE.copy()
        self.character_atlas={char:self.font.render(char,True,(255,255,255)).copy() for char in ASCII_RAMP}

    def on_resize(self,width,height):
        self.rows=max(90,min(360,int(self.columns*height/max(1,width))))
        self._grid_x,self._grid_y=np.meshgrid(np.linspace(-1.0,1.0,self.columns,dtype=np.float32),np.linspace(-1.0,1.0,self.rows,dtype=np.float32),indexing="ij")
        self.setup()

    def update(self,dt):
        dt=min(max(float(dt),0.0),0.05)
        self.time+=dt
        self.beat_phase+=dt*(2.0+float(getattr(self.engine,"stem_state",{}).get("bass",0.0))*7.0)
        self.click_glitch=max(0.0,self.click_glitch-dt*3.8)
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
        value+=self._veins*.075*np.clip((ir-.34)/.16,0.0,1.0)
        value-=self._lid_pores*.018*np.clip((np.abs(y)-half_height+.12)/.12,0.0,1.0)
        value=np.where(ir<.36,.27+iris*.62,value)
        pupil_radius=.145+.012*(.5+.5*math.sin(self.beat_phase))
        value=np.where(ir<pupil_radius,.015+.025*z,value)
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

    def render_live(self,surface):
        return self.draw(surface)

    def draw(self,surface):
        surface.fill((5,7,13))
        rendered_gpu=False
        if self.raymarch is not None and self.raymarch.available and self.gpu_enabled:
            if self.ascii_mode:
                if self._raymarch_surface is None or self._raymarch_surface.get_size()!=surface.get_size():
                    self._raymarch_surface=pygame.Surface(surface.get_size()).convert()
                rendered_gpu=self.raymarch.render(self._raymarch_surface,self.time,self.pupil,self.blink,self.eye_style)
                if rendered_gpu:
                    from effects.ascii_renderer import ColorASCII
                    if self._ascii_renderer is None:self._ascii_renderer=ColorASCII(6,8)
                    ascii_surface=self._ascii_renderer.render(self._raymarch_surface,surface.get_size(),True)
                    surface.blit(ascii_surface,(0,0))
            else:
                rendered_gpu=self.raymarch.render(surface,self.time,self.pupil,self.blink,self.eye_style)
        if not rendered_gpu:
            luminance=self._luminance()
            normalized=np.clip(luminance,0.0,1.0)
            palette_position=normalized*(len(AMBER_PALETTE)-1)
            low=np.floor(palette_position).astype(np.int16)
            high=np.minimum(low+1,len(AMBER_PALETTE)-1)
            blend=(palette_position-low)[...,None]
            palette=AMBER_PALETTE.astype(np.float32)
            pixels=palette[low]*(1.0-blend)+palette[high]*blend
            x=np.linspace(-1.0,1.0,self.columns,dtype=np.float32)[:,None]
            y=np.linspace(-1.0,1.0,self.rows,dtype=np.float32)[None,:]
            iris_glow=np.exp(-((x-self.pupil[0]*.55)**2+(y-self.pupil[1]*.55)**2)/.12)
            pixels[:,:,0]+=iris_glow*18.0
            pixels[:,:,1]+=iris_glow*8.0
            pixels[:,:,2]+=iris_glow*2.0
            rgb=np.clip(pixels,0,255).astype(np.uint8)
            eye_surface=pygame.surfarray.make_surface(rgb)
            if eye_surface.get_size()!=surface.get_size():
                eye_surface=pygame.transform.smoothscale(eye_surface,surface.get_size())
            surface.blit(eye_surface,(0,0))

        if self.invert_mix>.03 and not rendered_gpu:
            overlay=pygame.Surface(surface.get_size(),pygame.SRCALPHA)
            overlay.fill((255,168,70,int(18*self.invert_mix)))
            surface.blit(overlay,(0,0))
        if self.click_glitch>0.0:
            glitch=pygame.Surface(surface.get_size(),pygame.SRCALPHA)
            for band in range(7):
                yy=int((band*83+self.time*190)%surface.get_height())
                pygame.draw.rect(glitch,(255,25,55,int(70*self.click_glitch)),(0,yy,surface.get_width(),2+band%3))
            surface.blit(glitch,(0,0))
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
            surface.blit(self.small.render("PHLOX // "+self.STYLE_NAMES[self.eye_style].upper(),True,(255,194,105)),(22,18))
            mode_label="COLOR ASCII" if self.ascii_mode else "GLSL RAYMARCH"
            surface.blit(self.small.render(f"{mode_label}  ·  1-8 STYLE  ·  A ASCII  ·  G GPU",True,(164,103,45)),(22,42))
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
        if event.type==pygame.MOUSEBUTTONDOWN and event.button==1:
            self.click_glitch=1.0
        elif event.type==pygame.KEYDOWN and pygame.K_1<=event.key<=pygame.K_8:
            self.eye_style=event.key-pygame.K_1
        elif event.type==pygame.KEYDOWN and event.key==pygame.K_a:
            self.ascii_mode=not self.ascii_mode
        elif event.type==pygame.KEYDOWN and event.key==pygame.K_g:
            self.gpu_enabled=not self.gpu_enabled
        elif event.type==pygame.KEYDOWN and event.key==pygame.K_F12:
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
