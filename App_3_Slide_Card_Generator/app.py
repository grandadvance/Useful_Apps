from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from renderer import FORMATS, SlideSpec, render_slide

THEME_LABELS = {
    "Светлая сетка + Оранжевый и Графит": "light_graphite",
    "Графитовая сетка + Металлик и Оранжевый": "graphite_chrome",
    "Светлый минимализм + Металлик и Оранжевый": "light_chrome",
}

DEFAULT_PRESET = {
    "tag": "КАТЕГОРИЯ • НАПРАВЛЕНИЕ",
    "title": "Заголовок информационного слайда",
    "bullets": "Первый ключевой тезис\nВторой аргумент или преимущество\nТретий практический вывод",
    "footer": "Дополнительная информация • Контакты",
}


class SlideBuilderApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Slide Card Generator")
        self.root.geometry("600x660")
        self.root.configure(bg="#F5F5F7")
        self.root.resizable(False, False)
        self._init_widgets()
        self._bind_editing_shortcuts()

    def _bind_editing_shortcuts(self) -> None:
        fields = [
            self.title_input,
            self.body_input,
            *self.root.winfo_children()[0].winfo_children(),
        ]
        # Собираем все поля ввода рекурсивно
        def collect_inputs(parent: tk.Widget) -> list[tk.Widget]:
            result = []
            for child in parent.winfo_children():
                if isinstance(child, (tk.Text, tk.Entry, ttk.Entry)) and not isinstance(child, ttk.Combobox):
                    result.append(child)
                result.extend(collect_inputs(child))
            return result

        def do_select_all(widget: tk.Widget) -> str:
            if isinstance(widget, tk.Text):
                widget.tag_add(tk.SEL, "1.0", "end-1c")
                widget.mark_set(tk.INSERT, "end-1c")
                widget.see(tk.INSERT)
            else:
                widget.select_range(0, tk.END)
                widget.icursor(tk.END)
            return "break"

        def do_paste(widget: tk.Widget) -> str:
            try:
                text = self.root.clipboard_get()
            except tk.TclError:
                return "break"

            if isinstance(widget, tk.Text):
                if widget.tag_ranges(tk.SEL):
                    widget.delete(tk.SEL_FIRST, tk.SEL_LAST)
                widget.insert(tk.INSERT, text)
            else:
                if widget.selection_present():
                    widget.delete(tk.SEL_FIRST, tk.SEL_LAST)
                widget.insert(tk.INSERT, text)
            return "break"

        def on_key(event: tk.Event) -> str | None:
            # Проверяем, что зажат Ctrl (бит 0x4 в state)
            if not (event.state & 0x4):
                return None
            widget = event.widget
            key = event.keysym.lower()
            code = event.keycode

            if key in ("a", "cyrillic_ef") or code in (65, 38):
                return do_select_all(widget)
            if key in ("v", "cyrillic_em") or code in (86, 55):
                return do_paste(widget)
            if key in ("c", "cyrillic_es") or code in (67, 54):
                widget.event_generate("<<Copy>>")
                return "break"
            if key in ("x", "cyrillic_che") or code in (88, 53):
                widget.event_generate("<<Cut>>")
                return "break"
            return None

        for w in collect_inputs(self.root):
            w.bind("<KeyPress>", on_key)
            w.bind("<<Paste>>", lambda e, widget=w: do_paste(widget))
            if isinstance(w, tk.Text):
                w.bind(
                    "<Double-Button-1>",
                    lambda e, widget=w: (
                        widget.tag_remove(tk.SEL, "1.0", tk.END),
                        widget.tag_add(tk.SEL, "insert wordstart", "insert wordend"),
                        "break",
                    )[-1],
                )


    def _init_widgets(self) -> None:
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background="#F5F5F7")
        style.configure("TLabel", background="#F5F5F7", foreground="#1D1D1F", font=("Arial", 10))
        style.configure("Title.TLabel", font=("Arial", 14, "bold"), foreground="#262628")

        box = ttk.Frame(self.root, padding=24)
        box.pack(fill=tk.BOTH, expand=True)

        ttk.Label(box, text="Генератор слайд-карточек", style="Title.TLabel").pack(anchor="w", pady=(0, 16))

        top_row = ttk.Frame(box)
        top_row.pack(fill=tk.X, pady=(0, 12))

        fmt_col = ttk.Frame(top_row)
        fmt_col.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        ttk.Label(fmt_col, text="Формат:").pack(anchor="w", pady=(0, 4))
        self.format_var = tk.StringVar(value=next(iter(FORMATS)))
        ttk.Combobox(fmt_col, textvariable=self.format_var, values=list(FORMATS), state="readonly").pack(fill=tk.X)

        theme_col = ttk.Frame(top_row)
        theme_col.pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Label(theme_col, text="Цветовая схема:").pack(anchor="w", pady=(0, 4))
        self.theme_var = tk.StringVar(value=next(iter(THEME_LABELS)))
        ttk.Combobox(theme_col, textvariable=self.theme_var, values=list(THEME_LABELS), state="readonly").pack(fill=tk.X)

        meta_row = ttk.Frame(box)
        meta_row.pack(fill=tk.X, pady=(0, 12))

        num_col = ttk.Frame(meta_row)
        num_col.pack(side=tk.LEFT, padx=(0, 10))
        ttk.Label(num_col, text="Номер:").pack(anchor="w", pady=(0, 4))
        self.num_var = tk.StringVar(value="01")
        ttk.Entry(num_col, textvariable=self.num_var, width=8).pack(anchor="w")

        tag_col = ttk.Frame(meta_row)
        tag_col.pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Label(tag_col, text="Верхний тег:").pack(anchor="w", pady=(0, 4))
        self.tag_var = tk.StringVar(value=DEFAULT_PRESET["tag"])
        ttk.Entry(tag_col, textvariable=self.tag_var).pack(fill=tk.X)

        ttk.Label(box, text="Заголовок:").pack(anchor="w", pady=(0, 4))
        self.title_input = tk.Text(box, height=3, font=("Arial", 11), relief="solid", bd=1, padx=8, pady=8)
        self.title_input.insert("1.0", DEFAULT_PRESET["title"])
        self.title_input.pack(fill=tk.X, pady=(0, 12))

        ttk.Label(box, text="Список тезисов (с новой строки):").pack(anchor="w", pady=(0, 4))
        self.body_input = tk.Text(box, height=8, font=("Arial", 10), relief="solid", bd=1, padx=8, pady=8)
        self.body_input.insert("1.0", DEFAULT_PRESET["bullets"])
        self.body_input.pack(fill=tk.X, pady=(0, 12))

        ttk.Label(box, text="Нижний колонтитул:").pack(anchor="w", pady=(0, 4))
        self.footer_var = tk.StringVar(value=DEFAULT_PRESET["footer"])
        ttk.Entry(box, textvariable=self.footer_var).pack(fill=tk.X, pady=(0, 20))

        tk.Button(
            box,
            text="Сгенерировать изображение",
            command=self._on_export,
            bg="#EA6A00",
            fg="#FFFFFF",
            activebackground="#C95A00",
            activeforeground="#FFFFFF",
            font=("Arial", 11, "bold"),
            relief="flat",
            cursor="hand2",
            pady=12,
        ).pack(fill=tk.X)

    def _on_export(self) -> None:
        title = self.title_input.get("1.0", tk.END).strip()
        if not title:
            messagebox.showwarning("Проверка полей", "Укажите заголовок слайда.")
            return

        w, h = FORMATS[self.format_var.get()]
        raw_lines = self.body_input.get("1.0", tk.END).strip().splitlines()
        spec = SlideSpec(
            width=w,
            height=h,
            theme_key=THEME_LABELS[self.theme_var.get()],
            slide_num=self.num_var.get().strip() or "01",
            tag=self.tag_var.get().strip(),
            title=title,
            bullets=[line.strip() for line in raw_lines if line.strip()],
            footer=self.footer_var.get().strip(),
        )

        target = filedialog.asksaveasfilename(
            defaultextension=".png",
            initialfile=f"slide_{spec.slide_num}.png",
            filetypes=[("PNG", "*.png"), ("JPEG", "*.jpg")],
        )
        if not target:
            return

        render_slide(spec, Path(target))
        messagebox.showinfo("Готово", f"Файл сохранён: {Path(target).name}")


if __name__ == "__main__":
    root = tk.Tk()
    SlideBuilderApp(root)
    root.mainloop()
