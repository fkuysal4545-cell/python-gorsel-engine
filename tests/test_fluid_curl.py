import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import numpy as np
import pygame

from core.engine import VisualEngine
from effects.advanced_math import curl_noise_2d, gravity_well_force, shockwave_impulse, vorticity_2d, vortex_force
from scenes.sahne_fluid_curl import FluidCurlScene


class AdvancedMathTests(unittest.TestCase):
    def test_curl_field_is_finite_and_divergence_free(self):
        points = np.array([[20.0, 30.0], [110.0, 75.0], [250.0, 190.0]])
        velocity = curl_noise_2d(points, time=1.2)
        self.assertEqual(velocity.shape, points.shape)
        self.assertTrue(np.isfinite(velocity).all())
        epsilon = 0.05
        dx = np.array([epsilon, 0.0])
        dy = np.array([0.0, epsilon])
        dvx_dx = (curl_noise_2d(points + dx, 1.2)[:, 0] - curl_noise_2d(points - dx, 1.2)[:, 0]) / (2 * epsilon)
        dvy_dy = (curl_noise_2d(points + dy, 1.2)[:, 1] - curl_noise_2d(points - dy, 1.2)[:, 1]) / (2 * epsilon)
        self.assertLess(float(np.max(np.abs(dvx_dx + dvy_dy))), 0.02)
        measured_curl = (curl_noise_2d(points + dy, 1.2)[:, 0] - curl_noise_2d(points - dy, 1.2)[:, 0]) / (2 * epsilon)
        measured_curl = -measured_curl + (curl_noise_2d(points + dx, 1.2)[:, 1] - curl_noise_2d(points - dx, 1.2)[:, 1]) / (2 * epsilon)
        np.testing.assert_allclose(vorticity_2d(points, 1.2), measured_curl, atol=0.002, rtol=0.03)

    def test_mouse_force_modes_are_finite_and_vectorized(self):
        points = np.array([[0.0, 0.0], [10.0, 20.0], [100.0, 80.0]])
        center = np.array([20.0, 20.0])
        for force in (vortex_force(points, center, (12.0, -4.0)), gravity_well_force(points, center), shockwave_impulse(points, center, 20.0)):
            self.assertEqual(force.shape, points.shape)
            self.assertTrue(np.isfinite(force).all())

    def test_invalid_curl_input_rejected(self):
        with self.assertRaises(ValueError):
            curl_noise_2d(np.zeros((3, 3)))


class FluidCurlHeadlessTests(unittest.TestCase):
    def setUp(self):
        pygame.init()
        pygame.display.set_mode((1, 1))

    def tearDown(self):
        pygame.quit()

    def test_8000_particles_update_and_draw_headlessly(self):
        engine = VisualEngine(320, 240, fps=30)
        scene = FluidCurlScene(engine, particle_count=8000, seed=5)
        scene.update(1.0 / 120.0)
        scene.draw(engine.screen)
        self.assertEqual(scene.positions.shape, (8000, 2))
        self.assertTrue(np.isfinite(scene.positions).all())
        self.assertTrue(np.isfinite(scene.velocities).all())
        self.assertGreater(float(np.std(pygame.surfarray.array3d(engine.screen))), 0.0)

    def test_mouse_modes_and_double_click(self):
        engine = VisualEngine(320, 240, fps=30)
        scene = FluidCurlScene(engine, particle_count=256, seed=9)
        scene.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(120, 90), timestamp=1000))
        self.assertTrue(scene.left_down)
        scene.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=3, pos=(140, 100), timestamp=1100))
        self.assertTrue(scene.right_down)
        scene.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(150, 110), timestamp=1200))
        self.assertEqual(scene.shock_age, 0.0)
        scene.update(1.0 / 120.0)
        self.assertTrue(np.isfinite(scene.velocities).all())
