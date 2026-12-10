@echo off
rem GHOST//IDE HWID - compila HWID.exe con PyInstaller.  (c) 2026 3spC0d3x
rem Resultado: HWID.exe + HWID.exe.sha256 en esta carpeta.
cd /d "%~dp0"
py -3 -m pip install --user --upgrade pyinstaller || goto :err
py -3 -m PyInstaller --noconfirm --clean --onefile --windowed --name HWID --icon "%~dp0hwid.ico" --version-file "%~dp0version_info.txt" --distpath . --workpath build --specpath build serial_checker_gui.py || goto :err
rmdir /s /q build
rem Huella SHA-256 para publicarla junto a la release (verificacion anti-suplantacion)
powershell -NoProfile -Command "(Get-FileHash .\HWID.exe -Algorithm SHA256).Hash.ToLower() + '  HWID.exe' | Set-Content -Encoding ascii HWID.exe.sha256"
echo.
echo Listo: %~dp0HWID.exe
type HWID.exe.sha256
pause
exit /b 0
:err
echo ERROR al compilar.
pause
exit /b 1
