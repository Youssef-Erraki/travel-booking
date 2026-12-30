@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
echo ==========================================================
echo   Travel Booking : installation des outils et de la base
echo ==========================================================
echo.

rem --- 1) Python
python --version >nul 2>&1
if errorlevel 1 goto install_python
echo [1/5] Python OK
goto step2
:install_python
echo [1/5] Python introuvable : installation via winget...
winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
echo.
echo Python est installe. FERMEZ cette fenetre puis relancez setup.bat
pause
exit /b 0

rem --- 2) Environnement virtuel + Flask + PyMongo
:step2
if not exist venv python -m venv venv
call venv\Scripts\activate
python -m pip install --quiet --upgrade pip
python -m pip install --quiet -r requirements.txt
if errorlevel 1 goto pip_error
echo [2/5] Flask et PyMongo installes
goto step3
:pip_error
echo ERREUR : installation des paquets Python impossible (verifiez Internet).
pause
exit /b 1

rem --- 3) MongoDB
:step3
python check_mongo.py >nul 2>&1
if not errorlevel 1 goto mongo_ok
docker info >nul 2>&1
if errorlevel 1 goto install_mongo_winget
echo [3/5] MongoDB via Docker...
docker start tb-mongo >nul 2>&1
if errorlevel 1 docker run -d --name tb-mongo -p 27017:27017 mongo:7
timeout /t 10 >nul
goto check_mongo
:install_mongo_winget
echo [3/5] Installation de MongoDB Server via winget. Autorisez la fenetre Windows si elle apparait.
winget install -e --id MongoDB.Server --accept-package-agreements --accept-source-agreements
timeout /t 15 >nul
:check_mongo
python check_mongo.py
if errorlevel 1 goto mongo_error
:mongo_ok
echo [3/5] MongoDB actif sur localhost:27017
goto step4
:mongo_error
echo ERREUR : MongoDB ne repond pas. Redemarrez le PC puis relancez setup.bat
pause
exit /b 1

rem --- 4) MongoDB Compass (interface graphique, citee dans le cahier des charges)
:step4
echo [4/5] MongoDB Compass...
winget install -e --id MongoDB.Compass.Full --accept-package-agreements --accept-source-agreements

rem --- 5) Donnees de test
echo [5/5] Creation de la base et des donnees de test...
python seed.py
if errorlevel 1 goto seed_error
echo.
echo ==========================================================
echo   TERMINE. Double-cliquez sur run.bat pour lancer le site.
echo ==========================================================
pause
exit /b 0
:seed_error
echo ERREUR pendant seed.py
pause
exit /b 1
