import json
import os
from tkinter import messagebox
from typing import Any, Dict, List, Optional


class KnowledgeRepository:
    def __init__(self, filepath: str) -> None:
        self._filepath = filepath
        self._data: Dict[str, Any] = {}

    def load(self) -> bool:
        if not os.path.exists(self._filepath):
            messagebox.showerror(
                "Файл не найден",
                f"Положите файл '{self._filepath}' в одну папку со скриптом."
            )
            return False
        try:
            with open(self._filepath, "r", encoding="utf-8") as file:
                self._data = json.load(file)
            return True
        except Exception as error:
            messagebox.showerror(
                "Ошибка чтения JSON",
                f"Не удалось прочитать {self._filepath}:\n{error}"
            )
            return False

    @property
    def filename(self) -> str:
        return self._filepath

    @property
    def nn_topics(self) -> Dict[str, List[str]]:
        return self._data.get("nn_topics", {})

    @property
    def math_pool(self) -> List[str]:
        return self._data.get("math_pool", [])

    def get_topic_names(self) -> List[str]:
        return list(self.nn_topics.keys())

    def get_direct_dependencies(self, topic: str) -> List[str]:
        return self.nn_topics.get(topic, [])
