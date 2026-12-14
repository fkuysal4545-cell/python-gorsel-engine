import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parent
PYTHON_PACKAGES=("scenes","core","effects","audio")
COLLECT_PACKAGES=("pygame","numpy","cv2","PIL","moderngl","soundcard","winrt","imageio_ffmpeg","syncedlyrics")
SCENE_MODULES=(
    "scenes.source_adapters",
    "scenes.sahne_black_hole",
    "scenes.sahne_star_nest",
    "scenes.neon_contour_sketch",
)

def main():
    from assets.download_fonts import download_fonts
    download_fonts()
    from assets.generate_icon import create_icon
    icon=create_icon(ROOT/"assets"/"phlox_icon.ico")
    missing=[name for name in PYTHON_PACKAGES if not (ROOT/name/"__init__.py").is_file()]
    if missing:
        raise FileNotFoundError("Python paketleri eksik: "+", ".join(missing))
    separator=";" if os.name=="nt" else ":"
    command=[
        sys.executable,"-m","PyInstaller","--noconfirm","--clean","--onefile","--windowed",
        "--name","PhloxStudio","--icon",str(icon),"--paths",str(ROOT),
    ]
    for package in PYTHON_PACKAGES:
        command.extend(["--collect-submodules",package,"--hidden-import",package])
    for package in COLLECT_PACKAGES:
        command.extend(["--collect-all",package])
    for module in SCENE_MODULES:
        command.extend(["--hidden-import",module])
    extra_args=sys.argv[1:]
    explicit_data={extra_args[index+1].rsplit(";",1)[-1] for index,arg in enumerate(extra_args[:-1]) if arg=="--add-data"}
    for folder in ("presets","assets","scenes","scenes/renderers","third_party","effects/shaders"):
        source=ROOT/folder
        if source.is_dir() and folder not in explicit_data and not (folder == "scenes/renderers" and "scenes" in explicit_data):
            command.extend(["--add-data",f"{source}{separator}{folder}"])
    command.extend(extra_args)
    command.append(str(ROOT/"run_engine.py"))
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
