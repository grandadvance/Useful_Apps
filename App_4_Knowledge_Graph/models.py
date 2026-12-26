from dataclasses import dataclass


@dataclass
class GraphNode:
    node_id: str
    label: str
    role: str
    x: float
    y: float
    radius: float
    font_size: float


@dataclass
class GraphEdge:
    source_id: str
    target_id: str
    is_main: bool
