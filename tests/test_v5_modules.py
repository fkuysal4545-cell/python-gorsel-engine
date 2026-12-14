import os
os.environ.setdefault("SDL_VIDEODRIVER","dummy");os.environ.setdefault("SDL_AUDIODRIVER","dummy")
import unittest,numpy as np,pygame
from core.modulator import ModulationMatrix
from core.spatial_grid import SpatialHashGrid
from core.themes import ThemeManager
from audio.onset import SpectralFluxOnset
from effects.sdf import sphere_sdf,smooth_min,metaball_field
from effects.organic_math import fbm,lorenz,aizawa,gray_scott
from effects.shaders import ShaderPipeline
class V5Tests(unittest.TestCase):
 @classmethod
 def setUpClass(c):pygame.init();pygame.display.set_mode((1,1))
 @classmethod
 def tearDownClass(c):pygame.quit()
 def test_modulation(self):
  self.assertAlmostEqual(ModulationMatrix.lfo("sin",0),0,places=6);m=ModulationMatrix();m.set_source("bass",.8);m.add_route("bass","zoom",2,clamp=(0,1));self.assertEqual(m.update(.1)["zoom"],1)
 def test_spatial(self):
  p=np.random.default_rng(2).random((100,2))*100;actual={tuple(x) for x in SpatialHashGrid(12).pairs(p,15)};expected={(i,j) for i in range(len(p)) for j in range(i+1,len(p)) if np.linalg.norm(p[i]-p[j])<=15};self.assertEqual(actual,expected)
 def test_themes(self):
  t=ThemeManager()
  for _ in range(len(t.names)):t.next()
  self.assertEqual(t.names[t.index],"CYBERPUNK")
 def test_flux(self):self.assertEqual(SpectralFluxOnset(fft_size=256).process(np.zeros(256))["energy"],0)
 def test_sdf(self):
  p=np.array([[0,0,0],[2,0,0]]);self.assertAlmostEqual(float(sphere_sdf(p)[0]),-1);self.assertLess(float(smooth_min(.1,.1,.4)),.1);self.assertTrue(np.isfinite(metaball_field(p,[(0,0,0),(1,0,0)],[1,1])).all())
 def test_organic(self):
  p=np.random.default_rng(1).random((8,2));self.assertTrue(np.isfinite(fbm(p)).all());self.assertEqual(lorenz(20).shape,(20,3));self.assertEqual(aizawa(20).shape,(20,3));u,v=gray_scott(2,32);self.assertTrue(np.isfinite(v).all())
 def test_gpu_fallback(self):s=ShaderPipeline();self.assertIsInstance(s.available,bool);s.close()
