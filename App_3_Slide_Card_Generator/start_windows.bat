@echo off
chcp 65001 > nul
cd /d "%~dp0"

python --version > nul 2>&1
if errorlevel 1 (
    echo [ОШИБКА] Python не найден на этом компьютере.
    echo Скачайте его с python.org и при установке поставьте галочку "Add Python to PATH".
    pause
    exit /b 1
)

python -c "import PIL" > nul 2>&1
if errorlevel 1 (
    echo Установка недостающей библиотеки Pillow...
    python -m pip install --upgrade pip > nul 2>&1
    python -m pip install -r requirements.txt
    if errorlevel 1 (
        echo [ОШИБКА] Не удалось установить Pillow. Проверьте подключение к интернету.
        pause
        exit /b 1
    )
)

python app.py
if errorlevel 1 pause

