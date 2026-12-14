import os
os.environ.setdefault("SDL_VIDEODRIVER","dummy")
os.environ.setdefault("SDL_AUDIODRIVER","dummy")
import unittest
import pygame
from core.studio import StudioMenu

class EngineStub:
    w=320
    h=180
    mouse_position=(160,90)
    stem_state={"bass":.2}

class V10SceneTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((1,1))
    @classmethod
    def tearDownClass(cls):
        pygame.quit()
    def test_scene_registry_has_all_ten_new_scenes(self):
        self.assertEqual(len(StudioMenu.SCENES),10)
        self.assertIn("Ocean Drive 1986",StudioMenu.SCENES)
        self.assertIn("Glowing Lilies",StudioMenu.SCENES)
    def test_procedural_scene_draw_paths(self):
        from scenes.sahne_glowing_lilies import GlowingLiliesScene
        from scenes.sahne_upside_down import UpsideDownScene
        from scenes.sahne_gotham_noir import GothamNoirScene
        from scenes.sahne_titan_omnitrix import TitanOmnitrixScene
        from scenes.sahne_ocean_drive import OceanDriveScene
        engine=EngineStub()
        surface=pygame.Surface((engine.w,engine.h))
        for cls in (GlowingLiliesScene,UpsideDownScene,GothamNoirScene,TitanOmnitrixScene,OceanDriveScene):
            scene=cls(engine)
            scene.update(1/60)
            scene.draw(surface)
            self.assertEqual(surface.get_size(),(engine.w,engine.h))
            scene.on_exit()
    def test_crawler_exposes_requested_fabrik_step(self):
        import numpy as np
        from scenes.sahne_crawler import fabrik_step
        points=np.array([[0,0],[10,0],[20,0]],dtype=np.float32)
        solved=fabrik_step(points,np.array([15,8],dtype=np.float32),np.array([10,10],dtype=np.float32),iters=8)
        self.assertTrue(np.isfinite(solved).all())
        self.assertAlmostEqual(float(np.linalg.norm(solved[1]-solved[0])),10,places=2)
        self.assertAlmostEqual(float(np.linalg.norm(solved[2]-solved[1])),10,places=2)

if __name__=="__main__":unittest.main()
