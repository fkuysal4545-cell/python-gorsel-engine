import threading
import time
import numpy as np

class LoopbackCapture:
    def __init__(self, onset=None, samplerate=44100, blocksize=2048, callback=None, source='system'):
        self.onset = onset
        self.samplerate = int(samplerate)
        self.blocksize = int(blocksize)
        self.callback = callback
        self.source = str(source)
        self.running = False
        self.available = False
        self.error = None
        self.energy = 0.0
        self.last_onset = False
        self._thread = None
        self._stop = threading.Event()
        self._lock = threading.Lock()

    def start(self):
        if self.running:
            return self.available
        self._stop.clear()
        self.running = True
        self._thread = threading.Thread(target=self._worker, name="audio-loopback", daemon=True)
        self._thread.start()
        return True

    def _worker(self):
        try:
            import soundcard as sc
            if self.source=="microphone":
                device=sc.default_microphone()
                if device is None:
                    raise RuntimeError("No default microphone device")
                recorder_context=device.recorder(samplerate=self.samplerate,channels=1)
            else:
                speaker = sc.default_speaker()
                if speaker is None:
                    raise RuntimeError("No default output device")
                try:
                    loopback = sc.get_microphone(speaker.name, include_loopback=True)
                except Exception:
                    loopback = speaker
                recorder_context=loopback.recorder(samplerate=self.samplerate,channels=2)
            with recorder_context as recorder:
                self.available = True
                while not self._stop.is_set():
                    block = np.asarray(recorder.record(numframes=self.blocksize), dtype=np.float32)
                    mono = block.mean(axis=1) if block.ndim == 2 else block.reshape(-1)
                    result = self.onset.process(mono) if self.onset is not None else {}
                    with self._lock:
                        self.energy = float(result.get("energy", np.sqrt(np.mean(mono * mono))))
                        self.last_onset = bool(result.get("onset", False))
                    if self.callback is not None:
                        try:
                            self.callback(mono, self.samplerate)
                        except Exception as exc:
                            self.error = f"callback: {type(exc).__name__}: {exc}"
        except Exception as exc:
            self.error = f"{type(exc).__name__}: {exc}"
            self.available = False
        finally:
            self.running = False

    def snapshot(self):
        with self._lock:
            return {"available": self.available, "energy": self.energy, "onset": self.last_onset, "error": self.error}

    def stop(self, timeout=2.0):
        self._stop.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout)
        self.running = False
