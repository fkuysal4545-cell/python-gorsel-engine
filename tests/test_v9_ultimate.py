import os
os.environ.setdefault("SDL_VIDEODRIVER","dummy")
import subprocess
import unittest
from unittest import mock
import numpy as np
import pygame

from core.color_lut import THEMES,apply_lut,build_lut
from core.soft_atmosphere import MODES,SoftAtmosphere
from effects.v9_pipeline import EFFECTS,rain_refraction,depth_parallax,bass_shockwave,analog_tape,curved_crt,color_ascii,bayer_dither,FeedbackTunnel,bloom
from scenes.sahne_crawler import fabrik
from core.wallpaper_publisher import WallpaperPublisher
from core.dpg_studio import DearPyGuiStudio
from effects.shaders import VERTEX_SHADER,FRAGMENT_SHADER

class V9UltimateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((1,1))
    @classmethod
    def tearDownClass(cls):
        pygame.quit()
    def setUp(self):self.frame=np.zeros((48,64,3),np.uint8);self.frame[:]=(90,130,180)
    def test_fifteen_33_cube_color_luts(self):
        self.assertEqual(len(THEMES),15)
        for name,*_ in THEMES:self.assertEqual(build_lut(name).shape,(33,33,33,3))
    def test_original_lut_is_identity(self):
        self.assertTrue(np.array_equal(apply_lut(self.frame,"Orijinal (Temasız)"),self.frame))
    def test_all_luts_return_rgb_uint8(self):
        for name,*_ in THEMES:
            result=apply_lut(self.frame,name)
            self.assertEqual(result.shape,self.frame.shape);self.assertEqual(result.dtype,np.uint8)
    def test_nine_pixel_transforms_are_shape_stable(self):
        for fn,args in ((rain_refraction,(.2,)),(depth_parallax,(.001,)),(analog_tape,(.2,)),(curved_crt,(.12,)),(bloom,(.5,))):
            result=fn(self.frame,*args);self.assertEqual(result.shape,self.frame.shape)
        self.assertTrue(np.array_equal(bass_shockwave(self.frame,0),self.frame))
        self.assertEqual(bayer_dither(self.frame).shape,self.frame.shape)
        self.assertEqual(color_ascii(self.frame).shape,self.frame.shape)
        self.assertEqual(FeedbackTunnel().apply(self.frame).shape,self.frame.shape)
        self.assertEqual(len(EFFECTS),12)
    def test_twelve_soft_atmospheres_render_at_requested_size(self):
        self.assertEqual(len(MODES),12);layer=SoftAtmosphere((96,64))
        for mode in MODES:
            result=layer.render(mode,1/60)
            if mode=="Kapalı":self.assertIsNone(result)
            else:self.assertEqual(result.get_size(),(96,64))
    def test_fabrik_preserves_lengths_and_reaches_target(self):
        points=np.array([[0,0],[10,0],[20,0],[30,0]],np.float32);lengths=np.array([10,10,10],np.float32)
        solved=fabrik(points,(20,10),lengths)
        self.assertTrue(np.allclose(np.linalg.norm(np.diff(solved,axis=0),axis=1),lengths,atol=.02))
        self.assertLess(np.linalg.norm(solved[-1]-np.array([20,10])),1.0)
    def test_publisher_stop_is_safe_after_finalization_started(self):
        publisher=WallpaperPublisher();publisher.state="processing"
        self.assertFalse(publisher.stop())
    def test_dpg_commands_are_queued_for_engine_thread(self):
        studio=DearPyGuiStudio(type("Engine",(),{})())
        studio._effect(None,True,"Renkli ASCII")
        studio._theme(None,"Blade Runner 2049",None)
        self.assertEqual(studio.poll(),[("effect",("Renkli ASCII",True)),("theme","Blade Runner 2049")])
    def test_gpu_post_shader_has_y_flip_and_gaussian_bloom(self):
        self.assertIn("1.0 - in_uv.y",VERTEX_SHADER)
        self.assertIn("weights[5]",FRAGMENT_SHADER)
        self.assertIn("bloom_strength",FRAGMENT_SHADER)
    def test_no_window_flag_is_used_for_ffmpeg_launch(self):
        source=open("core/wallpaper_publisher.py",encoding="utf-8").read()
        self.assertIn('creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0)',source)

if __name__=="__main__":unittest.main()
