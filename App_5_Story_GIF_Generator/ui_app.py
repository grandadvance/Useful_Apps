from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import ImageTk
from exporter import GifExporter
from models import StoryProject, TextParser
from slide_animator import StoryAnimator

THEME_CHOICES = {
    "Графитовая сетка + Оранжевый (Базовый)": "graphite_chrome",
    "Светлая сетка + Оранжевый и Графит": "light_graphite",
}

SAMPLE_TEXT = """SchemoLab: симулятор цепей
Виртуальные опыты по теме «Постоянный ток»
Собирайте схемы и проверяйте законы Ома и Кирхгофа
Защита от короткого замыкания и перегрузки деталей
Бесплатный открытый код уже доступен в репозитории"""

class StoryGifApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Story GIF Generator (9:16 • Single Slide)")
        self.root.geometry("940x730")
        self.root.configure(bg="#262628")
        self.root.resizable(False, False)
        self.image_path: Path | None = self._find_default_image()
        self._preview_photo: ImageTk.PhotoImage | None = None
        self._build_ui()
        self._setup_editor_bindings()
        self._update_preview()

    @staticmethod
    def _find_default_image() -> Path | None:
        for ext in ("*.png", "*.jpg", "*.jpeg"):
            files = sorted(Path(".").glob(ext))
            if files:
                return files[0]
        return None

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
        ttk.Label(row_time, text="Пауза в конце (сек):").pack(side=tk.LEFT, padx=(0, 6))
        self.hold_var = tk.DoubleVar(value=3.5)
        ttk.Spinbox(row_time, from_=0.5, to=15.0, increment=0.5, textvariable=self.hold_var, width=5).pack(side=tk.LEFT, padx=(0, 14))

        ttk.Label(row_time, text="Шаг анимации (сек):").pack(side=tk.LEFT, padx=(0, 6))
        self.step_var = tk.DoubleVar(value=0.45)
        ttk.Spinbox(row_time, from_=0.1, to=3.0, increment=0.05, textvariable=self.step_var, width=5).pack(side=tk.LEFT, padx=(0, 14))

        ttk.Label(row_time, text="FPS:").pack(side=tk.LEFT, padx=(0, 6))
        self.fps_var = tk.IntVar(value=15)
        ttk.Spinbox(row_time, from_=8, to=30, textvariable=self.fps_var, width=4).pack(side=tk.LEFT)

        row_img = ttk.Frame(left)
        row_img.pack(fill=tk.X, pady=(0, 10))
        tk.Button(row_img, text="Выбрать фото 1:1...", command=self._choose_image, bg="#3A3A3C", fg="#FFFFFF", relief="flat", padx=10, pady=5, cursor="hand2").pack(side=tk.LEFT, padx=(0, 10))
        self.img_label = ttk.Label(row_img, text=self.image_path.name if self.image_path else "Файл 1:1 не выбран")
        self.img_label.pack(side=tk.LEFT)

        ttk.Label(left, text="Верхний тег:").pack(anchor="w")
        self.tag_var = tk.StringVar(value="НОВЫЙ РЕЛИЗ • PYTHON")
        self.tag_entry = ttk.Entry(left, textvariable=self.tag_var)
        self.tag_entry.pack(fill=tk.X, pady=(2, 6))

        ttk.Label(left, text="Нижняя подпись (Footer):").pack(anchor="w")
        self.footer_var = tk.StringVar(value="https://github.com")
        self.footer_entry = ttk.Entry(left, textvariable=self.footer_var)
        self.footer_entry.pack(fill=tk.X, pady=(2, 8))

        ttk.Label(left, text="Текст (1-я строка — заголовок, далее построчно):").pack(anchor="w", pady=(2, 4))
        self.script_box = tk.Text(left, height=13, font=("Consolas", 10), bg="#1D1D1F", fg="#F5F5F7", insertbackground="#EA6A00", relief="flat", padx=10, pady=10, undo=True)
        self.script_box.insert("1.0", SAMPLE_TEXT)
        self.script_box.pack(fill=tk.BOTH, expand=True, pady=(0, 12))

        btns = ttk.Frame(left)
        btns.pack(fill=tk.X)
        tk.Button(btns, text="Обновить превью", command=self._update_preview, bg="#3A3A3C", fg="#FFFFFF", relief="flat", padx=14, pady=10, cursor="hand2").pack(side=tk.LEFT, padx=(0, 10))
        tk.Button(btns, text="Экспортировать GIF (1080×1920)", command=self._export_gif, bg="#EA6A00", fg="#FFFFFF", font=("Arial", 10, "bold"), relief="flat", padx=16, pady=10, cursor="hand2").pack(side=tk.LEFT, fill=tk.X, expand=True)

        right = ttk.Frame(main)
        right.pack(side=tk.RIGHT, fill=tk.Y)
        ttk.Label(right, text="Предпросмотр (Финальный кадр):").pack(anchor="w", pady=(0, 8))
        self.preview_label = tk.Label(right, bg="#1D1D1F", width=315, height=560)
        self.preview_label.pack()

    def _setup_editor_bindings(self) -> None:
        def select_all(w: tk.Widget) -> str:
            if isinstance(w, tk.Text):
                w.tag_add(tk.SEL, "1.0", "end-1c")
                w.mark_set(tk.INSERT, "end-1c")
            elif isinstance(w, (tk.Entry, ttk.Entry)):
                w.select_range(0, tk.END)
                w.icursor(tk.END)
            return "break"

        def do_paste(w: tk.Widget) -> str:
            try:
                clip = self.root.clipboard_get()
            except tk.TclError:
                return "break"
            if isinstance(w, tk.Text):
                if w.tag_ranges(tk.SEL):
                    w.delete(tk.SEL_FIRST, tk.SEL_LAST)
                w.insert(tk.INSERT, clip)
            elif isinstance(w, (tk.Entry, ttk.Entry)):
                if w.selection_present():
                    w.delete(tk.SEL_FIRST, tk.SEL_LAST)
                w.insert(tk.INSERT, clip)
            return "break"

        def do_copy(w: tk.Widget) -> str:
            try:
                if isinstance(w, tk.Text) and w.tag_ranges(tk.SEL):
                    txt = w.get(tk.SEL_FIRST, tk.SEL_LAST)
                elif isinstance(w, (tk.Entry, ttk.Entry)) and w.selection_present():
                    txt = w.selection_get()
                else:
                    return "break"
                self.root.clipboard_clear()
                self.root.clipboard_append(txt)
            except tk.TclError:
                pass
            return "break"

        def do_cut(w: tk.Widget) -> str:
            do_copy(w)
            if isinstance(w, tk.Text) and w.tag_ranges(tk.SEL):
                w.delete(tk.SEL_FIRST, tk.SEL_LAST)
            elif isinstance(w, (tk.Entry, ttk.Entry)) and w.selection_present():
                w.delete(tk.SEL_FIRST, tk.SEL_LAST)
            return "break"

        def on_key(event: tk.Event) -> str | None:
            if not (event.state & 0x4):
                return None
            w = event.widget
            if not isinstance(w, (tk.Text, tk.Entry, ttk.Entry)):
                return None
            sym = event.keysym.lower()
            code = event.keycode
            if sym in ("a", "cyrillic_ef") or code in (65, 38):
                return select_all(w)
            if sym in ("v", "cyrillic_em") or code in (86, 55):
                return do_paste(w)
            if sym in ("c", "cyrillic_es") or code in (67, 54):
                return do_copy(w)
            if sym in ("x", "cyrillic_che") or code in (88, 53):
                return do_cut(w)
            return None

        self.root.bind_all("<KeyPress>", on_key)
        for w in (self.script_box, self.tag_entry, self.footer_entry):
            w.bind("<<Paste>>", lambda e: do_paste(e.widget))
            w.bind("<<Copy>>", lambda e: do_copy(e.widget))
            w.bind("<<Cut>>", lambda e: do_cut(e.widget))
            w.bind("<<SelectAll>>", lambda e: select_all(e.widget))

    def _choose_image(self) -> None:
        chosen = filedialog.askopenfilename(title="Выберите квадратную картинку (1:1)", filetypes=[("Изображения", "*.png *.jpg *.jpeg")])
        if chosen:
            self.image_path = Path(chosen)
            self.img_label.configure(text=self.image_path.name)
            self._update_preview()

    def _build_project(self) -> StoryProject:
        slide = TextParser.parse(self.script_box.get("1.0", "end-1c"), self.tag_var.get(), self.footer_var.get(), self.image_path)
        return StoryProject(
            theme_key=THEME_CHOICES[self.theme_var.get()],
            fps=int(self.fps_var.get()),
            hold_sec=float(self.hold_var.get()),
            step_sec=float(self.step_var.get()),
            slide=slide,
        )

    def _update_preview(self) -> None:
        try:
            project = self._build_project()
            animator = StoryAnimator(project)
            img = animator.render_frame(1.0, [1.0] * len(project.slide.lines), 1.0, 1.0)
            self._preview_photo = ImageTk.PhotoImage(img.resize((315, 560)))
            self.preview_label.configure(image=self._preview_photo)
        except Exception as exc:
            messagebox.showwarning("Ошибка", str(exc))

    def _export_gif(self) -> None:
        try:
            project = self._build_project()
        except Exception as exc:
            messagebox.showwarning("Ошибка", str(exc))
            return
        target = filedialog.asksaveasfilename(defaultextension=".gif", initialfile="story_release.gif", filetypes=[("GIF animation", "*.gif")])
        if not target:
            return
        timeline = StoryAnimator(project).build_all_frames()
        GifExporter().save_gif(timeline, Path(target))
        total_sec = sum(d for _, d in timeline) / 1000.0
        messagebox.showinfo("Готово", f"GIF сохранен: {Path(target).name}\nДлительность: {total_sec:.1f} сек")

