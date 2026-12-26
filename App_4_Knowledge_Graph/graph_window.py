import math
import tkinter as tk
from typing import Dict, List, Optional, Set, Tuple
from config import AppConfig
from graph_builder import GraphLayoutBuilder
from models import GraphEdge, GraphNode

class InteractiveGraphWindow:
    def __init__(
        self,
        parent: tk.Misc,
        target_topic: str,
        builder: GraphLayoutBuilder
    ) -> None:
        self._window = tk.Toplevel(parent)
        self._window.title(f"Граф познаний: {target_topic}")
        self._window.geometry("1280x860")
        self._window.configure(bg=AppConfig.GRAPH_TOP_BG)

        self._scale: float = 1.0
        self._offset_x: float = 100.0
        self._offset_y: float = 430.0
        self._drag_start_x: int = 0
        self._drag_start_y: int = 0
        self._is_dragging: bool = False
        self._hovered_node_id: Optional[str] = None

        self._nodes: List[GraphNode] = []
        self._edges: List[GraphEdge] = []
        self._nodes, self._edges = builder.build(target_topic)

        self._setup_ui(target_topic)
        self._bind_events()
        self._window.after(50, self._fit_to_screen)

    def _setup_ui(self, target_topic: str) -> None:
        info_bar = tk.Frame(self._window, bg=AppConfig.GRAPH_BAR_BG, pady=7, padx=14)
        info_bar.pack(fill=tk.X)

        tk.Label(
            info_bar,
            text=f"Граф познаний для темы «{target_topic}»",
            font=(AppConfig.FONT_FAMILY, 12, "bold"),
            bg=AppConfig.GRAPH_BAR_BG,
            fg=AppConfig.GRAPH_TITLE_FG
        ).pack(side=tk.LEFT)

        tk.Label(
            info_bar,
            text="Наведение — подсветка связей | ЛКМ + перетаскивание — двигать | Колёсико — масштаб | Двойной клик — сброс",
            font=(AppConfig.FONT_FAMILY, 9),
            bg=AppConfig.GRAPH_BAR_BG,
            fg=AppConfig.GRAPH_HINT_FG
        ).pack(side=tk.RIGHT)

        self._canvas = tk.Canvas(
            self._window,
            bg=AppConfig.CANVAS_BG,
            highlightthickness=0,
            cursor="fleur"
        )
        self._canvas.pack(fill=tk.BOTH, expand=True)

    def _bind_events(self) -> None:
        self._canvas.bind("<ButtonPress-1>", self._on_drag_start)
        self._canvas.bind("<B1-Motion>", self._on_drag_move)
        self._canvas.bind("<ButtonRelease-1>", self._on_drag_end)
        self._canvas.bind("<Motion>", self._on_mouse_move)
        self._canvas.bind("<Leave>", self._on_mouse_leave)
        self._canvas.bind("<MouseWheel>", self._on_zoom)
        self._canvas.bind("<Button-4>", self._on_zoom_linux_up)
        self._canvas.bind("<Button-5>", self._on_zoom_linux_down)
        self._canvas.bind("<Double-Button-1>", self._reset_view)
        self._canvas.bind("<Configure>", lambda event: self.redraw())

    def _world_to_screen(self, wx: float, wy: float) -> Tuple[float, float]:
        return wx * self._scale + self._offset_x, wy * self._scale + self._offset_y

    def _screen_to_world(self, sx: float, sy: float) -> Tuple[float, float]:
        return (sx - self._offset_x) / self._scale, (sy - self._offset_y) / self._scale

    def _find_node_at(self, sx: float, sy: float) -> Optional[str]:
        wx, wy = self._screen_to_world(sx, sy)
        for node in reversed(self._nodes):
            if math.hypot(wx - node.x, wy - node.y) <= node.radius:
                return node.node_id
        return None

    def _on_mouse_move(self, event: tk.Event) -> None:
        if self._is_dragging:
            return
        found_id = self._find_node_at(event.x, event.y)
        if found_id != self._hovered_node_id:
            self._hovered_node_id = found_id
            self._canvas.configure(cursor="hand2" if found_id else "fleur")
            self.redraw()

    def _on_mouse_leave(self, event: tk.Event) -> None:
        if self._hovered_node_id is not None:
            self._hovered_node_id = None
            self._canvas.configure(cursor="fleur")
            self.redraw()

    def _fit_to_screen(self) -> None:
        width = max(800, self._canvas.winfo_width())
        height = max(600, self._canvas.winfo_height())

        min_x = min(node.x - node.radius for node in self._nodes) - 50.0
        max_x = max(node.x + node.radius for node in self._nodes) + 50.0
        min_y = min(node.y - node.radius for node in self._nodes) - 50.0
        max_y = max(node.y + node.radius for node in self._nodes) + 50.0

        graph_width = max(1.0, max_x - min_x)
        graph_height = max(1.0, max_y - min_y)

        self._scale = min(width / graph_width, height / graph_height, 1.15)
        center_wx = (min_x + max_x) / 2.0
        center_wy = (min_y + max_y) / 2.0
        self._offset_x = width / 2.0 - center_wx * self._scale
        self._offset_y = height / 2.0 - center_wy * self._scale
        self.redraw()

    def _reset_view(self, event: Optional[tk.Event] = None) -> None:
        self._fit_to_screen()

    def _on_drag_start(self, event: tk.Event) -> None:
        self._is_dragging = True
        self._drag_start_x = event.x
        self._drag_start_y = event.y

    def _on_drag_move(self, event: tk.Event) -> None:
        dx = event.x - self._drag_start_x
        dy = event.y - self._drag_start_y
        self._offset_x += dx
        self._offset_y += dy
        self._drag_start_x = event.x
        self._drag_start_y = event.y
        self.redraw()

    def _on_drag_end(self, event: tk.Event) -> None:
        self._is_dragging = False
        self._on_mouse_move(event)

    def _apply_zoom(self, factor: float, sx: float, sy: float) -> None:
        new_scale = self._scale * factor
        if not (0.2 <= new_scale <= 3.5):
            return
        wx, wy = self._screen_to_world(sx, sy)
        self._scale = new_scale
        self._offset_x = sx - wx * self._scale
        self._offset_y = sy - wy * self._scale
        self.redraw()

    def _on_zoom(self, event: tk.Event) -> None:
        factor = 1.12 if event.delta > 0 else 0.89
        self._apply_zoom(factor, event.x, event.y)

    def _on_zoom_linux_up(self, event: tk.Event) -> None:
        self._apply_zoom(1.12, event.x, event.y)

    def _on_zoom_linux_down(self, event: tk.Event) -> None:
        self._apply_zoom(0.89, event.x, event.y)

    def _get_highlight_context(self) -> Tuple[Set[str], Set[Tuple[str, str]]]:
        if not self._hovered_node_id:
            return set(), set()

        active_nodes: Set[str] = {self._hovered_node_id}
        active_edges: Set[Tuple[str, str]] = set()

        for edge in self._edges:
            if edge.source_id == self._hovered_node_id or edge.target_id == self._hovered_node_id:
                active_nodes.add(edge.source_id)
                active_nodes.add(edge.target_id)
                active_edges.add((edge.source_id, edge.target_id))

        return active_nodes, active_edges

    def _draw_grid(self, width: int, height: int) -> None:
        step = 100.0
        wx0, wy0 = self._screen_to_world(0, 0)
        wx1, wy1 = self._screen_to_world(width, height)

        start_x = math.floor(wx0 / step) * step
        end_x = math.ceil(wx1 / step) * step
        start_y = math.floor(wy0 / step) * step
        end_y = math.ceil(wy1 / step) * step

        x = start_x
        while x <= end_x:
            sx, _ = self._world_to_screen(x, 0)
            is_axis = abs(x) < 1e-5
            self._canvas.create_line(
                sx, 0, sx, height,
                fill=AppConfig.GRID_AXIS_COLOR if is_axis else AppConfig.GRID_LINE_COLOR,
                width=1.2 if is_axis else 1.0
            )
            if self._scale >= 0.4:
                self._canvas.create_text(
                    sx + 4, height - 14,
                    text=f"{int(round(x / 100))}",
                    fill=AppConfig.GRID_TEXT_COLOR,
                    font=(AppConfig.FONT_FAMILY, 8),
                    anchor="sw"
                )
            x += step

        y = start_y
        while y <= end_y:
            _, sy = self._world_to_screen(0, y)
            is_axis = abs(y) < 1e-5
            self._canvas.create_line(
                0, sy, width, sy,
                fill=AppConfig.GRID_AXIS_COLOR if is_axis else AppConfig.GRID_LINE_COLOR,
                width=1.2 if is_axis else 1.0
            )
            if self._scale >= 0.4:
                self._canvas.create_text(
                    8, sy - 3,
                    text=f"{int(round(-y / 100))}",
                    fill=AppConfig.GRID_TEXT_COLOR,
                    font=(AppConfig.FONT_FAMILY, 8),
                    anchor="sw"
                )
            y += step

    def _draw_single_edge(
        self,
        edge: GraphEdge,
        node_map: Dict[str, GraphNode],
        is_highlighted: bool,
        is_dimmed: bool
    ) -> None:
        u = node_map[edge.source_id]
        v = node_map[edge.target_id]
        x1, y1 = self._world_to_screen(u.x, u.y)
        x2, y2 = self._world_to_screen(v.x, v.y)

        dx, dy = x2 - x1, y2 - y1
        dist = math.hypot(dx, dy)
        if dist < 1.0:
            return

        r1 = u.radius * self._scale
        r2 = v.radius * self._scale
        if dist <= r1 + r2:
            return

        sx = x1 + (dx / dist) * r1
        sy = y1 + (dy / dist) * r1
        ex = x2 - (dx / dist) * r2
        ey = y2 - (dy / dist) * r2

        if is_highlighted:
            color = AppConfig.EDGE_HIGHLIGHT_COLOR
            width = max(2.0, 2.8 * self._scale)
            arrow_shape = (12, 15, 5)
        elif is_dimmed:
            color = AppConfig.EDGE_DIMMED_COLOR
            width = max(0.8, (1.5 if edge.is_main else 0.9) * self._scale)
            arrow_shape = (10, 13, 4) if edge.is_main else (7, 9, 3)
        else:
            color = AppConfig.EDGE_MAIN_COLOR if edge.is_main else AppConfig.EDGE_SEC_COLOR
            width = max(1.4, 2.2 * self._scale) if edge.is_main else max(0.9, 1.0 * self._scale)
            arrow_shape = (11, 14, 4) if edge.is_main else (7, 9, 3)

        if edge.is_main:
            self._canvas.create_line(
                sx, sy, ex, ey,
                fill=color,
                width=width,
                arrow=tk.LAST,
                arrowshape=arrow_shape
            )
        else:
            mx = (sx + ex) / 2.0
            my = (sy + ey) / 2.0 + (ey - sy) * 0.12
            self._canvas.create_line(
                sx, sy, mx, my, ex, ey,
                smooth=True,
                fill=color,
                width=width,
                dash=() if is_highlighted else (6, 4),
                arrow=tk.LAST,
                arrowshape=arrow_shape
            )

    def _draw_edges(
        self,
        node_map: Dict[str, GraphNode],
        active_edges: Set[Tuple[str, str]]
    ) -> None:
        has_hover = self._hovered_node_id is not None
        regular_edges: List[GraphEdge] = []
        highlighted_edges: List[GraphEdge] = []

        for edge in self._edges:
            if (edge.source_id, edge.target_id) in active_edges:
                highlighted_edges.append(edge)
            else:
                regular_edges.append(edge)

        for edge in regular_edges:
            self._draw_single_edge(edge, node_map, False, has_hover)

        for edge in highlighted_edges:
            self._draw_single_edge(edge, node_map, True, False)

    def _draw_nodes(self, active_nodes: Set[str]) -> None:
        has_hover = self._hovered_node_id is not None

        for node in self._nodes:
            cx, cy = self._world_to_screen(node.x, node.y)
            r = node.radius * self._scale
            base_style = AppConfig.NODE_STYLES[node.role]

            if not has_hover:
                fill_color = base_style.fill_color
                outline_color = base_style.outline_color
                text_color = base_style.text_color
                line_width = base_style.line_width
            elif node.node_id == self._hovered_node_id:
                fill_color = base_style.fill_color
                outline_color = AppConfig.NODE_HOVER_OUTLINE
                text_color = base_style.text_color
                line_width = base_style.line_width + 1.4
            elif node.node_id in active_nodes:
                fill_color = base_style.fill_color
                outline_color = AppConfig.NODE_NEIGHBOR_OUTLINE
                text_color = base_style.text_color
                line_width = base_style.line_width + 0.7
            else:
                fill_color = AppConfig.NODE_DIMMED_FILL
                outline_color = AppConfig.NODE_DIMMED_OUTLINE
                text_color = AppConfig.NODE_DIMMED_TEXT
                line_width = 1.0

            self._canvas.create_oval(
                cx - r, cy - r, cx + r, cy + r,
                fill=fill_color,
                outline=outline_color,
                width=max(1.0, line_width * self._scale)
            )

            scaled_font = max(5, int(round(node.font_size * self._scale)))
            if scaled_font >= 5:
                weight = "bold" if base_style.is_bold or node.node_id == self._hovered_node_id else "normal"
                self._canvas.create_text(
                    cx, cy,
                    text=node.label,
                    fill=text_color,
                    font=(AppConfig.FONT_FAMILY, scaled_font, weight),
                    justify=tk.CENTER
                )

    def redraw(self) -> None:
        self._canvas.delete("all")
        width = self._canvas.winfo_width()
        height = self._canvas.winfo_height()

        self._draw_grid(width, height)
        node_map = {node.node_id: node for node in self._nodes}
        active_nodes, active_edges = self._get_highlight_context()
        self._draw_edges(node_map, active_edges)
        self._draw_nodes(active_nodes)
