from dataclasses import dataclass
from typing import Dict


@dataclass(frozen=True)
class NodeStyle:
    fill_color: str
    outline_color: str
    text_color: str
    line_width: float
    is_bold: bool


class AppConfig:
    JSON_FILE: str = "nn_math_dependencies.json"
    GRID_ROWS: int = 8
    GRID_COLS: int = 8
    FONT_FAMILY: str = "Arial"

    MAIN_WINDOW_TITLE: str = "Граф познаний — Нейронные сети и Математика (8×8)"
    MAIN_BG: str = "#F4F4F4"
    MAIN_HEADER_FG: str = "#222222"
    MAIN_FOOTER_FG: str = "#555555"
    BTN_BG: str = "#FFFFFF"
    BTN_FG: str = "#111111"
    BTN_ACTIVE_BG: str = "#1F6F50"
    BTN_ACTIVE_FG: str = "#FFFFFF"

    GRAPH_TOP_BG: str = "#181A1F"
    GRAPH_BAR_BG: str = "#15181C"
    GRAPH_TITLE_FG: str = "#E5E9F0"
    GRAPH_HINT_FG: str = "#8C96A4"
    CANVAS_BG: str = "#1C1F24"

    GRID_AXIS_COLOR: str = "#2E333D"
    GRID_LINE_COLOR: str = "#22252C"
    GRID_TEXT_COLOR: str = "#4C5361"

    EDGE_MAIN_COLOR: str = "#C8D0DC"
    EDGE_SEC_COLOR: str = "#6E7785"
    EDGE_HIGHLIGHT_COLOR: str = "#7FB3A6"
    EDGE_DIMMED_COLOR: str = "#2E343E"

    NODE_HOVER_OUTLINE: str = "#A3E4D7"
    NODE_NEIGHBOR_OUTLINE: str = "#7FB3A6"
    NODE_DIMMED_FILL: str = "#23272F"
    NODE_DIMMED_OUTLINE: str = "#383E4A"
    NODE_DIMMED_TEXT: str = "#5C6575"

    NODE_STYLES: Dict[str, NodeStyle] = {
        "target": NodeStyle("#3A5A52", "#7FB3A6", "#F4FBF9", 2.2, True),
        "start": NodeStyle("#2A2F38", "#8A94A6", "#ECEFF4", 1.8, True),
        "main": NodeStyle("#2A2F38", "#8A94A6", "#ECEFF4", 1.8, True),
        "direct_math": NodeStyle("#D8DEE9", "#9AA5B4", "#181A1F", 1.3, False),
        "secondary_math": NodeStyle("#363C48", "#5C6575", "#CBD5E1", 1.1, False),
    }

