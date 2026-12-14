import os
os.environ.setdefault("SDL_VIDEODRIVER","dummy")
os.environ.setdefault("SDL_AUDIODRIVER","dummy")
import pygame
import numpy as np
from core.engine import VisualEngine
from core.studio import SettingsStore,StudioMenu
from scenes.sahne_black_hole import BlackHoleScene
from scenes.sahne_crawler import fabrik
from scenes.sahne_ascii_eye import ASCIIEyeScene
from scenes.welcome import WelcomeScene
from effects.eye_raymarch import FRAGMENT

def setup_module():
    pygame.init()
    pygame.display.set_mode((1,1))

def teardown_module():
    pygame.quit()

def test_sidebar_uses_compact_five_tabs_and_five_v9_scenes():
    menu=StudioMenu()
    assert menu.TABS==("Sahneler","Temalar","Efektler","Atmosfer","Kayıt")
    assert len(menu.SCENES)==10
    assert len(menu.THEMES)==17
    assert len(menu.ATMOSPHERES)==12
    menu.toggle()
    menu.draw(pygame.Surface((960,540)),SettingsStore().values,[])
    assert menu.rect.width==440
    home=next(rect for rect,row in menu.row_rects if row[0]=="home")
    assert menu.hit_test(home.center)==("home",)

def test_sidebar_pointer_events_are_consumed_inside_panel():
    engine=VisualEngine(320,180,fps=24)
    engine.studio_menu.toggle()
    engine.studio_menu.rect=pygame.Rect(14,14,520,650)
    event=pygame.event.Event(pygame.MOUSEBUTTONDOWN,{"pos":(100,150),"button":1})
    assert engine._sidebar_consumes_event(event)
    outside=pygame.event.Event(pygame.MOUSEBUTTONDOWN,{"pos":(600,150),"button":1})
    assert engine._sidebar_consumes_event(outside)
    engine.studio_menu.open=False
    assert not engine._sidebar_consumes_event(outside)
    pygame.quit()
    pygame.init()
    pygame.display.set_mode((1,1))

def test_clicking_same_scene_returns_to_clean_welcome():
    engine=VisualEngine(320,180,fps=24)
    scene=BlackHoleScene(engine)
    engine.set_scene(scene)
    engine._studio_action(("scene",1))
    assert isinstance(engine.active_scene,WelcomeScene)
    engine._studio_action(("scene",1))
    assert isinstance(engine.active_scene,BlackHoleScene)
    engine._studio_action(("home",))
    assert isinstance(engine.active_scene,WelcomeScene)
    engine.active_scene.on_exit()
    pygame.quit()
    pygame.init()
    pygame.display.set_mode((1,1))

def test_crawler_fabrik_solves_chain_with_fixed_bone_lengths():
    points=np.array([[0,0],[10,0],[20,0],[30,0]],dtype=np.float32)
    lengths=np.array([10,10,10],dtype=np.float32)
    solved=fabrik(points,(20,10),lengths)
    assert np.allclose(np.linalg.norm(np.diff(solved,axis=0),axis=1),lengths,atol=.02)
    assert np.linalg.norm(solved[-1]-np.array([20,10]))<1.0

def test_eye_shader_uses_ellipsoid_sdf_and_eight_iris_styles():
    assert len(ASCIIEyeScene.STYLE_NAMES)==8
    assert "uniform int style" in FRAGMENT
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
