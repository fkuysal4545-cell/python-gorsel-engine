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
echo [1/4] Temel paketler ve DearPyGui kuruluyor...
%PYTHON% -m pip install -r requirements.txt
if errorlevel 1 goto failed
echo [2/4] Medya ve PyInstaller paketleri kuruluyor...
%PYTHON% -m pip install -r requirements-media.txt
if errorlevel 1 goto failed
echo [3/4] Paket ve modul on kontrolu...
%PYTHON% -c "import scenes, core, effects, audio, dearpygui; from scenes.welcome import WelcomeScene; from core.engine import VisualEngine; print('Paketler hazir')"
if errorlevel 1 goto failed
echo [4/4] PhloxStudio.exe tum paketlerle derleniyor...
%PYTHON% build_exe.py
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
