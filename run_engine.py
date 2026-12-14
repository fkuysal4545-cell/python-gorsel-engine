import os
import sys
from pathlib import Path

class NullStream:
    encoding="utf-8"
    errors="replace"
    def write(self,value):
        return len(value) if value else 0
    def flush(self):
        return None
    def isatty(self):
        return False

if sys.stdout is None:
    sys.stdout=NullStream()
if sys.stderr is None:
    sys.stderr=NullStream()

os.environ.setdefault("PYTHONUTF8","1")
ROOT=Path(getattr(sys,"_MEIPASS",Path(__file__).resolve().parent))
root_text=str(ROOT)
if root_text not in sys.path:
    sys.path.insert(0,root_text)

def main():
    from core.engine import VisualEngine
    from scenes.source_adapters import ClownfishScene
    engine=VisualEngine(title="Phlox Visual Studio // V10.0 Glass Studio",fps=60)
    engine.set_scene(ClownfishScene(engine))
    engine.run()

if __name__=="__main__":
    main()
