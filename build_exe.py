import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parent
PACKAGES=("scenes","core","effects","audio","dearpygui")
SCENE_MODULES=(
    "scenes.welcome",
    "scenes.sahne_ascii_eye",
    "scenes.sahne_black_hole",
    "scenes.sahne_crawler",
    "scenes.sahne_liquid_chrome",
    "scenes.sahne_contour_reveal",
)

def main():
    from assets.download_fonts import download_fonts
    download_fonts()
    from assets.generate_icon import create_icon
    icon=create_icon(ROOT/"assets"/"phlox_icon.ico")
    missing=[name for name in PACKAGES[:4] if not (ROOT/name/"__init__.py").is_file()]
    if missing:
        raise FileNotFoundError("Python paketleri eksik: "+", ".join(missing))
    entry=ROOT/"run_engine.py"
    separator=";" if os.name=="nt" else ":"
    command=[
        sys.executable,"-m","PyInstaller","--noconfirm","--clean","--onefile","--windowed",
        "--name","PhloxStudio","--icon",str(icon),
        "--paths",str(ROOT),
    ]
    for package in PACKAGES:
        command.extend(["--collect-all",package])
        command.extend(["--collect-submodules",package])
        command.extend(["--hidden-import",package])
    for module in SCENE_MODULES:
        command.extend(["--hidden-import",module])
    for folder in ("presets","assets"):
        source=ROOT/folder
        if source.is_dir():
            command.extend(["--add-data",f"{source}{separator}{folder}"])
    command.append(str(entry))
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
            if source.name!="__init__.py":
                shutil.copy2(source,plugin_target/source.name)
    print(f"Derleme tamamlandi: {output}")

if __name__=="__main__":
    main()
