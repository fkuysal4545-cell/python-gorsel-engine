import os
import subprocess
import sys
import shutil
from pathlib import Path

ROOT=Path(__file__).resolve().parent

def main():
    from assets.download_fonts import download_fonts
    download_fonts()
    from assets.generate_icon import create_icon
    icon=create_icon(ROOT/"assets"/"phlox_icon.ico")
    entry=ROOT/"run_engine.py"
    separator=";" if os.name=="nt" else ":"
    command=[
        sys.executable,"-m","PyInstaller","--noconfirm","--clean","--onefile","--windowed",
        "--name","PhloxStudio","--icon",str(icon),
        "--collect-all","pygame","--collect-all","numpy","--collect-all","cv2","--collect-all","dearpygui",
        "--collect-all","soundcard","--collect-all","winrt",
        "--collect-all","moderngl","--collect-all","imageio_ffmpeg",
        "--collect-all","syncedlyrics",
        "--add-data",f"{ROOT/'presets'}{separator}presets",
        "--add-data",f"{ROOT/'assets'}{separator}assets",
        str(entry)
    ]
    result=subprocess.run(command,cwd=ROOT)
    if result.returncode:
        raise SystemExit(result.returncode)
    output=ROOT/"dist"/"PhloxStudio.exe"
    if not output.is_file():
        raise FileNotFoundError(output)
    plugin_source=ROOT/"plugins"
    plugin_target=output.parent/"plugins"
    plugin_target.mkdir(parents=True,exist_ok=True)
    (output.parent/"vault").mkdir(parents=True,exist_ok=True)
    if plugin_source.is_dir():
        for source in plugin_source.glob("*.py"):
            shutil.copy2(source,plugin_target/source.name)
    print(output)

if __name__=="__main__":
    main()
