from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import ImageTk
from exporter import GifExporter
from models import ScriptParser, StoryProject
from slide_animator import StoryAnimator

THEME_CHOICES = {
    "Графитовая сетка + Оранжевый (Базовый)": "graphite_chrome",
    "Светлая сетка + Оранжевый и Графит": "light_graphite",
}

SAMPLE_SCRIPT = """TAG: НОВЫЙ ПРОЕКТ • PYTHON
SchemoLab: симулятор цепей
Виртуальная лаборатория постоянного тока
Расчет схем методом узловых потенциалов
Защита от КЗ и контроль пределов деталей
---
TAG: АРХИТЕКТУРА И СТЕК
Инструменты разработки
GUI на PySide6 с привязкой к сетке
Решатель на чистом Python без тяжелых библиотек
Сохранение и загрузка схем в JSON
---
TAG: OPEN SOURCE • MIT
Попробуйте в деле
Исходный код уже опубликован в репозитории
Подходит для студентов и преподавателей физики
FOOTER: https://github.com"""


class StoryGifApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Story GIF Generator (9:16)")
        self.root.geometry("940x720")
        self.root.configure(bg="#262628")
        self.root.resizable(False, False)
        self._preview_photo: ImageTk.PhotoImage | None = None
        self._build_ui()
        self._bind_shortcuts()
        self._update_preview()

    def _build_ui(self) -> None:
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background="#262628")
        style.configure("TLabel", background="#262628", foreground="#E5E5EA", font=("Arial", 10))
        style.configure("Header.TLabel", font=("Arial", 14, "bold"), foreground="#FFFFFF")

        main = ttk.Frame(self.root, padding=20)
        main.pack(fill=tk.BOTH, expand=True)

        left = ttk.Frame(main)
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 18))

        ttk.Label(left, text="Генератор GIF для сторис (9:16)", style="Header.TLabel").pack(anchor="w", pady=(0, 12))

        row1 = ttk.Frame(left)
        row1.pack(fill=tk.X, pady=(0, 10))
        ttk.Label(row1, text="Тема:").pack(side=tk.LEFT, padx=(0, 6))
        self.theme_var = tk.StringVar(value=next(iter(THEME_CHOICES)))
        theme_cb = ttk.Combobox(row1, textvariable=self.theme_var, values=list(THEME_CHOICES), state="readonly", width=36)
        theme_cb.pack(side=tk.LEFT, fill=tk.X, expand=True)
        theme_cb.bind("<<ComboboxSelected>>", lambda e: self._update_preview())

        row_time = ttk.Frame(left)
        row_time.pack(fill=tk.X, pady=(0, 10))
        ttk.Label(row_time, text="Пауза слайда (сек):").pack(side=tk.LEFT, padx=(0, 6))
        self.hold_var = tk.DoubleVar(value=3.5)
        ttk.Spinbox(row_time, from_=0.5, to=15.0, increment=0.5, textvariable=self.hold_var, width=5).pack(side=tk.LEFT, padx=(0, 14))

        ttk.Label(row_time, text="Анимация шага (сек):").pack(side=tk.LEFT, padx=(0, 6))
        self.step_var = tk.DoubleVar(value=0.5)
        ttk.Spinbox(row_time, from_=0.1, to=3.0, increment=0.1, textvariable=self.step_var, width=5).pack(side=tk.LEFT, padx=(0, 14))

        ttk.Label(row_time, text="FPS:").pack(side=tk.LEFT, padx=(0, 6))
        self.fps_var = tk.IntVar(value=15)
        ttk.Spinbox(row_time, from_=8, to=30, textvariable=self.fps_var, width=4).pack(side=tk.LEFT)

        row2 = ttk.Frame(left)
        row2.pack(fill=tk.X, pady=(0, 10))
        ttk.Label(row2, text="Тег по умолчанию:").pack(anchor="w")
        self.tag_var = tk.StringVar(value="НОВЫЙ РЕЛИЗ • PYTHON")
        ttk.Entry(row2, textvariable=self.tag_var).pack(fill=tk.X, pady=(2, 6))

        ttk.Label(row2, text="Подпись (Footer):").pack(anchor="w")
        self.footer_var = tk.StringVar(value="https://github.com")
        ttk.Entry(row2, textvariable=self.footer_var).pack(fill=tk.X, pady=(2, 0))

        ttk.Label(left, text="Сценарий слайдов (разделитель ---, 1-я строка = заголовок):").pack(anchor="w", pady=(8, 4))
        self.script_box = tk.Text(left, height=16, font=("Consolas", 10), bg="#1D1D1F", fg="#F5F5F7", insertbackground="#EA6A00", relief="flat", padx=10, pady=10)
        self.script_box.insert("1.0", SAMPLE_SCRIPT)
        self.script_box.pack(fill=tk.BOTH, expand=True, pady=(0, 12))

        btns = ttk.Frame(left)
        btns.pack(fill=tk.X)
        tk.Button(btns, text="Обновить превью", command=self._update_preview, bg="#3A3A3C", fg="#FFFFFF", relief="flat", padx=14, pady=10, cursor="hand2").pack(side=tk.LEFT, padx=(0, 10))
        tk.Button(btns, text="Экспортировать GIF (1080×1920)", command=self._export_gif, bg="#EA6A00", fg="#FFFFFF", font=("Arial", 10, "bold"), relief="flat", padx=16, pady=10, cursor="hand2").pack(side=tk.LEFT, fill=tk.X, expand=True)

        right = ttk.Frame(main)
        right.pack(side=tk.RIGHT, fill=tk.Y)
        ttk.Label(right, text="Предпросмотр (Слайд 01):").pack(anchor="w", pady=(0, 8))
        self.preview_label = tk.Label(right, bg="#1D1D1F", width=315, height=560)
        self.preview_label.pack()

    def _bind_shortcuts(self) -> None:
        def on_key(event: tk.Event) -> str | None:
            if not (event.state & 0x4):
                return None
            w = event.widget
            code = event.keycode
            if code in (65, 38):
                if isinstance(w, tk.Text):
                    w.tag_add(tk.SEL, "1.0", "end-1c")
                else:
                    w.select_range(0, tk.END)
                return "break"
            if code in (86, 55):
                w.event_generate("<<Paste>>")
                return "break"
            if code in (67, 54):
                w.event_generate("<<Copy>>")
                return "break"
            return None

        for widget in (self.script_box, *self.root.winfo_children()):
            widget.bind_all("<KeyPress>", on_key)

    def _build_project(self) -> StoryProject:
        parser = ScriptParser(self.tag_var.get(), self.footer_var.get())
        slides = parser.parse(self.script_box.get("1.0", "end-1c"))
        return StoryProject(
            theme_key=THEME_CHOICES[self.theme_var.get()],
            fps=int(self.fps_var.get()),
            hold_sec=float(self.hold_var.get()),
            step_sec=float(self.step_var.get()),
            slides=slides,
        )

    def _update_preview(self) -> None:
        try:
            project = self._build_project()
            animator = StoryAnimator(project)
            first = project.slides[0]
            img = animator.render_frame(first, 1.0, [1.0] * len(first.bullets), 1.0)
            thumb = img.resize((315, 560))
            self._preview_photo = ImageTk.PhotoImage(thumb)
            self.preview_label.configure(image=self._preview_photo)
        except Exception as exc:
            messagebox.showwarning("Ошибка сценария", str(exc))

    def _export_gif(self) -> None:
        try:
            project = self._build_project()
        except Exception as exc:
            messagebox.showwarning("Ошибка сценария", str(exc))
            return

        target = filedialog.asksaveasfilename(defaultextension=".gif", initialfile="story_release.gif", filetypes=[("GIF animation", "*.gif")])
        if not target:
            return

        animator = StoryAnimator(project)
        timeline = animator.build_all_frames()
        GifExporter().save_gif(timeline, Path(target))
        total_sec = sum(d for _, d in timeline) / 1000.0
        messagebox.showinfo("Готово", f"GIF сохранен: {Path(target).name}\nДлительность: {total_sec:.1f} сек")
