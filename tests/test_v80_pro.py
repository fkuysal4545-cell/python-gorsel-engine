import os
os.environ.setdefault("SDL_VIDEODRIVER","dummy")
os.environ.setdefault("SDL_AUDIODRIVER","dummy")
import pygame
import numpy as np
from core.engine import VisualEngine
from core.studio import SettingsStore,StudioMenu
from scenes.sahne_fraktal import FractalNatureScene
from scenes.sahne_ascii_eye import ASCIIEyeScene
from scenes.welcome import WelcomeScene
from effects.eye_raymarch import FRAGMENT

def setup_module():
    pygame.init()
    pygame.display.set_mode((1,1))

def teardown_module():
    pygame.quit()

def test_sidebar_uses_compact_five_tabs_and_three_real_scenes():
    menu=StudioMenu()
    assert menu.TABS==("Sahneler","Temalar","Efektler","Kayıt","Galeri")
    assert menu.SCENES==("Contour Reveal","Fraktal Doğa","ASCII Eye")
    menu.toggle()
    menu.draw(pygame.Surface((960,540)),SettingsStore().values,[])
    assert menu.rect.width==520
    home=next(rect for rect,row in menu.row_rects if row[0]=="home")
    assert menu.hit_test(home.center)==("home",)

def test_sidebar_pointer_events_are_consumed_inside_panel():
    engine=VisualEngine(320,180,fps=24)
    engine.studio_menu.toggle()
    engine.studio_menu.rect=pygame.Rect(14,14,520,650)
    event=pygame.event.Event(pygame.MOUSEBUTTONDOWN,{"pos":(100,150),"button":1})
    assert engine._sidebar_consumes_event(event)
    outside=pygame.event.Event(pygame.MOUSEBUTTONDOWN,{"pos":(600,150),"button":1})
    assert not engine._sidebar_consumes_event(outside)
    pygame.quit()
    pygame.init()
    pygame.display.set_mode((1,1))

def test_clicking_same_scene_returns_to_clean_welcome():
    engine=VisualEngine(320,180,fps=24)
    scene=FractalNatureScene(engine)
    engine.set_scene(scene)
    engine._studio_action(("scene",1))
    assert isinstance(engine.active_scene,WelcomeScene)
    engine._studio_action(("scene",1))
    assert isinstance(engine.active_scene,FractalNatureScene)
    engine._studio_action(("home",))
    assert isinstance(engine.active_scene,WelcomeScene)
    engine.active_scene.on_exit()
    pygame.quit()
    pygame.init()
    pygame.display.set_mode((1,1))

def test_four_fractal_modes_render_supersampled_art():
    engine=VisualEngine(320,180,fps=24)
    scene=FractalNatureScene(engine)
    for mode in range(4):
        scene.mode=mode
        frame=scene._render((320,180))
        assert frame.get_size()==(320,180)
        pixels=pygame.surfarray.array3d(frame)
        assert int(pixels.max())>80
        assert np.count_nonzero(pixels)>1000
    pygame.quit()
    pygame.init()
    pygame.display.set_mode((1,1))

def test_eye_shader_uses_ellipsoid_sdf_and_not_ascii_conversion():
    assert "sdEllipsoid" in FRAGMENT
    assert "raymarch" in FRAGMENT
    assert "fibers" in FRAGMENT
    assert "catch1" in FRAGMENT

def test_eye_cpu_fallback_is_full_color_raster_not_character_rows():
    engine=VisualEngine(320,180,fps=24)
    scene=ASCIIEyeScene(engine,columns=160)
    scene.raymarch=None
    scene.draw(engine.scene_surface)
    pixels=pygame.surfarray.array3d(engine.scene_surface)
    assert pixels.shape==(320,180,3)
    assert len(np.unique(pixels.reshape(-1,3),axis=0))>16
    pygame.quit()
    pygame.init()
    pygame.display.set_mode((1,1))
