@echo off
chcp 65001 > nul
python --version > nul 2>&1
if errorlevel 1 (
    echo [ОШИБКА] Python не найден на этом компьютере.
    echo Скачайте его с python.org и при установке поставьте галочку "Add Python to PATH".
    pause
    exit /b
)
python app.py
if errorlevel 1 pause

