import os
os.environ.setdefault("SDL_VIDEODRIVER","dummy")
os.environ.setdefault("SDL_AUDIODRIVER","dummy")
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import pygame

from core.gallery import GalleryVault
from core.studio import StudioMenu
from core.exporter import VideoExporter
from core.media_loader import MediaLoader
from audio.lyrics_hud import LyricsHUD
from core.engine import PostProcessor


class GalleryPerformanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((640,800))

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def test_gallery_saves_thumbnail_and_full_scene_state(self):
        with tempfile.TemporaryDirectory() as folder:
            vault=GalleryVault(folder)
            scene=SimpleNamespace(seed=123456,media_loader=SimpleNamespace(source_path="C:/art/rose.png"))
            surface=pygame.Surface((540,960))
            surface.fill((24,80,120))
            settings={"scene":"MasterShowcase","theme":"AMBER_CRT","atmosphere":"Loş Kar","effects":{"CRT Çizgileri":True},"quality":"4K"}
            saved=vault.save(scene,surface,settings,name="Amber Rose")
            self.assertTrue((Path(saved["folder"])/"thumb.png").is_file())
            self.assertTrue((Path(saved["folder"])/"scene.json").is_file())
            loaded=vault.load(saved["id"])
            self.assertEqual(loaded["seed"],123456)
            self.assertEqual(loaded["theme"],"AMBER_CRT")
            self.assertEqual(loaded["effects"]["CRT Çizgileri"],True)
            self.assertEqual(loaded["image_path"],"C:/art/rose.png")
            thumb=vault.thumbnail(saved)
            self.assertLessEqual(thumb.get_width(),320)
            self.assertLessEqual(thumb.get_height(),180)
            self.assertEqual(len(vault.list_entries()),1)
            self.assertTrue(vault.delete(saved["id"]))
            self.assertEqual(vault.list_entries(),[])

    def test_gallery_rejects_path_traversal(self):
        with tempfile.TemporaryDirectory() as folder:
            vault=GalleryVault(folder)
            with self.assertRaises(FileNotFoundError):
                vault.load("../outside")

    def test_gallery_tab_draws_cards_and_supports_load_delete(self):
        menu=StudioMenu()
        menu.toggle()
        menu.tab=4
        surface=pygame.Surface((640,800))
        thumb=pygame.Surface((160,90))
        entries=[{"id":"scene-1","name":"Amber Rose","thumbnail":thumb,"saved_at":"2026-12-14"}]
        menu.draw(surface,{},[],entries)
        card=next(rect for rect,row in menu.row_rects if row[0]=="gallery_item")
        self.assertEqual(menu.hit_test((card.x+150,card.centery)),("gallery_load","scene-1"))
        self.assertEqual(menu.hit_test((card.right-24,card.centery)),("gallery_delete","scene-1"))
        save=next(rect for rect,row in menu.row_rects if row[0]=="action" and row[1]=="gallery_save")
        self.assertEqual(menu.hit_test(save.center),("action","gallery_save"))

    def test_frosted_blur_surface_is_reused_on_alternate_frames(self):
        menu=StudioMenu()
        menu.toggle()
        surface=pygame.Surface((640,800))
        menu.draw(surface,{},[])
        first=menu.blur_cache
        menu.draw(surface,{},[])
        self.assertIs(menu.blur_cache,first)
        menu.draw(surface,{},[])
        self.assertIsNot(menu.blur_cache,first)

    def test_exporter_allocates_reusable_full_resolution_frame_buffer(self):
        exporter=VideoExporter(3840,2160,60)
        self.assertEqual(exporter._frame_buffer.shape,(2160,3840,3))
        self.assertEqual(exporter._frame_buffer.dtype.name,"uint8")
        self.assertEqual(exporter._frame_buffer.nbytes,3840*2160*3)

    def test_media_render_cache_reuses_scaled_frame(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"source.png"
            source=pygame.Surface((64,64))
            source.fill((220,90,40))
            pygame.image.save(source,str(path))
            loader=MediaLoader(post=False)
            loader.load(path)
            surface=pygame.Surface((160,120))
            target=pygame.Rect(10,10,100,80)
            loader.draw(surface,target)
            first=loader._render_cache_surface
            loader.draw(surface,target)
            self.assertIs(loader._render_cache_surface,first)
            self.assertEqual(loader.source_path,str(path.resolve()))

    def test_bayer_and_vhs_effects_use_reusable_buffers(self):
        processor=PostProcessor(64,48)
        surface=pygame.Surface((64,48))
        surface.fill((125,90,210))
        palette=((0,0,0),(255,255,255),(120,90,210))
        processor.apply_bayer_dither(surface,palette,24)
        pixels=pygame.surfarray.array3d(surface)
        colors={tuple(color) for color in pixels.reshape(-1,3)}
        self.assertTrue(colors.issubset(set(palette)))
        processor.trigger_glitch(2)
        processor.update(1/60)
        processor.apply_vhs_glitch(surface)
        self.assertEqual(processor.vhs_buffer.shape,(64,48,3))

    def test_lyrics_hud_reuses_rendered_line(self):
        hud=LyricsHUD()
        hud.enabled=True
        hud.current="A neon river in the night"
        surface=pygame.Surface((640,800))
        hud.draw(surface)
        cached=dict(hud._render_cache)
        hud.draw(surface)
        self.assertEqual(set(hud._render_cache),set(cached))
        for key,value in cached.items():
            self.assertIs(hud._render_cache[key],value)


if __name__=="__main__":
    unittest.main()
