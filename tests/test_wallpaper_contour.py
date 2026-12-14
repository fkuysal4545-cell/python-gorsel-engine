import os
os.environ.setdefault("SDL_VIDEODRIVER","dummy")
os.environ.setdefault("SDL_AUDIODRIVER","dummy")
import sys
import unittest
from unittest.mock import patch

import numpy as np
import pygame

from core.engine import VisualEngine
from core.wallpaper_publisher import WallpaperPublisher
from effects.contour_reveal import ContourReveal

class WallpaperPublisherTests(unittest.TestCase):
    def test_project_metadata_schema(self):
        data=WallpaperPublisher.project_metadata("Neon Scene")
        self.assertEqual(data["type"],"video")
        self.assertEqual(data["file"],"wallpaper.mp4")
        self.assertEqual(data["preview"],"preview.gif")
        self.assertEqual(data["tags"],["Cyberpunk","Retro","Audio Responsive","Abstract"])
        self.assertIn("general",data)

    def test_seamless_crossfade_keeps_frame_count_and_temporal_seam(self):
        frames=[np.full((3,4,3),index,dtype=np.uint8) for index in range(12)]
        result=WallpaperPublisher.crossfade_frames(frames,3)
        self.assertEqual(len(result),len(frames)-3)
        self.assertTrue(np.array_equal(result[0],frames[3]))
        self.assertTrue(np.array_equal(result[-1],frames[2]))
        self.assertLess(abs(int(result[-1][0,0,0])-int(result[0][0,0,0])),3)

    def test_scene_slug_and_capture_lifecycle(self):
        publisher=WallpaperPublisher(output_root="unused",width=64,height=36,fps=10,duration=1,crossfade_seconds=0.1)
        self.assertEqual(publisher.slugify("Contour Reveal Scene"),"contour_reveal_scene")
        publisher.start("ContourRevealScene")
        self.assertEqual(publisher.poll()["state"],"capturing")
        publisher.close()
        self.assertEqual(publisher.poll()["state"],"cancelled")

class ContourRevealTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((1,1))

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    @staticmethod
    def sample_image():
        image=np.zeros((72,96,3),dtype=np.uint8)
        image[12:60,18:78]=[230,180,90]
        image[24:48,30:66]=[25,220,180]
        return image

    def test_opencv_contours_and_timeline_phases(self):
        reveal=ContourReveal(self.sample_image())
        self.assertGreater(len(reveal.contours),0)
        reveal.timeline.seek(8.0)
        self.assertGreater(reveal.fill_progress,0.0)
        reveal.timeline.seek(15.0)
        self.assertGreater(reveal.quote_alpha,0.0)
        surface=pygame.Surface((320,240))
        reveal.draw(surface)
        self.assertGreater(int(pygame.surfarray.array3d(surface).max()),0)

    def test_numpy_sobel_fallback(self):
        with patch.dict(sys.modules,{"cv2":None}):
            reveal=ContourReveal(self.sample_image())
        self.assertGreater(int(reveal.edge_map.max()),0)
        self.assertGreater(len(reveal.contours),0)

    def test_empty_scene_and_photo_surface_load(self):
        reveal=ContourReveal()
        surface=pygame.Surface((200,120))
        reveal.draw(surface)
        photo=pygame.Surface((64,48))
        photo.fill((210,100,160))
        reveal.load(photo)
        reveal.timeline.seek(18.0)
        reveal.draw(surface)
        self.assertAlmostEqual(reveal.shimmer_progress,1.0)

class EngineWallpaperControlsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((1,1))

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def test_f10_starts_shared_wallpaper_capture(self):
        engine=VisualEngine(160,120,fps=24)
        class DemoScene:
            pass
        scene=DemoScene()
        engine.active_scene=scene
        self.assertTrue(engine._start_wallpaper_capture())
        self.assertEqual(engine.wallpaper_publisher.poll()["state"],"capturing")
        engine.wallpaper_publisher.close(wait=True)

    def test_f11_borderless_preview_toggles_and_restores_size(self):
        engine=VisualEngine(160,120,fps=24)
        original=(engine.w,engine.h)
        self.assertTrue(engine.toggle_borderless_preview())
        self.assertTrue(engine.borderless_preview)
        self.assertFalse(engine.toggle_borderless_preview())
        self.assertEqual((engine.w,engine.h),original)
