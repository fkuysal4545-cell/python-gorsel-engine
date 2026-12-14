import math
import threading

import numpy as np
import pygame


class SynthEngine:
    PENTATONIC = (0, 2, 4, 7, 9)
    MINOR = (0, 2, 3, 5, 7, 8, 10)

    def __init__(self, sample_rate=44100, duration=0.22, volume=0.28,
                 scale="pentatonic", root_midi=60, channels=16):
        self.sample_rate = int(sample_rate)
        self.duration = float(duration)
        self.volume = float(volume)
        self.root_midi = int(root_midi)
        if self.sample_rate <= 0 or not math.isfinite(self.duration) or self.duration <= 0.0:
            raise ValueError("sample_rate and duration must be positive and finite")
        if not math.isfinite(self.volume) or self.volume < 0.0:
            raise ValueError("volume must be finite and non-negative")
        self.scale = self.PENTATONIC if scale == "pentatonic" else self.MINOR
        self.enabled = False
        self.sounds = {}
        self._lock = threading.RLock()
        self._next_channel = 0
        self._channel_count = max(1, int(channels))
        self._owned_channels = []
        try:
            if pygame.mixer.get_init() is None:
                pygame.mixer.init(frequency=self.sample_rate, size=-16, channels=1, buffer=512)
            mixer_info = pygame.mixer.get_init()
            if mixer_info is None:
                raise pygame.error("Mixer initialization did not complete")
            self.sample_rate = int(mixer_info[0])
            pygame.mixer.set_num_channels(max(self._channel_count, 8))
            self._channel_count = pygame.mixer.get_num_channels()
            self.enabled = True
        except pygame.error:
            self.enabled = False

    def midi_frequency(self, note):
        return 440.0 * (2.0 ** ((int(note) - 69) / 12.0))

    def scale_note(self, index, octave=0):
        octave_shift, degree = divmod(int(index), len(self.scale))
        return self.root_midi + self.scale[degree] + 12 * (int(octave) + octave_shift)

    def _build_sound(self, midi_note, energy=1.0):
        frequency = self.midi_frequency(midi_note)
        count = max(32, int(self.sample_rate * self.duration))
        time_axis = np.arange(count, dtype=np.float32) / self.sample_rate
        phase = 2.0 * math.pi * frequency * time_axis
        sine = np.sin(phase)
        triangle = (2.0 / math.pi) * np.arcsin(np.sin(phase))
        wave = 0.78 * sine + 0.22 * triangle
        attack = min(0.018, self.duration * 0.2)
        release = min(0.09, self.duration * 0.45)
        envelope = np.ones(count, dtype=np.float32)
        attack_count = max(1, int(attack * self.sample_rate))
        release_count = max(1, int(release * self.sample_rate))
        envelope[:attack_count] = np.linspace(0.0, 1.0, attack_count, dtype=np.float32)
        envelope[-release_count:] = np.linspace(1.0, 0.0, release_count, dtype=np.float32)
        samples = np.clip(wave * envelope * self.volume * np.clip(energy, 0.15, 1.8), -1.0, 1.0)
        pcm = np.asarray(samples * 32767.0, dtype=np.int16)
        mixer_info = pygame.mixer.get_init()
        mixer_channels = mixer_info[2] if mixer_info else 1
        if mixer_channels > 1:
            pcm = np.repeat(pcm[:, None], mixer_channels, axis=1)
        return pygame.sndarray.make_sound(pcm.copy())

    def play_note(self, midi_note, energy=1.0):
        if not self.enabled:
            return False
        energy = float(energy)
        if not math.isfinite(energy):
            return False
        key = (int(midi_note), round(energy, 1))
        with self._lock:
            try:
                sound = self.sounds.get(key)
                if sound is None:
                    sound = self._build_sound(key[0], key[1])
                    self.sounds[key] = sound
                channel = pygame.mixer.Channel(self._next_channel % self._channel_count)
                if channel not in self._owned_channels:
                    self._owned_channels.append(channel)
                self._next_channel += 1
                channel.play(sound)
                return True
            except pygame.error:
                return False

    def play_collision(self, collision_index=0, energy=1.0):
        note = self.scale_note(collision_index)
        played = self.play_note(note, energy)
        self.play_note(note + 12, float(energy) * 0.22)
        return played

    def close(self):
        with self._lock:
            for channel in self._owned_channels:
                try:
                    channel.stop()
                except pygame.error:
                    pass
            self._owned_channels.clear()
            self.sounds.clear()
            self.enabled = False
