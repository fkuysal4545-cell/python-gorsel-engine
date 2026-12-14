import asyncio
import math
import random
import threading
import time
import numpy as np
import pygame
from core.engine import Scene, VisualEngine
from core.modulator import ModulationMatrix
from core.spatial_grid import SpatialHashGrid
from core.themes import ThemeManager
from core.exporter import VideoExporter
from audio.onset import SpectralFluxOnset
from audio.loopback import LoopbackCapture
from audio.media_hud import MediaHUD
from effects.organic_math import lorenz
from effects.sdf import render_metaballs
from effects.shaders import ShaderPipeline
from core.media_loader import MediaLoader
from audio.stem_separator import StemSeparator
from audio.lyrics_hud import LyricsHUD
from core.auto_director import AutoDirector
from core.presets import PresetManager

class MasterShowcase(Scene):
    def __init__(self, engine, seed=None):
        super().__init__(engine)
        self.seed=int(seed if seed is not None else time.time_ns() & 0xffffffff)
        self.seed_all()
        self.theme=ThemeManager()
        self.matrix=ModulationMatrix()
        self.matrix.add_route("lfo","zoom",0.05,1,(0.9,1.1),0.2)
        self.matrix.add_route("mouse_speed","speed",0.7,1,(0.5,2.5),0.15)
        self.onset=SpectralFluxOnset()
        self.stems=StemSeparator()
        self.stem_state=self.stems.snapshot()
        self.lyrics=LyricsHUD()
        self.director=AutoDirector()
        self.director_state=self.director.snapshot()
        self.presets=PresetManager()
        self.media=MediaHUD()
        self.media_loader=MediaLoader()
        self.media_error=None
        self.rain_density=0.0
        self.rain_drops=np.column_stack((np.random.uniform(0,engine.w,240),np.random.uniform(0,engine.h,240))).astype(np.float32)
        self._vocal_cooldown=0.0
        self.audio=LoopbackCapture(self.onset,callback=self.stems.process,source="microphone" if engine.settings.values.get("audio_source")=="Mikrofon" else "system")
        self.exporter=None
        self.shader=ShaderPipeline()
        self.shader_enabled=self.shader.available
        self.recording=False
        self.dither=False; self.glitch=False; self.vhs=False; self.feedback=False
        self.rotation=0.0; self.mouse_speed=0.0; self.audio_energy=0.0
        self.font=pygame.font.Font(None,22); self.small=pygame.font.Font(None,17)
        self.count=900
        self.positions=np.column_stack((np.random.uniform(0,engine.w,self.count),np.random.uniform(0,engine.h,self.count))).astype(np.float32)
        self.velocities=np.random.normal(0,20,(self.count,2)).astype(np.float32)
        self.grid=SpatialHashGrid(65); self.time=0.0; self.attractor=lorenz(1800,.006)
        self._last_mouse=pygame.mouse.get_pos(); self.export_error=None
        self.vertices=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],dtype=np.float32)
        self.faces=[(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]
        self.mesh_colors=[(30,95,130),(30,95,130),(20,155,190),(20,155,190),(55,115,190),(55,115,190)]
        self.media_thread=None; self.media_stop=threading.Event()

    def seed_all(self):
        random.seed(self.seed); np.random.seed(self.seed)

    def on_enter(self):
        self.audio.start()
        self.media_stop.clear()
        def poll():
            while not self.media_stop.is_set():
                try:
                    asyncio.run(self.media.refresh_windows())
                except Exception:
                    pass
                self.media_stop.wait(4.0)
        self.media_thread=threading.Thread(target=poll,name="media-hud",daemon=True)
        self.media_thread.start()

    def set_audio_source(self,value):
        self.audio.stop()
        self.audio.source="microphone" if value=="Mikrofon" else "system"
        if self.engine.running:
            self.audio.start()

    def new_seed(self):
        self.seed=random.SystemRandom().randrange(2**32); self.seed_all()
        self.positions[:]=np.column_stack((np.random.uniform(0,self.engine.w,self.count),np.random.uniform(0,self.engine.h,self.count)))
        self.velocities[:]=np.random.normal(0,20,(self.count,2))

    def handle_event(self,e):
        if e.type==pygame.DROPFILE:
            try:
                if str(e.file).lower().endswith('.json'):
                    self.apply_preset(self.presets.load(e.file))
                else:
                    self.media_loader.load(e.file)
                    self.media_error=None
            except Exception as exc:
                self.media_error=str(exc)
        if e.type==pygame.MOUSEWHEEL and self.media_loader.frames:
            current=float(self.engine.settings.values.get("image_zoom",1.0))
            self.engine.settings.values["image_zoom"]=max(0.25,min(4.0,current+e.y*0.08))
            self.engine.settings.save()
        if e.type==pygame.KEYDOWN:
            if e.key==pygame.K_F5: self.new_seed()
            elif e.key==pygame.K_t:
                self.theme.next()
                self.engine.settings.values['theme']=self.theme.names[self.theme.index]
                self.engine.settings.save()
            elif e.key==pygame.K_d: self.dither=not self.dither
            elif e.key==pygame.K_g: self.glitch=not self.glitch
            elif e.key==pygame.K_v: self.vhs=not self.vhs
            elif e.key==pygame.K_F9: self.feedback=not self.feedback; self.engine.post.clear_feedback()
            elif e.key==pygame.K_F12:
                try:
                    if not self.recording:
                        profile=self.engine.settings.values
                        sizes={"720p":(720,1280),"1080p":(1080,1920),"2K":(1440,2560),"4K":(2160,3840)}
                        width,height=sizes.get(profile.get("quality","1080p"),(1080,1920))
                        fps=int(profile.get("export_fps",60))
                        self.exporter=VideoExporter(width=width,height=height,fps=fps)
                        self.exporter.start("master_showcase.mp4",audio_capture=self.audio)
                        self.recording=True
                    else:
                        output_dir=self.exporter.output_dir
                        self.exporter.close(); self.exporter=None; self.recording=False
                        if __import__("os").name=="nt":
                            try: __import__("os").startfile(str(output_dir.resolve()))
                            except OSError: pass
                except Exception as exc:
                    self.export_error=str(exc); self.recording=False
            elif e.key==pygame.K_SPACE: self.engine.timeline.toggle_pause()
            elif e.key==pygame.K_h: self.shader_enabled=not self.shader_enabled
            elif e.key==pygame.K_a: self.media_loader.set_effects(ascii_mode=not self.media_loader.ascii_mode)
            elif e.key==pygame.K_n: self.media_loader.set_effects(snow=not self.media_loader.snow_enabled)
            elif e.key==pygame.K_p: self.media_loader.set_effects(post=not self.media_loader.post_enabled)
            elif e.key==pygame.K_m:
                self.director.enabled=not self.director.enabled
                self.engine.settings.values['director']=self.director.enabled
                self.engine.settings.save()
            elif e.key==pygame.K_l:
                self.lyrics.enabled=not self.lyrics.enabled
                self.engine.settings.values['lyrics']=self.lyrics.enabled
                self.engine.settings.save()
            elif e.key==pygame.K_s: self.export_preset()

    def apply_preset(self,preset):
        self.presets.apply(preset)
        name=self.presets.current['palette']
        if name in self.theme.names:
            self.theme.index=self.theme.names.index(name)
        effects=self.presets.current['effects']
        self.media_loader.set_effects(ascii_mode=effects.get('ascii',False),snow=effects.get('snow',True),post=effects.get('post',True))
        self.vhs=effects.get('vhs',False)
        self.dither=effects.get('dither',False)
        self.glitch=self.presets.current['glitch_strength']>0.0
        self.rain_density=self.presets.current['rain_density']
        image_path=self.presets.current['background_image']
        if image_path:
            self.media_loader.load(image_path)
        self.engine.settings.values['theme']=self.theme.names[self.theme.index]
        self.engine.settings.save()

    def export_preset(self):
        self.presets.apply({'name':'Paylasilan Preset','palette':self.theme.names[self.theme.index],'snow_density':0.35 if self.media_loader.snow_enabled else 0.0,'rain_density':self.rain_density,'glitch_strength':0.5 if self.glitch else 0.0,'effects':{'ascii':self.media_loader.ascii_mode,'snow':self.media_loader.snow_enabled,'post':self.media_loader.post_enabled,'vhs':self.vhs,'dither':self.dither}})
        return self.presets.save()

    def update(self,dt):
        self.time+=dt
        self.media_loader.update(dt)
        m=np.asarray(pygame.mouse.get_pos(),np.float32)
        self.mouse_speed=min(1200,float(np.linalg.norm(m-self._last_mouse))/max(dt,1e-4)); self._last_mouse=m
        audio_state=self.audio.snapshot()
        self.stem_state=self.stems.snapshot()
        self.engine.stem_state=self.stem_state
        self.director_state=self.director.update(dt,self.stem_state)
        self.audio_energy=audio_state["energy"]
        if self.media.available:
            self.lyrics.set_track(self.media.title,self.media.artist)
        self.lyrics.update(dt,energy=max(self.stem_state.values()) if self.stem_state else 0.0)
        self.matrix.set_source("lfo",math.sin(self.time*.8))
        self.matrix.set_source("mouse_speed",self.mouse_speed/1200)
        self.matrix.set_source("audio",min(1.0,self.audio_energy*5))
        values=self.matrix.update(dt,{"zoom":1.0,"speed":1.0})
        self.rotation+=dt*values["speed"]*self.director_state["particle_speed"]
        self.positions+=self.velocities*dt*values["speed"]*self.director_state["particle_speed"]
        self.positions[:,0]%=self.engine.w; self.positions[:,1]%=self.engine.h
        self.velocities+=np.column_stack((np.sin(self.positions[:,1]*.008+self.time),np.cos(self.positions[:,0]*.007-self.time))).astype(np.float32)*dt*13
        self.velocities*=.995
        self.rain_drops[:,1]+=dt*620
        expired=self.rain_drops[:,1]>self.engine.h
        self.rain_drops[expired,0]=np.random.uniform(0,self.engine.w,int(expired.sum()))
        self.rain_drops[expired,1]=0
        self._vocal_cooldown=max(0.0,self._vocal_cooldown-dt)
        if self.stem_state.get('vocals',0.0)>.78 and self._vocal_cooldown<=0:
            self.theme.next()
            self._vocal_cooldown=2.5
        if self.glitch and audio_state["onset"]: self.engine.post.trigger_glitch(5)
        if self.director.enabled and self.director_state["glitch"]>.65: self.engine.post.trigger_glitch(3)

    def draw(self,surface):
        c=self.theme.current
        surface.fill(c["background"])
        rain_count=int(len(self.rain_drops)*self.rain_density)
        for x,y in self.rain_drops[:rain_count].astype(np.int32):
            pygame.draw.line(surface,(65,120,155),(int(x),int(y)),(int(x)-2,int(y)+12),1)
        self.grid.build(self.positions)
        pairs=self.grid.pairs(self.positions,82)
        for i,j in pairs[:2500]:
            pygame.draw.line(surface,c["secondary"],self.positions[i].astype(int),self.positions[j].astype(int),1)
        for x,y in self.positions.astype(np.int32):
            pygame.draw.circle(surface,c["primary"],(int(x),int(y)),2)
        center=(surface.get_width()//2,surface.get_height()//2)
        r=int(min(surface.get_size())*.16*(1+.05*math.sin(self.time*2))*self.director_state["zoom"])
        self.engine.renderer.render_mesh(surface,self.vertices,self.faces,self.mesh_colors,rot=(self.rotation*.63,self.rotation,self.rotation*.31),offset=(0,0,4.8),wireframe=True,outline=c["accent"])
        render_metaballs(surface,self.time,resolution=(150,94))
        if self.director.enabled and self.director_state['tunnel']>.08:
            pulse=self.director_state['tunnel']
            for ring in range(7):
                radius=int((ring+1)*min(surface.get_size())*.075*(1+pulse*.7)+math.sin(self.time*4+ring)*8)
                pygame.draw.circle(surface,c['accent'],center,radius,1)
        for k in range(3): pygame.draw.circle(surface,c["accent"],center,int(r*(1+k*.16)),1)
        for i in range(12):
            a=self.rotation+i*math.tau/12
            pygame.draw.line(surface,c["primary"],center,(int(center[0]+math.cos(a)*r),int(center[1]+math.sin(a)*r)),2)
        clean=(self.recording or getattr(self.engine,"clean_capture",False)) and self.engine.settings.values.get("clean_export",True)
        if not clean:
            surface.blit(self.font.render("PHLOX VISUAL STUDIO",True,c["accent"]),(24,20))
        audio_label="LIVE" if self.audio.snapshot()["available"] else "AUDIO FALLBACK"
        if not clean:
            surface.blit(self.small.render(f"SEED {self.seed}  FPS {self.engine.clock.get_fps():.0f}  THEME {self.theme.names[self.theme.index]}  AUDIO {audio_label}",True,c["primary"]),(24,50))
        if not clean:
            surface.blit(self.small.render(f"F9 FEEDBACK {self.feedback}  D DITHER {self.dither}  G GLITCH {self.glitch}  V VHS {self.vhs}  H GPU {self.shader_enabled}  A/N/P MEDIA",True,c["accent"]),(24,74))
        if not clean:
            for i,line in enumerate(("3D wireframe core / raymarched SDF metaballs / spatial hash","loopback spectral flux / Windows media session / modulator","GPU CRT shader / drag-drop media / ASCII snow optics")):
                surface.blit(self.small.render(line,True,c["secondary"]),(24,surface.get_height()-76+i*18))
        if self.media_loader.frames:
            self.media_loader.draw(surface,pygame.Rect(surface.get_width()-300,92,276,170),zoom=self.engine.settings.values.get("image_zoom",1.0),fit_mode=self.engine.settings.values.get("fit_mode","Fit"))
        if not clean:
            self.media.draw(surface,self.small)
            self.lyrics.draw(surface,self.font,max(self.stem_state.values()) if self.stem_state else 0.0)
        if self.engine.settings.values.get("watermark",True) and not clean:
            mark=self.small.render("Engine by Phlox",True,(125,165,185))
            mark.set_alpha(125)
            surface.blit(mark,(surface.get_width()-mark.get_width()-18,surface.get_height()-26))
        if self.feedback: self.engine.post.apply_feedback(surface,True)
        if self.vhs: self.engine.post.trigger_glitch(1); self.engine.post.apply_vhs_glitch(surface)
        if self.dither: self.engine.post.apply_bayer_dither(surface,c["palette"],22)
        if self.glitch: self.engine.post.apply_vhs_glitch(surface)
        if self.engine.settings.values.get('effects',{}).get('CRT Çizgileri',False): self.engine.post.apply_crt(surface)
        if self.shader_enabled and self.shader.available: self.shader.apply(surface)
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
                try: self.exporter.close()
                except Exception: pass
                self.exporter=None; self.recording=False

    def on_exit(self):
        self.media_stop.set()
        if self.media_thread and self.media_thread.is_alive(): self.media_thread.join(0.3)
        self.audio.stop()
        self.lyrics.close()
        if self.exporter:
            try: self.exporter.close()
            finally: self.exporter=None
        self.shader.close()

def main():
    engine=VisualEngine(1080,720,"Python Görsel Engine V6.0 Studio Edition",60)
    scene_name=engine.settings.values.get('scene','MasterShowcase')
    if scene_name=='ContourRevealScene':
        from scenes.sahne_contour_reveal import ContourRevealScene
        scene=ContourRevealScene(engine)
    elif scene_name=='FractalNatureScene':
        from scenes.sahne_fraktal import FractalNatureScene
        scene=FractalNatureScene(engine)
    elif scene_name=='ASCIIEyeScene':
        from scenes.sahne_ascii_eye import ASCIIEyeScene
        scene=ASCIIEyeScene(engine)
    else:
        scene=MasterShowcase(engine)
    engine.set_scene(scene)
    if hasattr(scene,'theme'):
        saved_theme=engine.settings.values.get('theme')
        if saved_theme in scene.theme.names:
            scene.theme.index=scene.theme.names.index(saved_theme)
    if hasattr(scene,'director'):
        scene.director.enabled=bool(engine.settings.values.get('director',False))
        scene.lyrics.enabled=bool(engine.settings.values.get('lyrics',False))
    engine.run()

if __name__=="__main__":
    main()
