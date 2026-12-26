import math
import random
import textwrap
from typing import Dict, List, Tuple
from data_loader import KnowledgeRepository
from models import GraphEdge, GraphNode


class GraphLayoutBuilder:
    COLUMN_X: Dict[str, float] = {
        "start": 0.0,
        "stage1": 200.0,
        "secondary": 400.0,
        "direct": 600.0,
        "target": 850.0,
    }

    def __init__(self, repository: KnowledgeRepository) -> None:
        self._repository = repository

    @staticmethod
    def wrap_and_measure(text: str, max_chars: int = 14, font_size: float = 9.0) -> Tuple[str, float]:
        wrapped = textwrap.fill(text, width=max_chars, break_long_words=False)
        lines = wrapped.split("\n")
        max_len = max(len(line) for line in lines)
        num_lines = len(lines)

        text_width = max_len * (font_size * 0.65)
        text_height = num_lines * (font_size * 1.45)
        radius = math.hypot(text_width / 2, text_height / 2) + 14.0
        return wrapped, max(38.0, radius)

    @staticmethod
    def get_symmetric_y_offsets(count: int, step_y: float, skip_zero: bool = True) -> List[float]:
        offsets: List[float] = []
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

    def build(self, target_topic: str) -> Tuple[List[GraphNode], List[GraphEdge]]:
        direct_math = self._repository.get_direct_dependencies(target_topic)
        math_pool = self._repository.math_pool

        remaining_math = [topic for topic in math_pool if topic not in direct_math]
        secondary_math = random.sample(remaining_math, min(8, len(remaining_math)))

        nodes: List[GraphNode] = []
        edges: List[GraphEdge] = []

        self._add_main_highway(target_topic, nodes, edges)
        direct_nodes = self._add_direct_math_layer(target_topic, direct_math, nodes, edges)
        self._add_secondary_math_layer(secondary_math, direct_nodes, nodes, edges)

        return nodes, edges

    def _add_main_highway(
        self,
        target_topic: str,
        nodes: List[GraphNode],
        edges: List[GraphEdge]
    ) -> None:
        main_specs = [
            ("СТАРТ", "start", self.COLUMN_X["start"], 0.0, 10.0),
            ("Высшая математика", "main", self.COLUMN_X["stage1"], 0.0, 10.0),
            ("Аппарат нейросетей", "main", self.COLUMN_X["direct"], 0.0, 10.0),
            (target_topic, "target", self.COLUMN_X["target"], 0.0, 11.0),
        ]
        for title, role, x, y, font_size in main_specs:
            wrapped, radius = self.wrap_and_measure(title, max_chars=13, font_size=font_size)
            nodes.append(GraphNode(title, wrapped, role, x, y, radius, font_size))

        edges.append(GraphEdge("СТАРТ", "Высшая математика", True))
        edges.append(GraphEdge("Высшая математика", "Аппарат нейросетей", True))
        edges.append(GraphEdge("Аппарат нейросетей", target_topic, True))

    def _add_direct_math_layer(
        self,
        target_topic: str,
        direct_math: List[str],
        nodes: List[GraphNode],
        edges: List[GraphEdge]
    ) -> List[GraphNode]:
        items: List[Tuple[str, str, float]] = []
        max_radius = 55.0
        for topic in direct_math:
            wrapped, radius = self.wrap_and_measure(topic, max_chars=14, font_size=8.5)
            items.append((topic, wrapped, radius))
            max_radius = max(max_radius, radius)

        step_y = max(140.0, math.ceil((max_radius * 2 + 28.0) / 50.0) * 50.0)
        y_positions = self.get_symmetric_y_offsets(len(items), step_y, skip_zero=True)

        direct_nodes: List[GraphNode] = []
        for (topic, wrapped, radius), y_pos in zip(items, y_positions):
            node = GraphNode(
                topic,
                wrapped,
                "direct_math",
                self.COLUMN_X["direct"],
                y_pos,
                radius,
                8.5
            )
            nodes.append(node)
            direct_nodes.append(node)
            edges.append(GraphEdge("Высшая математика", topic, False))
            edges.append(GraphEdge(topic, target_topic, False))

        return direct_nodes

    def _add_secondary_math_layer(
        self,
        secondary_math: List[str],
        direct_nodes: List[GraphNode],
        nodes: List[GraphNode],
        edges: List[GraphEdge]
    ) -> None:
        items: List[Tuple[str, str, float]] = []
        max_radius = 50.0
        for topic in secondary_math:
            wrapped, radius = self.wrap_and_measure(topic, max_chars=14, font_size=8.0)
            items.append((topic, wrapped, radius))
            max_radius = max(max_radius, radius)

        step_y = max(130.0, math.ceil((max_radius * 2 + 26.0) / 50.0) * 50.0)
        y_positions = self.get_symmetric_y_offsets(len(items), step_y, skip_zero=True)

        for (topic, wrapped, radius), y_pos in zip(items, y_positions):
            node = GraphNode(
                topic,
                wrapped,
                "secondary_math",
                self.COLUMN_X["secondary"],
                y_pos,
                radius,
                8.0
            )
            nodes.append(node)
            edges.append(GraphEdge("Высшая математика", topic, False))

            if direct_nodes:
                nearest = min(direct_nodes, key=lambda dn: abs(dn.y - y_pos))
                edges.append(GraphEdge(topic, nearest.node_id, False))
