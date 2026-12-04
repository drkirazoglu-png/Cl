@echo off
chcp 65001 >nul
cd /d "%~dp0"
where py >nul 2>nul && set "PY=py -3" || set "PY=python"
%PY% -m venv .venv
if errorlevel 1 goto pythonyok
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
if errorlevel 1 goto hata
echo.
echo Kurulum tamam. Simdi calistir.bat dosyasini acin.
pause
exit /b 0
:pythonyok
echo Python bulunamadi. python.org adresinden Python 3.12 kurun.
echo Kurulumda "Add python.exe to PATH" kutusunu isaretlemeyi unutmayin.
pause
exit /b 1
:hata
echo Paketler kurulamadi. Internet baglantisini kontrol edip tekrar deneyin.
pause
exit /b 1
