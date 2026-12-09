@echo off
setlocal
cd /d "%~dp0"

echo === PhotoSign 0.1 - compilacion Windows ===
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

pyinstaller --noconfirm --clean --onefile --windowed --name PhotoSign main.py
if errorlevel 1 goto error

echo.
echo Compilacion terminada: dist\PhotoSign.exe
pause
exit /b 0

:error
echo.
echo Ha ocurrido un error. Revisa el mensaje anterior.
pause
exit /b 1
