@echo off
echo Instalando PyInstaller si no esta presente...
python -m pip install --upgrade pyinstaller
echo.
echo Compilando MiraPersonalizada.exe...
python -m PyInstaller --noconfirm --onefile --windowed --icon=icon.ico --add-data "icon.ico;." --name MiraPersonalizada main.py
echo.
echo Listo! El ejecutable esta en: dist\MiraPersonalizada.exe
pause
