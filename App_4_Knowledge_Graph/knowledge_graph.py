import json
import os
import random
import math
import textwrap
import tkinter as tk
from tkinter import messagebox

JSON_FILE = "nn_math_dependencies.json"


def load_data():
    """Загружает данные исключительно из внешнего JSON-файла."""
    if not os.path.exists(JSON_FILE):
        messagebox.showerror(
            "Файл не найден",
            f"Положите файл '{JSON_FILE}' в одну папку со скриптом."
        )
        return None
    try:
        with open(JSON_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        messagebox.showerror("Ошибка чтения JSON", f"Не удалось прочитать {JSON_FILE}:\n{e}")
        return None


def wrap_and_measure(text, max_chars=14, font_size=9):
    """Переносит текст на строки и вычисляет точный радиус круга в мировых единицах."""
    wrapped = textwrap.fill(text, width=max_chars, break_long_words=False)
    lines = wrapped.split("\n")
    max_len = max(len(line) for line in lines)
    num_lines = len(lines)

    text_w = max_len * (font_size * 0.65)
    text_h = num_lines * (font_size * 1.45)
    radius = math.hypot(text_w / 2, text_h / 2) + 14
    return wrapped, max(38.0, radius)


def get_symmetric_y_offsets(count, step_y, skip_zero=True):
    """Возвращает симметричные смещения по оси Y (вверх и вниз от центральной магистрали)."""
    offsets = []
    level = 1 if skip_zero else 0
    while len(offsets) < count:
        if level == 0:
            offsets.append(0.0)
        else:
            offsets.append(-level * step_y)
            if len(offsets) < count:
                offsets.append(level * step_y)
        level += 1
    return sorted(offsets)


class InteractiveGraphWindow:
    """Всплывающее окно с упорядоченным графом познаний в графитовой палитре."""

    def __init__(self, parent, target_topic, data):
        self.top = tk.Toplevel(parent)
        self.top.title(f"Граф познаний: {target_topic}")
        self.top.geometry("1280x860")
        self.top.configure(bg="#181A1F")

        info_bar = tk.Frame(self.top, bg="#15181C", pady=7, padx=14)
        info_bar.pack(fill=tk.X)

        tk.Label(
            info_bar,
            text=f"Граф познаний для темы «{target_topic}»",
            font=("Arial", 12, "bold"),
            bg="#15181C",
            fg="#E5E9F0"
        ).pack(side=tk.LEFT)

        tk.Label(
            info_bar,
            text="ЛКМ + перетаскивание — двигать | Колёсико — масштаб | Двойной клик — сброс вида",
            font=("Arial", 9),
            bg="#15181C",
            fg="#8C96A4"
        ).pack(side=tk.RIGHT)

        self.canvas = tk.Canvas(self.top, bg="#1C1F24", highlightthickness=0, cursor="fleur")
        self.canvas.pack(fill=tk.BOTH, expand=True)

        self.scale = 1.0
        self.offset_x = 100.0
        self.offset_y = 430.0
        self.drag_start_x = 0
        self.drag_start_y = 0

        self.nodes, self.edges = self._build_structured_graph(target_topic, data)

        self.canvas.bind("<ButtonPress-1>", self._on_drag_start)
        self.canvas.bind("<B1-Motion>", self._on_drag_move)
        self.canvas.bind("<MouseWheel>", self._on_zoom)
        self.canvas.bind("<Button-4>", self._on_zoom_linux_up)
        self.canvas.bind("<Button-5>", self._on_zoom_linux_down)
        self.canvas.bind("<Double-Button-1>", self._reset_view)
        self.canvas.bind("<Configure>", lambda e: self.redraw())

        self.top.after(50, self._fit_to_screen)

    def _build_structured_graph(self, target_topic, data):
        """Строит послойную раскладку узлов по координатной сетке."""
        nn_topics = data.get("nn_topics", {})
        math_pool = data.get("math_pool", [])

        direct_math = nn_topics.get(target_topic, [])
        remaining_math = [m for m in math_pool if m not in direct_math]
        secondary_math = random.sample(remaining_math, min(8, len(remaining_math)))

        nodes = []
        edges = []

        col_x = {
            "start": 0.0,
            "stage1": 200.0,
            "secondary": 400.0,
            "direct": 600.0,
            "target": 850.0
        }

        main_specs = [
            ("СТАРТ", "start", col_x["start"], 0.0, 10),
            ("Высшая математика", "main", col_x["stage1"], 0.0, 10),
            ("Аппарат нейросетей", "main", col_x["direct"], 0.0, 10),
            (target_topic, "target", col_x["target"], 0.0, 11)
        ]
        for title, role, x, y, fsize in main_specs:
            wrapped, r = wrap_and_measure(title, max_chars=13, font_size=fsize)
            nodes.append({
                "id": title, "label": wrapped, "role": role,
                "x": x, "y": y, "r": r, "font_size": fsize
            })

        edges.append(("СТАРТ", "Высшая математика", True))
        edges.append(("Высшая математика", "Аппарат нейросетей", True))
        edges.append(("Аппарат нейросетей", target_topic, True))

        direct_items = []
        max_r_direct = 55.0
        for m_topic in direct_math:
            wrapped, r = wrap_and_measure(m_topic, max_chars=14, font_size=8.5)
            direct_items.append((m_topic, wrapped, r))
            max_r_direct = max(max_r_direct, r)

        step_y_direct = max(140.0, math.ceil((max_r_direct * 2 + 28) / 50.0) * 50.0)
        y_positions_direct = get_symmetric_y_offsets(len(direct_items), step_y_direct, skip_zero=True)

        for (m_topic, wrapped, r), y_pos in zip(direct_items, y_positions_direct):
            nodes.append({
                "id": m_topic, "label": wrapped, "role": "direct_math",
                "x": col_x["direct"], "y": y_pos, "r": r, "font_size": 8.5
            })
            edges.append(("Высшая математика", m_topic, False))
            edges.append((m_topic, target_topic, False))

        sec_items = []
        max_r_sec = 50.0
        for s_topic in secondary_math:
            wrapped, r = wrap_and_measure(s_topic, max_chars=14, font_size=8.0)
            sec_items.append((s_topic, wrapped, r))
            max_r_sec = max(max_r_sec, r)

        step_y_sec = max(130.0, math.ceil((max_r_sec * 2 + 26) / 50.0) * 50.0)
        y_positions_sec = get_symmetric_y_offsets(len(sec_items), step_y_sec, skip_zero=True)

        direct_nodes_only = [n for n in nodes if n["role"] == "direct_math"]

        for (s_topic, wrapped, r), y_pos in zip(sec_items, y_positions_sec):
            nodes.append({
                "id": s_topic, "label": wrapped, "role": "secondary_math",
                "x": col_x["secondary"], "y": y_pos, "r": r, "font_size": 8.0
            })
            edges.append(("Высшая математика", s_topic, False))

            if direct_nodes_only:
                nearest_direct = min(direct_nodes_only, key=lambda dn: abs(dn["y"] - y_pos))
                edges.append((s_topic, nearest_direct["id"], False))

        return nodes, edges

    def world_to_screen(self, wx, wy):
        return wx * self.scale + self.offset_x, wy * self.scale + self.offset_y

    def screen_to_world(self, sx, sy):
        return (sx - self.offset_x) / self.scale, (sy - self.offset_y) / self.scale

    def _fit_to_screen(self):
        w = max(800, self.canvas.winfo_width())
        h = max(600, self.canvas.winfo_height())

        min_x = min(n["x"] - n["r"] for n in self.nodes) - 50
        max_x = max(n["x"] + n["r"] for n in self.nodes) + 50
        min_y = min(n["y"] - n["r"] for n in self.nodes) - 50
        max_y = max(n["y"] + n["r"] for n in self.nodes) + 50

        graph_w = max(1, max_x - min_x)
        graph_h = max(1, max_y - min_y)

        self.scale = min(w / graph_w, h / graph_h, 1.15)
        center_wx = (min_x + max_x) / 2
        center_wy = (min_y + max_y) / 2
        self.offset_x = w / 2 - center_wx * self.scale
        self.offset_y = h / 2 - center_wy * self.scale
        self.redraw()

    def _reset_view(self, event=None):
        self._fit_to_screen()

    def _on_drag_start(self, event):
        self.drag_start_x = event.x
        self.drag_start_y = event.y

    def _on_drag_move(self, event):
        dx = event.x - self.drag_start_x
        dy = event.y - self.drag_start_y
        self.offset_x += dx
        self.offset_y += dy
        self.drag_start_x = event.x
        self.drag_start_y = event.y
        self.redraw()

    def _apply_zoom(self, factor, sx, sy):
        new_scale = self.scale * factor
        if not (0.2 <= new_scale <= 3.5):
            return
        wx, wy = self.screen_to_world(sx, sy)
        self.scale = new_scale
        self.offset_x = sx - wx * self.scale
        self.offset_y = sy - wy * self.scale
        self.redraw()

    def _on_zoom(self, event):
        factor = 1.12 if event.delta > 0 else 0.89
        self._apply_zoom(factor, event.x, event.y)

    def _on_zoom_linux_up(self, event):
        self._apply_zoom(1.12, event.x, event.y)

    def _on_zoom_linux_down(self, event):
        self._apply_zoom(0.89, event.x, event.y)

    def _draw_grid(self, w, h):
        """Рисует минималистичную тёмно-серую сетку на графитовом фоне."""
        step = 100.0
        wx0, wy0 = self.screen_to_world(0, 0)
        wx1, wy1 = self.screen_to_world(w, h)

        start_x = math.floor(wx0 / step) * step
        end_x = math.ceil(wx1 / step) * step
        start_y = math.floor(wy0 / step) * step
        end_y = math.ceil(wy1 / step) * step

        x = start_x
        while x <= end_x:
            sx, _ = self.world_to_screen(x, 0)
            is_axis = abs(x) < 1e-5
            self.canvas.create_line(
                sx, 0, sx, h,
                fill="#2E333D" if is_axis else "#22252C",
                width=1.2 if is_axis else 1.0
            )
            if self.scale >= 0.4:
                self.canvas.create_text(
                    sx + 4, h - 14,
                    text=f"{int(round(x / 100))}",
                    fill="#4C5361", font=("Arial", 8), anchor="sw"
                )
            x += step

        y = start_y
        while y <= end_y:
            _, sy = self.world_to_screen(0, y)
            is_axis = abs(y) < 1e-5
            self.canvas.create_line(
                0, sy, w, sy,
                fill="#2E333D" if is_axis else "#22252C",
                width=1.2 if is_axis else 1.0
            )
            if self.scale >= 0.4:
                self.canvas.create_text(
                    8, sy - 3,
                    text=f"{int(round(-y / 100))}",
                    fill="#4C5361", font=("Arial", 8), anchor="sw"
                )
            y += step

    def redraw(self):
        self.canvas.delete("all")
        w = self.canvas.winfo_width()
        h = self.canvas.winfo_height()

        self._draw_grid(w, h)
        node_map = {n["id"]: n for n in self.nodes}

        # 1. Отрисовка связей
        for src_id, dst_id, is_main in self.edges:
            u = node_map[src_id]
            v = node_map[dst_id]
            x1, y1 = self.world_to_screen(u["x"], u["y"])
            x2, y2 = self.world_to_screen(v["x"], v["y"])

            dx, dy = x2 - x1, y2 - y1
            dist = math.hypot(dx, dy)
            if dist < 1:
                continue

            r1 = u["r"] * self.scale
            r2 = v["r"] * self.scale
            if dist <= r1 + r2:
                continue

            sx = x1 + (dx / dist) * r1
            sy = y1 + (dy / dist) * r1
            ex = x2 - (dx / dist) * r2
            ey = y2 - (dy / dist) * r2

            if is_main:
                # Основная магистраль — ровная светло-стальная линия
                self.canvas.create_line(
                    sx, sy, ex, ey,
                    fill="#C8D0DC", width=max(1.4, 2.2 * self.scale),
                    arrow=tk.LAST, arrowshape=(11, 14, 4)
                )
            else:
                # Чистый пунктир (тире — пробел — тире) без точек
                mx = (sx + ex) / 2
                my = (sy + ey) / 2 + (ey - sy) * 0.12
                self.canvas.create_line(
                    sx, sy, mx, my, ex, ey,
                    smooth=True,
                    fill="#6E7785", width=max(0.9, 1.0 * self.scale),
                    dash=(6, 4), arrow=tk.LAST, arrowshape=(7, 9, 3)
                )

        # 2. Отрисовка узлов в минималистичной графитово-шалфейной гамме
        for n in self.nodes:
            cx, cy = self.world_to_screen(n["x"], n["y"])
            r = n["r"] * self.scale
            role = n["role"]

            if role == "target":
                # Итоговый узел — приглушённый шалфейный акцент (мягко выделяется на графите)
                fill_c, out_c, txt_c, lw = "#3A5A52", "#7FB3A6", "#F4FBF9", 2.2
            elif role in ("start", "main"):
                # Опорные узлы магистрали — тёмный графит с чёткой светлой рамкой
                fill_c, out_c, txt_c, lw = "#2A2F38", "#8A94A6", "#ECEFF4", 1.8
            elif role == "direct_math":
                # Ключевые математические темы — светлый матовый серый (высокая читаемость)
                fill_c, out_c, txt_c, lw = "#D8DEE9", "#9AA5B4", "#181A1F", 1.3
            else:
                # Фоновые смежные темы — приглушённый серый второго плана
                fill_c, out_c, txt_c, lw = "#363C48", "#5C6575", "#CBD5E1", 1.1

            self.canvas.create_oval(
                cx - r, cy - r, cx + r, cy + r,
                fill=fill_c, outline=out_c, width=max(1.0, lw * self.scale)
            )

            scaled_font = max(5, int(round(n["font_size"] * self.scale)))
            if scaled_font >= 5:
                self.canvas.create_text(
                    cx, cy,
                    text=n["label"],
                    fill=txt_c,
                    font=("Arial", scaled_font, "bold" if role in ("target", "start", "main") else "normal"),
                    justify=tk.CENTER
                )


def build_gui():
    """Создаёт главное окно с матрицей кнопок 8x8."""
    data = load_data()
    if not data:
        return

    nn_topics_dict = data.get("nn_topics", {})
    topic_names = list(nn_topics_dict.keys())
    math_count = len(data.get("math_pool", []))

    root = tk.Tk()
    root.title("Граф познаний — Нейронные сети и Математика (8×8)")
    root.configure(bg="#F4F4F4")
    root.resizable(False, False)

    header = tk.Label(
        root,
        text="Выберите тему и увидите граф познаний",
        font=("Arial", 16, "bold"),
        bg="#F4F4F4",
        fg="#222222",
        pady=14
    )
    header.pack()

    grid_frame = tk.Frame(root, bg="#F4F4F4", padx=15, pady=8)
    grid_frame.pack()

    rows, cols = 8, 8
    for r in range(rows):
        for c in range(cols):
            idx = r * cols + c
            if idx < len(topic_names):
                t_name = topic_names[idx]
                btn = tk.Button(
                    grid_frame,
                    text=t_name,
                    width=19,
                    height=2,
                    font=("Arial", 8),
                    wraplength=125,
                    bg="#FFFFFF",
                    fg="#111111",
                    activebackground="#1F6F50",
                    activeforeground="#FFFFFF",
                    relief="groove",
                    cursor="hand2",
                    command=lambda t=t_name: InteractiveGraphWindow(root, t, data)
                )
                btn.grid(row=r, column=c, padx=3, pady=3)

    footer = tk.Label(
        root,
        text=f"Источник: {JSON_FILE} | Тем нейросетей: {len(topic_names)} (8×8) | Тем математики: {math_count}",
        font=("Arial", 9),
        bg="#F4F4F4",
        fg="#555555",
        pady=10
    )
    footer.pack()

    root.mainloop()


if __name__ == "__main__":
    build_gui()
