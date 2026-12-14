import os
os.environ.setdefault("SDL_VIDEODRIVER","dummy")
os.environ.setdefault("SDL_AUDIODRIVER","dummy")
import tempfile
import unittest
from pathlib import Path
import numpy as np
import pygame
from audio.stem_separator import StemSeparator
from audio.lyrics_hud import parse_lrc,LyricsHUD
from core.presets import PresetManager
from core.auto_director import AutoDirector
from effects.fractals import l_system,mandelbulb,mandelbulb_slice
from core.studio import SettingsStore,StudioMenu
from core.engine import VisualEngine
from scenes.sahne_crawler import CyberCrawlerScene

class V6StudioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init();pygame.display.set_mode((1,1))
    @classmethod
    def tearDownClass(cls):pygame.quit()
    def test_stem_bands_finite_and_safe(self):
        splitter=StemSeparator(fft_size=1024);t=np.arange(1024)/44100;state=splitter.process(np.sin(2*np.pi*90*t).astype(np.float32))
        self.assertTrue(state["available"]);self.assertTrue(all(np.isfinite(state[k]) for k in ("drums","bass","vocals","melody")))
    def test_lrc_parser(self):self.assertEqual(parse_lrc("[00:12.50]hello")[0],(12.5,"hello"))
    def test_lyrics_fallback(self):
        hud=LyricsHUD();hud.enabled=True;hud.update(.016,0);hud.draw(pygame.Surface((320,200)));hud.close()
    def test_preset_validation_and_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            manager=PresetManager(tmp);manager.apply({"name":"Rain","rain_density":.8,"effects":{"snow":True}});path=manager.save();loaded=PresetManager(tmp).load(path)
            self.assertEqual(loaded["rain_density"],.8);self.assertTrue(loaded["effects"]["snow"])
            with self.assertRaises(ValueError):manager.apply({"rain_density":2})
    def test_director_smoothing(self):
        director=AutoDirector();director.enabled=True;result=director.update(.1,{"drums":1,"bass":1,"vocals":0,"melody":.5})
        self.assertGreater(result["glitch"],0);self.assertTrue(np.isfinite(list(result.values())).all())
    def test_fractal_math(self):
        self.assertGreater(len(l_system(iterations=3)),10);values=mandelbulb(np.array([[0,0,0],[2,2,2]],dtype=np.float32),iterations=3)
        self.assertTrue(np.isfinite(values).all());self.assertEqual(mandelbulb_slice(24,18).shape,(18,24))
    def test_settings_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            store=SettingsStore(Path(tmp)/"settings.json");store.values["director"]=True;store.save()
            self.assertTrue(SettingsStore(Path(tmp)/"settings.json").values["director"])
    def test_cyber_crawler_scene_headless(self):
        engine=VisualEngine(160,120,fps=24)
        scene=CyberCrawlerScene(engine)
        engine.set_scene(scene)
        scene.update(1/60)
        scene.draw(engine.screen)
        self.assertGreater(int(pygame.surfarray.array3d(engine.screen).max()),0)
        scene.on_exit()
        pygame.quit()
        pygame.init()
        pygame.display.set_mode((1,1))
    def test_studio_menu_headless(self):
        menu=StudioMenu();menu.toggle();menu.draw(pygame.Surface((400,450)),SettingsStore().values,[]);self.assertEqual(menu.hit_test(next(rect.center for rect,row in menu.row_rects if row[0]=="scene")),("scene",0));self.assertEqual(len(menu.TABS),5);self.assertEqual(len(menu.THEMES),17);self.assertEqual(len(menu.ATMOSPHERES),12)

if __name__=="__main__":unittest.main()
