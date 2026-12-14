import os
os.environ.setdefault("SDL_VIDEODRIVER","dummy")
os.environ.setdefault("SDL_AUDIODRIVER","dummy")
import unittest
import numpy as np
import pygame
from core.engine import VisualEngine
from core.studio import StudioMenu
from scenes.sahne_ascii_eye import ASCIIEyeScene,ASCII_RAMP,smoothstep


class ASCIIEyeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((1,1))

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def test_ramp_exact_and_trailing_space(self):
        self.assertEqual(len(ASCII_RAMP),70)
        self.assertTrue(ASCII_RAMP.startswith("$@B%8&WM#*oahkbdpqwmZO0QLCJUYXzcvunxrjft/"))
        self.assertIn(chr(34),ASCII_RAMP)
        self.assertEqual(ASCII_RAMP[-1]," ")

    def test_smoothstep_endpoints(self):
        self.assertAlmostEqual(float(smoothstep(0,1,0)),0.0)
        self.assertAlmostEqual(float(smoothstep(0,1,1)),1.0)
        self.assertAlmostEqual(float(smoothstep(0,1,0.5)),0.5)

    def test_vectorized_luminance_is_finite(self):
        engine=VisualEngine(240,160,fps=24)
        scene=ASCIIEyeScene(engine,columns=80)
        value=scene._luminance()
        self.assertEqual(value.shape,(80,scene.rows))
        self.assertTrue(np.isfinite(value).all())
        scene.invert_mix=1.0
        inverted=scene._luminance()
        self.assertTrue(np.isfinite(inverted).all())
        pygame.quit()
        pygame.init()
        pygame.display.set_mode((1,1))

    def test_headless_draw_and_mouse_follow(self):
        engine=VisualEngine(240,160,fps=24)
        scene=ASCIIEyeScene(engine,columns=80)
        engine.mouse_position=(220,20)
        scene.update(1/30)
        self.assertGreater(float(scene.pupil[0]),0)
        self.assertLess(float(scene.pupil[1]),0)
        scene.draw(engine.screen)
        self.assertGreater(int(pygame.surfarray.array3d(engine.screen).max()),0)
        pygame.quit()
        pygame.init()
        pygame.display.set_mode((1,1))

    def test_menu_mentions_ascii_eye(self):
        self.assertIn("Crimson Eye Bloom",StudioMenu.SCENES)


if __name__=="__main__":
    unittest.main()
