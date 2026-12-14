import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import numpy as np
import pygame

from audio.synth import SynthEngine


class SynthEngineTests(unittest.TestCase):
    def setUp(self):
        pygame.init()
        if pygame.mixer.get_init() is None:
            pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)

    def tearDown(self):
        pygame.quit()

    def test_pentatonic_sequence_is_valid(self):
        synth = SynthEngine()
        self.assertEqual([synth.scale_note(i) for i in range(5)], [60, 62, 64, 67, 69])
        self.assertEqual(synth.scale_note(5), 72)
        synth.close()

    def test_generated_samples_are_finite_and_bounded(self):
        synth = SynthEngine()
        samples = pygame.sndarray.array(synth._build_sound(69, 0.8))
        self.assertTrue(np.isfinite(samples).all())
        self.assertLessEqual(int(np.max(np.abs(samples.astype(np.int32)))), 32767)
        self.assertGreater(samples.size, 32)
        synth.close()

    def test_collision_note_has_graceful_audio_fallback(self):
        synth = SynthEngine()
        self.assertIsInstance(synth.play_collision(2, 0.7), bool)
        synth.close()
        self.assertFalse(synth.enabled)


if __name__ == "__main__":
    unittest.main()
