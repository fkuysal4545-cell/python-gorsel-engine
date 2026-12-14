import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import numpy as np
import pygame

from core.engine import VisualEngine
from scenes.sahne_enerji_cemberi import NeonEnergyCircleScene


class EnergyCircleHeadlessTests(unittest.TestCase):
    def setUp(self):
        pygame.init()
        pygame.display.set_mode((320, 320))

    def tearDown(self):
        pygame.quit()

    def test_scene_updates_draws_and_stays_finite(self):
        engine = VisualEngine(320, 320, fps=30)
        scene = NeonEnergyCircleScene(engine, seed=11)
        engine.set_scene(scene)
        for _ in range(120):
            scene.update(1.0 / 120.0)
        scene.draw(engine.screen)
        self.assertTrue(np.isfinite(scene.position).all())
        self.assertTrue(np.isfinite(scene.velocity).all())
        self.assertLessEqual(float(np.linalg.norm(scene.position - scene.center)), scene.radius - scene.particle_radius + 1e-6)
        self.assertGreater(float(np.std(pygame.surfarray.array3d(engine.screen))), 0.0)
        scene.on_exit()

    def test_outward_boundary_collision_reflects_velocity(self):
        engine = VisualEngine(320, 320, fps=30)
        scene = NeonEnergyCircleScene(engine, seed=3)
        scene.position = scene.center + np.array([scene.radius + 10.0, 0.0])
        scene.velocity = np.array([240.0, 0.0])
        self.assertTrue(scene._collide_boundary())
        self.assertLess(scene.velocity[0], 0.0)
        self.assertAlmostEqual(float(np.linalg.norm(scene.position - scene.center)), scene.radius - scene.particle_radius, places=5)
        scene.on_exit()

    def test_zero_delta_does_not_change_state(self):
        engine = VisualEngine(320, 320, fps=30)
        scene = NeonEnergyCircleScene(engine, seed=5)
        before = scene.position.copy()
        scene.update(0.0)
        np.testing.assert_array_equal(scene.position, before)
        scene.on_exit()


if __name__ == "__main__":
    unittest.main()
