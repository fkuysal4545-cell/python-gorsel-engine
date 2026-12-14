@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
    set "PY=python"
) else (
    set "PY=py -3.12"
)
echo [1/3] Bagimliliklar kuruluyor...
%PY% -m pip install -r requirements.txt
if errorlevel 1 goto failed
%PY% -m pip install winrt-Windows.Media.Control winrt-Windows.Foundation
if errorlevel 1 goto failed
echo [2/3] Testler calistiriliyor...
%PY% -m pytest -q
if errorlevel 1 goto failed
echo [3/3] Clean Studio EXE derleniyor...
%PY% -m pip install pyinstaller
%PY% build_exe.py
if errorlevel 1 goto failed
start "" "%CD%\dist"
pause
exit /b 0
:failed
echo Islem basarisiz.
pause
exit /b 1
