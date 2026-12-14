import os
import sys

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

from scenes.master_showcase import main

if __name__=="__main__":
    main()
