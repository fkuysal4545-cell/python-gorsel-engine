import os
os.environ.setdefault("SDL_VIDEODRIVER","dummy")
os.environ.setdefault("SDL_AUDIODRIVER","dummy")
import tempfile
import json
import queue
import unittest
from pathlib import Path
import pygame
from PIL import Image
from assets.generate_icon import create_icon
from core.ffmpeg_utils import get_ffmpeg_exe
from core.studio import SettingsStore,StudioMenu
from core.wallpaper_publisher import WallpaperPublisher

class V61ReleaseTests(unittest.TestCase):
    def setUp(self):
        pygame.init()
        pygame.display.set_mode((1,1))

    def tearDown(self):
        pygame.quit()

    def test_procedural_phlox_icon_contains_all_sizes(self):
        with tempfile.TemporaryDirectory() as folder:
            path=create_icon(Path(folder)/"phlox_icon.ico")
            self.assertTrue(path.is_file())
            image=Image.open(path)
            self.assertEqual(image.size,(256,256))
            self.assertEqual(image.format,"ICO")
            self.assertTrue({16,32,64,256}.issubset({size[0] for size in image.ico.sizes()}))

    def test_settings_export_preferences_roundtrip(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"settings.json"
            store=SettingsStore(path)
            store.values.update({"clean_export":False,"duration":"Manuel","quality":"4K","export_fps":30,"fit_mode":"Fill","audio_source":"Mikrofon","watermark":False})
            store.save()
            loaded=SettingsStore(path).values
            self.assertFalse(loaded["clean_export"])
            self.assertEqual(loaded["duration"],"Manuel")
            self.assertEqual(loaded["quality"],"4K")
            self.assertEqual(loaded["export_fps"],30)
            self.assertEqual(loaded["fit_mode"],"Fill")
            self.assertEqual(loaded["audio_source"],"Mikrofon")
            self.assertFalse(loaded["watermark"])

    def test_settings_migrate_legacy_and_malformed_effect_map(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"settings.json"
            path.write_text(json.dumps({"effects":None,"watermark":False,"director":True}),encoding="utf-8")
            values=SettingsStore(path).values
            self.assertIsInstance(values["effects"],dict)
            self.assertFalse(values["effects"]["Engine by Phlox Filigranı"])
            self.assertTrue(values["effects"]["Otomatik Yönetmen"])

    def test_sidebar_contains_scenes_effects_and_file_actions(self):
        menu=StudioMenu()
        menu.toggle()
        settings=SettingsStore().values
        menu.draw(pygame.Surface((480,720)),settings,[])
        self.assertEqual(len(menu.SCENES),4)
        self.assertEqual(len(menu.ATMOSPHERES),6)
        self.assertEqual(len(menu.EFFECTS),9)
        self.assertEqual(len(menu.ACTIONS),5)
        effect_rect=next(rect for rect,row in menu.row_rects if row[0]=="effect" and row[1]=="VHS Glitch")
        self.assertEqual(menu.hit_test(effect_rect.center),("effect","VHS Glitch"))
        atmosphere_rect=next(rect for rect,row in menu.row_rects if row[0]=="atmosphere")
        self.assertEqual(menu.hit_test(atmosphere_rect.center),("atmosphere",))
        menu.scroll_by(-5)
        self.assertGreaterEqual(menu.scroll,0)

    def test_wallpaper_metadata_is_branded_phlox(self):
        metadata=WallpaperPublisher.project_metadata("Phlox Test")
        self.assertEqual(metadata["author"],"Phlox")
        self.assertEqual(metadata["type"],"video")
        self.assertEqual(metadata["preview"],"preview.gif")

    def test_ffmpeg_resolver_is_optional_and_non_crashing(self):
        result=get_ffmpeg_exe()
        self.assertTrue(result is None or isinstance(result,str))

    def test_manual_wallpaper_capture_stops_on_second_toggle(self):
        publisher=WallpaperPublisher()
        publisher.state="capturing"
        publisher._capture_queue=queue.Queue()
        self.assertTrue(publisher.stop())
        self.assertEqual(publisher.state,"processing")
        self.assertIsNone(publisher._capture_queue.get_nowait())

if __name__=="__main__":
    unittest.main()
