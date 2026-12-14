import multiprocessing as mp
import os
import sys
from pathlib import Path

os.environ.setdefault("PYTHONUTF8", "1")
ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def main():
    from core.clean_studio import CleanStudio
    CleanStudio().run()


if __name__ == "__main__":
    mp.freeze_support()
    main()
