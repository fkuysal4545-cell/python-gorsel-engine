import numpy as np
import pygame

from effects.contour_reveal import ContourReveal
from effects.ascii_renderer import ColorASCII, RAMP
from effects.eye_raymarch import FRAGMENT
from effects.shaders import VERTEX_SHADER

def test_contour_reveal_uses_thinned_binary_edge_mask():
    pygame.init()
    pygame.display.set_mode((1, 1), pygame.HIDDEN)
    image=np.zeros((96,128,3),dtype=np.uint8)
    image[18:78,24:104]=(235,235,235)
    reveal=ContourReveal(image=image,size=(128,96))
    assert reveal.mask is not None
    assert set(np.unique(reveal.mask)).issubset({0,255})
    assert reveal.total_points>0
    surface=pygame.Surface((320,180))
    reveal.draw(surface)
    assert surface.get_size()==(320,180)
    pygame.quit()

def test_ascii_renderer_has_dense_ramp_and_six_pixel_grid():
    pygame.init()
    pygame.display.set_mode((1,1),pygame.HIDDEN)
    image=pygame.Surface((80,48))
    image.fill((120,80,210))
    renderer=ColorASCII(6,8)
    result=renderer.render(image,(240,144))
    assert result.get_size()==(240,144)
    assert len(RAMP)>=60
    pygame.quit()

def test_gpu_shader_vertex_explicitly_flips_texture_y():
    assert "1.0 - in_uv.y" in VERTEX_SHADER

def test_eye_raymarch_shader_contains_lighting_iris_and_depth():
    assert "sceneSdf" in FRAGMENT
    assert "raymarch" in FRAGMENT
    assert "fibers" in FRAGMENT
    assert "spec" in FRAGMENT
    assert "blink" in FRAGMENT
