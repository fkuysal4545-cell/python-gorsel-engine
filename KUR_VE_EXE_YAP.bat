@echo off
setlocal
cd /d "%~dp0"
set "PYTHON=C:\Users\kaan\AppData\Local\Programs\Python\Python312\python.exe"
if not exist "%PYTHON%" set "PYTHON="
if not defined PYTHON (
    where py >nul 2>nul
    if not errorlevel 1 (
        py -3.12 -c "import sys" >nul 2>nul
        if not errorlevel 1 set "PYTHON=py -3.12"
    )
)
if not defined PYTHON (
    where python >nul 2>nul
    if not errorlevel 1 set "PYTHON=python"
)
if not defined PYTHON (
    echo Python 3.12 bulunamadi. Python 3.12 kurun.
    pause
    exit /b 1
)
echo [1/4] Temel paketler kuruluyor...
%PYTHON% -m pip install -r requirements.txt
if errorlevel 1 goto failed
echo [2/4] Medya ve PyInstaller paketleri kuruluyor...
%PYTHON% -m pip install -r requirements-media.txt
if errorlevel 1 goto failed
echo [3/4] Orijinal sahne, shader ve kontrol paneli modulleri kontrol ediliyor...
%PYTHON% -c "import scenes,core,effects,audio,pygame,numpy,cv2,moderngl; from core.engine import VisualEngine; from core.studio import GlassControlPanel; from scenes.source_adapters import ClownfishScene,CrimsonEyeSourceScene,ChristmasCatMusicBoxScene,ASCIIHeart30LanguagesScene,PlushKitten3DScene,OceanDrive1986SourceScene,TwoOfUsScene; from scenes.sahne_black_hole import BlackHoleScene; from scenes.sahne_star_nest import StarNestScene; from scenes.neon_contour_sketch import NeonContourSketchScene; import pathlib; assert pathlib.Path('third_party/zel_deneme/originals/3.py').is_file(); assert pathlib.Path('third_party/ascii_lab/01-clownfish/clownfish.py').is_file(); assert pathlib.Path('scenes/renderers/clownfish_preview.py').is_file(); assert pathlib.Path('scenes/renderers/plush_kitten_preview.py').is_file(); assert pathlib.Path('scenes/renderers/ocean_drive_preview.py').is_file(); print('V12 kaynak motorlari ve onizleme rendererlari hazir')"
if errorlevel 1 goto failed
echo [4/4] PhloxStudio.exe derleniyor...
%PYTHON% build_exe.py --add-data "scenes;scenes" --add-data "scenes/renderers;scenes/renderers" --add-data "third_party;third_party"
if errorlevel 1 goto failed
echo.
echo Hazir: dist\PhloxStudio.exe
start "" "%CD%\dist"
pause
exit /b 0
:failed
echo.
echo Islem basarisiz. Yukaridaki hata mesajini kontrol edin.
pause
exit /b 1
