@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist .venv\Scripts\activate.bat goto kurulumyok
call .venv\Scripts\activate.bat

:menu
echo.
echo  ========== HASTA GRUPLAMA ==========
echo   1) Fotograflari tara
echo   2) Vucut ozelliklerini cikar  (uzun surer, yarida kalirsa devam eder)
echo   3) Hastalara gore grupla
echo   4) Onay ekranini ac
echo   5) Gruplari klasorlere kopyala
echo   0) Cikis
echo  ====================================
set "sec="
set /p sec=Seciminiz: 
if "%sec%"=="1" goto tara
if "%sec%"=="2" goto ozellik
if "%sec%"=="3" goto eslestir
if "%sec%"=="4" goto onay
if "%sec%"=="5" goto aktar
if "%sec%"=="0" exit /b 0
goto menu

:tara
set "klasor="
set /p klasor=Fotograf klasorunu bu pencereye surukleyip birakin, sonra Enter: 
set klasor=%klasor:"=%
python -m hasta_grupla tara "%klasor%"
goto menu

:ozellik
python -m hasta_grupla ozellik
goto menu

:eslestir
python -m hasta_grupla eslestir
goto menu

:onay
echo Onay ekrani tarayicida acilacak. Bitirince bu pencerede Ctrl+C ile kapatin.
python -m hasta_grupla onay
goto menu

:aktar
set "hedef="
set /p hedef=Ciktilarin kopyalanacagi BOS bir klasoru surukleyip birakin, sonra Enter: 
set hedef=%hedef:"=%
python -m hasta_grupla aktar "%hedef%"
goto menu

:kurulumyok
echo Once kurulum.bat dosyasini calistirin.
pause
