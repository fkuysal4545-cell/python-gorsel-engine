import numpy as np

from effects.raindrop_glass import RAINDROP_FRAG
from effects.pixel_sort import apply_pixel_sort
from scenes.sahne_black_hole import BLACK_HOLE_FRAGMENT
from scenes.sahne_star_nest import STAR_NEST_FRAGMENT


def test_rain_glass_is_the_glsl_lens_distortion_path():
    assert "vec2 rainLayer" in RAINDROP_FRAG
    assert "texture(iChannel0" in RAINDROP_FRAG
    assert "1.0 - smoothstep(0.01, 0.06, d)" in RAINDROP_FRAG


def test_pixel_sort_shifts_bright_columns_only_on_a_beat():
    frame=np.zeros((24,12,3),dtype=np.uint8)
    frame[4:12,3:7]=(240,240,240)
    quiet=apply_pixel_sort(frame,0.0)
    active=apply_pixel_sort(frame,0.8)
    assert np.array_equal(quiet,frame)
    assert active.shape==frame.shape
    assert active.dtype==np.uint8
    assert not np.array_equal(active,frame)


def test_black_hole_shader_contains_original_set111_raymarch():
    assert "raymarchDisk" in BLACK_HOLE_FRAGMENT
    assert "background(vec3 ray)" in BLACK_HOLE_FRAGMENT
    assert "mainImage" in BLACK_HOLE_FRAGMENT


def test_star_nest_shader_contains_original_volumetric_fractal_loop():
    assert "volsteps 20" in STAR_NEST_FRAGMENT
    assert "formuparam 0.53" in STAR_NEST_FRAGMENT
    assert "Pablo Roman Andrioli" in STAR_NEST_FRAGMENT
