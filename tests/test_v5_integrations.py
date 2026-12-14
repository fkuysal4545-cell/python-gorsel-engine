import os
os.environ.setdefault("SDL_VIDEODRIVER","dummy")
os.environ.setdefault("SDL_AUDIODRIVER","dummy")
import tempfile
import unittest
import numpy as np
import pygame
from audio.loopback import LoopbackCapture
from audio.onset import SpectralFluxOnset
from core.exporter import VideoExporter
from core.media_loader import MediaLoader
from effects.shaders import ShaderPipeline
from effects.sdf import render_metaballs
from effects.fabrik import fabrik_step
from core.engine import VisualEngine

class V5IntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((1,1))

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def test_loopback_unavailable_fallback_is_safe(self):
        capture=LoopbackCapture(SpectralFluxOnset())
        self.assertFalse(capture.snapshot()["available"])
        capture.stop()

    def test_shader_cpu_fallback_and_surface_contract(self):
        pipeline=ShaderPipeline()
        surface=pygame.Surface((64,48))
        surface.fill((40,80,120))
        result=pipeline.apply(surface)
        self.assertIs(result,surface)
        pipeline.close()

    def test_sdf_metaball_renderer_draws_pixels(self):
        surface=pygame.Surface((96,64))
        surface.fill((0,0,0))
        render_metaballs(surface,0.7,resolution=(64,40))
        self.assertGreater(int(pygame.surfarray.array3d(surface).max()),0)

    def test_media_effect_chain_without_external_file(self):
        loader=MediaLoader(ascii_mode=True,snow=True,post=True)
        self.assertFalse(loader.draw(pygame.Surface((80,60))))
        self.assertEqual(loader.charset," .:-=+*#%@")

    def test_media_ascii_snow_and_post_chain(self):
        loader=MediaLoader(ascii_mode=True,snow=True,post=True)
        source=pygame.Surface((48,36))
        source.fill((180,90,130))
        loader.frames=[source]
        target=pygame.Surface((120,80))
        self.assertTrue(loader.draw(target,pygame.Rect(10,10,100,60)))
        self.assertGreater(int(pygame.surfarray.array3d(target).max()),0)

    def test_fabrik_chain_solver_preserves_segment_lengths(self):
        joints=np.array([[0,0],[10,0],[20,0],[30,0]],dtype=np.float32)
        target=np.array([20,10],dtype=np.float32)
        lengths=np.array([10,10,10],dtype=np.float32)
        solved=fabrik_step(joints,target,lengths,iters=12)
        self.assertTrue(np.allclose(np.linalg.norm(np.diff(solved,axis=0),axis=1),lengths,atol=.02))
