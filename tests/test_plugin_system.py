import os
os.environ.setdefault("SDL_VIDEODRIVER","dummy")
os.environ.setdefault("SDL_AUDIODRIVER","dummy")
import tempfile
from pathlib import Path
import pygame
import unittest
from core.plugin_loader import PluginManager

class TestPluginSystem(unittest.TestCase):
    def test_external_plugin_discovery_and_lifecycle(self):
        with tempfile.TemporaryDirectory() as folder:
            source=Path(folder)/"heartbeat.py"
            source.write_text(
                "class Plugin:\n"
                "    name='Heartbeat test'\n"
                "    def __init__(self, engine): self.engine=engine; self.enabled=False; self.ticks=0\n"
                "    def update(self, dt): self.ticks += 1\n"
                "    def draw(self, surface): self.engine.drawn += 1\n",
                encoding="utf-8"
            )
            class Engine:
                drawn=0
            manager=PluginManager(Engine(),folder)
            self.assertIn("heartbeat",manager.plugins)
            self.assertEqual(manager.snapshot()[0][1],"Heartbeat test")
            manager.set_enabled("heartbeat",True)
            manager.update(1/60)
            pygame.init()
            surface=pygame.Surface((32,32))
            manager.draw(surface)
            pygame.quit()
            self.assertEqual(manager.plugins["heartbeat"].ticks,1)
            self.assertEqual(manager.plugins["heartbeat"].engine.drawn,1)

    def test_invalid_plugin_is_reported_without_stopping_scan(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder,"broken.py").write_text("raise RuntimeError('broken')",encoding="utf-8")
            manager=PluginManager(object(),folder)
            self.assertIn("broken",manager.errors)
