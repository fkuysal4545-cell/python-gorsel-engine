import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main():
    command = [
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onefile", "--windowed",
        "--name", "CleanStudio", "--paths", str(ROOT),
        "--collect-all", "pygame", "--collect-all", "numpy", "--collect-all", "PIL",
        "--collect-all", "imageio_ffmpeg", "--collect-all", "soundcard", "--hidden-import", "tkinter",
        str(ROOT / "run_engine.py")
    ]
    result = subprocess.run(command, cwd=ROOT)
    if result.returncode:
        raise SystemExit(result.returncode)
    output = ROOT / "dist" / "CleanStudio.exe"
    if not output.is_file():
        raise FileNotFoundError(output)
    print(f"Derleme tamamlandı: {output}")


if __name__ == "__main__":
    main()
