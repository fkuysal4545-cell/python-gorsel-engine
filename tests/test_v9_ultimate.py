import os
os.environ.setdefault("SDL_VIDEODRIVER","dummy")
os.environ.setdefault("SDL_AUDIODRIVER","dummy")
import unittest
from pathlib import Path
import numpy as np
import pygame

from core.color_lut import THEMES,apply_lut,build_lut
from effects.atmosphere_shaders import FRAGMENTS
from core.studio import GlassControlPanel,StudioMenu,load_tr_font
from core.code_panel import LiveCodePanel
from core.wallpaper_publisher import WallpaperPublisher
from effects.v9_pipeline import EFFECTS,rain_refraction,depth_parallax,bass_shockwave,analog_tape,curved_crt,color_ascii,bayer_dither,FeedbackTunnel,bloom
from effects.raindrop_glass import RAINDROP_FRAG
from effects.pixel_sort import apply_pixel_sort
from effects.fabrik import fabrik_step

class V10StudioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((1,1))
    @classmethod
    def tearDownClass(cls):
        pygame.quit()
    def setUp(self):
        self.frame=np.zeros((48,64,3),np.uint8)
        self.frame[:]=(90,130,180)
    def test_seventeen_cinematic_luts_and_original_identity(self):
        self.assertEqual(len(THEMES),17)
        self.assertEqual(len(StudioMenu.THEMES),17)
        self.assertEqual(StudioMenu.THEMES[0],"Orijinal (Temasız)")
        self.assertTrue(np.array_equal(apply_lut(self.frame,"Orijinal (Temasız)"),self.frame))
        for name,*_ in THEMES:
            self.assertEqual(tuple(table.shape for table in build_lut(name)),((256,),(256,),(256,)))
            result=apply_lut(self.frame,name)
            self.assertEqual(result.dtype,np.uint8)
            self.assertEqual(result.shape,self.frame.shape)
    def test_glass_panel_is_single_window_five_tabs_and_scrollable(self):
        panel=GlassControlPanel()
        self.assertEqual(panel.TABS,("Sahneler","Temalar","Efektler","Atmosfer","Kayıt"))
        panel.toggle()
        screen=pygame.Surface((960,540))
        panel.draw(screen,{"color_theme":"Orijinal (Temasız)","effects":{},"atmosphere":"Kapalı"},[])
        self.assertTrue(panel.open)
        self.assertEqual(panel.rect.width,440)
        self.assertEqual(panel.THEMES[0],"Orijinal (Temasız)")
        self.assertTrue(panel.rect.right<=screen.get_width())
    def test_seven_modern_gl_atmosphere_programs_are_registered(self):
        self.assertEqual(len(FRAGMENTS),7)
        self.assertEqual(set(FRAGMENTS),{"Snowfall","Rainier Mood","Matrix Rain","God Rays","Sakura","Storm","Tron Grid"})
        self.assertTrue(all("void main()" in source for source in FRAGMENTS.values()))
    def test_image_effects_are_shape_stable(self):
        for fn,args in ((rain_refraction,(.2,)),(depth_parallax,(.001,)),(analog_tape,(.2,)),(curved_crt,(.12,)),(bloom,(.5,))):
            self.assertEqual(fn(self.frame,*args).shape,self.frame.shape)
        self.assertIn("rainLayer",RAINDROP_FRAG)
        self.assertIn("#version 330",RAINDROP_FRAG)
        self.assertEqual(bass_shockwave(self.frame,0).shape,self.frame.shape)
        self.assertEqual(bayer_dither(self.frame).shape,self.frame.shape)
        self.assertEqual(color_ascii(self.frame).shape,self.frame.shape)
        self.assertEqual(FeedbackTunnel().apply(self.frame).shape,self.frame.shape)
        self.assertEqual(apply_pixel_sort(self.frame,.8).shape,self.frame.shape)
        self.assertIn("Kim Asendorf Pixel Sorting",EFFECTS)
        self.assertIn("Canlı Kod Paneli",EFFECTS)
    def test_fabrik_preserves_link_lengths_and_reaches_target(self):
        points=np.array([[0,0],[10,0],[20,0],[30,0]],np.float32)
        lengths=np.array([10,10,10],np.float32)
        solved=fabrik_step(points.copy(),np.array([20,10],np.float32),lengths,iters=12)
        self.assertTrue(np.allclose(np.linalg.norm(np.diff(solved,axis=0),axis=1),lengths,atol=.02))
        self.assertLess(np.linalg.norm(solved[-1]-np.array([20,10])),1.0)
    def test_wallpaper_stop_is_idempotent_while_processing(self):
        publisher=WallpaperPublisher()
        publisher.state="processing"
        self.assertFalse(publisher.stop())
    def test_ffmpeg_launches_hide_console_windows(self):
        exporter=Path("core/exporter.py").read_text(encoding="utf-8")
        publisher=Path("core/wallpaper_publisher.py").read_text(encoding="utf-8")
        self.assertIn('creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0)',exporter)
        self.assertIn('creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0)',publisher)
    def test_dearpygui_is_removed_from_runtime(self):
        self.assertFalse(Path("core/dpg_studio.py").exists())
        self.assertNotIn("dearpygui",Path("requirements.txt").read_text(encoding="utf-8").lower())
        self.assertNotIn("dpg_studio",Path("core/engine.py").read_text(encoding="utf-8"))
    def test_live_code_panel_can_show_active_effect_source(self):
        panel=LiveCodePanel()
        path,source=panel.source_for(object(),{"Kim Asendorf Pixel Sorting":True})
        self.assertEqual(path.name,"pixel_sort.py")
        self.assertIn("def apply_pixel_sort",source)
        panel_source=Path("core/code_panel.py").read_text(encoding="utf-8")
        self.assertIn("def build_code_image",panel_source)
        self.assertIn("running",panel_source)
    def test_no_dpg_and_v10_documentation(self):
        readme=Path("README.md").read_text(encoding="utf-8")
        self.assertIn("V10.0",readme)
        self.assertIn("Glassmorphism",readme)
        self.assertIn("Oppenheimer IMAX",readme)

if __name__=="__main__":unittest.main()
