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
from core.themes import ThemeManager
from core.engine import VisualEngine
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
            store.values.update({"clean_export":False,"duration":"Manuel","quality":"4K","export_fps":30,"fit_mode":"Fill","audio_source":"Mikrofon","watermark":False,"export_format":"portrait"})
            store.save()
            loaded=SettingsStore(path).values
            self.assertFalse(loaded["clean_export"])
            self.assertEqual(loaded["duration"],"Manuel")
            self.assertEqual(loaded["quality"],"4K")
            self.assertEqual(loaded["export_fps"],30)
            self.assertEqual(loaded["fit_mode"],"Fill")
            self.assertEqual(loaded["audio_source"],"Mikrofon")
            self.assertFalse(loaded["watermark"])
            self.assertEqual(loaded["export_format"],"portrait")

    def test_settings_migrate_legacy_and_malformed_effect_map(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"settings.json"
            path.write_text(json.dumps({"effects":None,"watermark":False,"director":True}),encoding="utf-8")
            values=SettingsStore(path).values
            self.assertIsInstance(values["effects"],dict)
            self.assertFalse(values["effects"]["Phlox Filigranı"])
            self.assertTrue(values["effects"]["Otomatik Yönetmen"])

    def test_four_tab_frosted_sidebar_has_all_controls(self):
        menu=StudioMenu()
        menu.toggle()
        settings=SettingsStore().values
        surface=pygame.Surface((480,720))
        menu.draw(surface,settings,[])
        self.assertEqual(len(menu.TABS),5)
        self.assertEqual(menu.TABS[-1],"Kayıt")
        self.assertEqual(len(menu.SCENES),9)
        self.assertEqual(len(menu.THEMES),17)
        self.assertEqual(len(menu.ATMOSPHERES),12)
        self.assertEqual(len(menu.EFFECTS),13)
        scene_rect=next(rect for rect,row in menu.row_rects if row[0]=="scene")
        self.assertEqual(menu.hit_test(scene_rect.center),("scene",0))
        menu.tab=1
        menu.draw(surface,settings,[])
        theme_rect=next(rect for rect,row in menu.row_rects if row[0]=="theme" and row[1]==0)
        self.assertEqual(menu.hit_test(theme_rect.center),("theme",0))
        menu.tab=2
        menu.draw(surface,settings,[])
        effect_rect=next(rect for rect,row in menu.row_rects if row[0]=="effect" and row[1]=="Sinematik VHS")
        self.assertEqual(menu.hit_test(effect_rect.center),("effect","Sinematik VHS"))
        menu.tab=3
        menu.draw(surface,settings,[])
        atmosphere_rect=next(rect for rect,row in menu.row_rects if row[0]=="atmosphere" and row[1]=="Şimşekli Fırtına")
        self.assertEqual(menu.hit_test(atmosphere_rect.center),("atmosphere","Şimşekli Fırtına"))
        menu.tab=4
        menu.draw(surface,settings,[])
        format_rect=next(rect for rect,row in menu.row_rects if row[0]=="selector" and row[1]=="format")
        self.assertEqual(menu.hit_test(format_rect.center),("selector","format"))
        menu.scroll_by(-5)
        self.assertGreaterEqual(menu.scroll,0)


    def test_ten_theme_palette_registry(self):
        manager=ThemeManager()
        self.assertEqual(len(manager.names),11)
        for name in manager.names:
            theme=manager.select(name)
            self.assertTrue(theme["palette"])
            self.assertTrue(all(len(color)==3 for color in theme["palette"]))
            self.assertEqual(len(theme["primary"]),3)

    def test_portrait_and_landscape_preview_switch(self):
        engine=VisualEngine(320,240,fps=24)
        self.assertEqual(engine.screen.get_size(),(320,240))
        self.assertEqual(engine.scene_surface.get_size(),(320,240))
        engine.apply_export_format("portrait")
        self.assertEqual((engine.w,engine.h),(540,960))
        self.assertEqual(engine.scene_surface.get_size(),(540,960))
        if pygame.display.get_driver()!="dummy":
            self.assertEqual(engine.screen.get_size(),(540,960))
        engine.apply_export_format("landscape")
        self.assertEqual((engine.w,engine.h),(960,540))
        self.assertEqual(engine.scene_surface.get_size(),(960,540))
        if pygame.display.get_driver()!="dummy":
            self.assertEqual(engine.screen.get_size(),(960,540))
        pygame.quit()
        pygame.init()
        pygame.display.set_mode((1,1))

    def test_sidebar_actions_update_persistent_engine_settings(self):
        engine=VisualEngine(160,120,fps=24)
        engine.export_format="landscape"
        engine.settings.values["export_format"]="landscape"
        engine._studio_action(("theme",10))
        self.assertEqual(engine.settings.values["theme"],"AMBER_CRT")
        self.assertEqual(engine.theme_manager.current["label"],"Amber CRT")
        engine._studio_action(("atmosphere","Büyülü Ateşböcekleri & Bokeh"))
        self.assertEqual(engine.settings.values["atmosphere"],"Büyülü Ateşböcekleri & Bokeh")
        engine._studio_action(("effect","VHS Glitch"))
        self.assertTrue(engine.settings.values["effects"]["VHS Glitch"])
        engine._studio_action(("switch","clean_export"))
        self.assertFalse(engine.settings.values["clean_export"])
        engine._studio_action(("selector","format"))
        self.assertEqual(engine.screen.get_size(),(540,960))
        engine._studio_action(("selector","format"))
        self.assertEqual(engine.screen.get_size(),(960,540))
        pygame.quit()
        pygame.init()
        pygame.display.set_mode((1,1))

    def test_all_ten_atmospheres_render_headlessly(self):
        engine=VisualEngine(160,120,fps=24)
        surface=pygame.Surface((160,120))
        for mode in StudioMenu.ATMOSPHERES:
            engine.settings.values["atmosphere"]=mode
            engine._draw_atmosphere(surface,1/60)
        self.assertEqual(len(StudioMenu.ATMOSPHERES),12)
        pygame.quit()
        pygame.init()
        pygame.display.set_mode((1,1))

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
