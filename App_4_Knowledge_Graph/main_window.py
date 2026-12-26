import tkinter as tk
from config import AppConfig
from data_loader import KnowledgeRepository
from graph_builder import GraphLayoutBuilder
from graph_window import InteractiveGraphWindow

class KnowledgeGraphApp:
    def __init__(self, repository: KnowledgeRepository) -> None:
        self._repository = repository
        self._builder = GraphLayoutBuilder(repository)
        self._root = tk.Tk()
        self._setup_window()
        self._build_widgets()

    def _setup_window(self) -> None:
        self._root.title(AppConfig.MAIN_WINDOW_TITLE)
        self._root.configure(bg=AppConfig.MAIN_BG)
        self._root.resizable(False, False)

    def _build_widgets(self) -> None:
        header = tk.Label(
            self._root,
            text="Выберите тему и увидите граф познаний",
            font=(AppConfig.FONT_FAMILY, 16, "bold"),
            bg=AppConfig.MAIN_BG,
            fg=AppConfig.MAIN_HEADER_FG,
            pady=14
        )
        header.pack()

        grid_frame = tk.Frame(self._root, bg=AppConfig.MAIN_BG, padx=15, pady=8)
        grid_frame.pack()

        topic_names = self._repository.get_topic_names()
        math_count = len(self._repository.math_pool)

        for row in range(AppConfig.GRID_ROWS):
            for col in range(AppConfig.GRID_COLS):
                idx = row * AppConfig.GRID_COLS + col
                if idx < len(topic_names):
                    topic_name = topic_names[idx]
                    btn = tk.Button(
                        grid_frame,
                        text=topic_name,
                        width=19,
                        height=2,
                        font=(AppConfig.FONT_FAMILY, 8),
                        wraplength=125,
                        bg=AppConfig.BTN_BG,
                        fg=AppConfig.BTN_FG,
                        activebackground=AppConfig.BTN_ACTIVE_BG,
                        activeforeground=AppConfig.BTN_ACTIVE_FG,
                        relief="groove",
                        cursor="hand2",
                        command=lambda t=topic_name: self._open_graph_window(t)
                    )
                    btn.grid(row=row, column=col, padx=3, pady=3)

        footer = tk.Label(
            self._root,
            text=(
                f"Источник: {self._repository.filename} | "
                f"Тем нейросетей: {len(topic_names)} ({AppConfig.GRID_ROWS}×{AppConfig.GRID_COLS}) | "
                f"Тем математики: {math_count}"
            ),
            font=(AppConfig.FONT_FAMILY, 9),
            bg=AppConfig.MAIN_BG,
            fg=AppConfig.MAIN_FOOTER_FG,
            pady=10
        )
        footer.pack()

    def _open_graph_window(self, topic_name: str) -> None:
        InteractiveGraphWindow(self._root, topic_name, self._builder)

    def run(self) -> None:
        self._root.mainloop()
