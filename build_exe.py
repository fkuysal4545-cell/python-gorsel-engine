import subprocess
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parent

def main():
    entry=ROOT/"run_engine.py"
    command=[sys.executable,"-m","PyInstaller","--noconfirm","--clean","--onefile","--windowed","--name","PythonVisualEngine","--collect-all","pygame","--collect-all","numpy","--collect-all","cv2","--add-data",f"{ROOT/'presets'};presets",str(entry)]
    result=subprocess.run(command,cwd=ROOT)
    if result.returncode:raise SystemExit(result.returncode)
    print(ROOT/"dist"/"PythonVisualEngine.exe")

if __name__=="__main__":main()
