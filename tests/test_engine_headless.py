import gc
import importlib
import os
import sys
import tempfile
import tracemalloc
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import numpy as np
import pygame

from core.engine import PostProcessor, Scene, VisualEngine


class QAProbeScene(Scene):
    def update(self, dt):
        self.last_dt = dt

    def draw(self, surface):
        surface.fill((18, 42, 86))
        pygame.draw.circle(surface, (230, 245, 255), (surface.get_width() // 2, surface.get_height() // 2), 18)


class HeadlessEngineTests(unittest.TestCase):
    def setUp(self):
        pygame.init()
        pygame.display.set_mode((1, 1))

    def tearDown(self):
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


    def test_ping_pong_feedback_reuses_previous_frame(self):
        processor = PostProcessor(80, 60)
        frame = pygame.Surface((80, 60)).convert()
        frame.fill((180, 90, 40))
        processor.apply_feedback(frame, zoom=1.0, decay=0.92, rotation=0.0)
        self.assertTrue(processor.feedback_valid)
        first_index = processor.feedback_index
        frame.fill((0, 0, 0))
        processor.apply_feedback(frame, zoom=1.0, decay=0.92, rotation=0.0)
        pixel = pygame.surfarray.array3d(frame)[40, 30]
        self.assertGreater(int(pixel.max()), 0)
        self.assertLess(int(pixel.max()), 180)
        self.assertNotEqual(processor.feedback_index, first_index)

    def test_hot_reload_updates_scene_class_without_replacing_instance(self):
        with tempfile.TemporaryDirectory() as folder:
            module_name = 'qa_hot_reload_probe'
            path = os.path.join(folder, module_name + '.py')
            initial = 'from core.engine import Scene\nclass ProbeScene(Scene):\n    marker = 1\n'
            with open(path, 'w', encoding='utf-8') as handle:
                handle.write(initial)
            sys.path.insert(0, folder)
            try:
                importlib.invalidate_caches()
                module = importlib.import_module(module_name)
                engine = VisualEngine(80, 60)
                scene = module.ProbeScene(engine)
                engine.set_scene(scene)
                self.assertTrue(engine.watch_scene_file(path, module_name, 'ProbeScene', poll_interval=0.05))
                changed = 'from core.engine import Scene\nclass ProbeScene(Scene):\n    marker = 222\n    updated_live = True\n'
                with open(path, 'w', encoding='utf-8') as handle:
                    handle.write(changed)
                stat = os.stat(path)
                os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns + 2_000_000_000))
                self.assertTrue(engine._check_hot_reload(force=True))
                self.assertIs(engine.active_scene, scene)
                self.assertEqual(scene.marker, 222)
                self.assertTrue(scene.updated_live)
                self.assertIsNone(engine.hot_reload_error)
            finally:
                sys.path.remove(folder)
                sys.modules.pop(module_name, None)
                importlib.invalidate_caches()

if __name__ == "__main__":
    unittest.main()
