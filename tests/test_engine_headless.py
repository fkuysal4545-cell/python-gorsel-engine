import gc
import os
import tracemalloc
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import numpy as np
import pygame

from core.engine import Scene, VisualEngine


class QAProbeScene(Scene):
    def update(self, dt):
        self.last_dt = dt

    def draw(self, surface):
        surface.fill((18, 42, 86))
        pygame.draw.circle(surface, (230, 245, 255), (surface.get_width() // 2, surface.get_height() // 2), 18)


class HeadlessEngineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((1, 1))

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def test_frame_is_not_black(self):
        engine = VisualEngine(160, 120, fixed_step=1.0 / 120.0)
        scene = QAProbeScene(engine)
        engine.set_scene(scene)
        engine.step(1.0 / 30.0)
        scene.draw(engine.screen)
        pixels = pygame.surfarray.array3d(engine.screen)
        self.assertGreater(float(np.std(pixels)), 0.0)
        self.assertGreater(int(pixels.max()), 0)
        pygame.quit()

    def test_dt_is_clamped_and_substeps_bounded(self):
        pygame.init()
        pygame.display.set_mode((1, 1))
        engine = VisualEngine(80, 60, fixed_step=1.0 / 120.0, max_substeps=8)
        scene = QAProbeScene(engine)
        engine.set_scene(scene)
        steps = engine.step(0.8)
        self.assertLessEqual(engine.last_frame_dt, 0.05)
        self.assertLessEqual(steps, 8)
        self.assertLessEqual(engine.last_substep_count, 8)
        pygame.quit()

    def test_repeated_step_memory_is_bounded(self):
        pygame.init()
        pygame.display.set_mode((1, 1))
        engine = VisualEngine(64, 64)
        engine.set_scene(QAProbeScene(engine))
        tracemalloc.start()
        for _ in range(20):
            engine.step(1.0 / 60.0)
        gc.collect()
        first = tracemalloc.get_traced_memory()[0]
        for _ in range(120):
            engine.step(1.0 / 60.0)
        gc.collect()
        second = tracemalloc.get_traced_memory()[0]
        tracemalloc.stop()
        self.assertLess(second - first, 256 * 1024)
        pygame.quit()


if __name__ == "__main__":
    unittest.main()
