#!/usr/bin/env bash
cd "$(dirname "$0")"

if ! python3 -c "import tkinter, PIL" &> /dev/null; then
    echo "Установка недостающих компонентов (потребуется пароль администратора)..."
    sudo apt update && sudo apt install -y python3-tk python3-pil fonts-dejavu
fi

python3 app.py

