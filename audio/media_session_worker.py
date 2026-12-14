import asyncio
import threading
import sys

class MediaSessionWorker:
    def __init__(self,media_hud,interval=1.5):
        self.media_hud=media_hud
        self.interval=max(.5,float(interval))
        self._stop=threading.Event()
        self._thread=None
        self._attempted=False
    def start(self):
        if self._attempted:return False
        self._attempted=True
        if self._thread is not None and self._thread.is_alive():return False
        if sys.platform!="win32":return False
        self._stop.clear()
        self._thread=threading.Thread(target=self._run,name="windows-media-session",daemon=True)
        self._thread.start()
        return True
    def _run(self):
        while not self._stop.is_set():
            try:asyncio.run(self.media_hud.refresh_windows())
            except Exception:pass
            self._stop.wait(self.interval)
    def close(self,timeout=1.0):
        self._stop.set()
        if self._thread is not None and self._thread.is_alive():self._thread.join(timeout)
