@echo off
chcp 65001 >nul
echo === بناء CanItRun.exe ===
python -m pip install -r requirements.txt pyinstaller || goto :err
python -m unittest discover -s tests || goto :err
if exist assets\icon.ico (set ICON=--icon assets\icon.ico) else (set ICON=)
python -m PyInstaller --noconfirm --clean --onefile --windowed --name CanItRun %ICON% --collect-all customtkinter --collect-all arabic_reshaper main.py || goto :err
echo.
echo تمام! الملف هنا: dist\CanItRun.exe
pause
exit /b 0
:err
echo حصل خطأ، راجع الرسائل اللي فوق.
pause
exit /b 1
