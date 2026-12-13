@echo off
chcp 65001 >nul
echo === بناء CanItRun ===
python -m pip install -r requirements.txt pyinstaller || goto :err
python -m unittest discover -s tests || goto :err
if exist assets\icon.ico (set ICON=--icon assets\icon.ico) else (set ICON=)
python -m PyInstaller --noconfirm --clean --noupx --onedir --add-data "web;web" --windowed --name CanItRun --version-file version_info.txt %ICON% --collect-all arabic_reshaper main.py || goto :err
powershell -NoProfile -Command "Compress-Archive -Path dist\CanItRun -DestinationPath dist\CanItRun.zip -Force; $h=(Get-FileHash dist\CanItRun.zip -Algorithm SHA256).Hash; \"$h  CanItRun.zip\" | Out-File dist\CanItRun.zip.sha256.txt -Encoding ascii; $h"
echo.
echo تمام! الملف: dist\CanItRun.zip  (الـ SHA256 فوق وفي dist\CanItRun.zip.sha256.txt)
pause
exit /b 0
:err
echo حصل خطأ، راجع الرسائل اللي فوق.
pause
exit /b 1
