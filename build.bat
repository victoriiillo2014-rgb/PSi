@echo off
setlocal
cd /d "%~dp0"
echo === PhotoSign 0.2b - compilacion portable Windows ===
if not exist ".venv" (
    py -3 -m venv .venv
    if errorlevel 1 goto error
)
call ".venv\Scripts\activate.bat"
python -m pip install --upgrade pip
if errorlevel 1 goto error
python -m pip install -r requirements.txt pyinstaller
if errorlevel 1 goto error
python -m unittest discover -s tests -v
if errorlevel 1 goto error
pyinstaller --noconfirm --clean --onedir --contents-directory Internal --windowed --name PhotoSign --icon assets/PhotoSign.ico --add-data "assets/PhotoSign.ico;assets" main.py
if errorlevel 1 goto error
echo.
echo Compilacion terminada:
echo   dist\PhotoSign\PhotoSign.exe
echo   dist\PhotoSign\Internal\
echo.
echo Copia la carpeta PhotoSign completa para distribuir la aplicacion.
pause
exit /b 0
:error
echo.
echo Ha ocurrido un error. Revisa el mensaje anterior.
pause
exit /b 1
