from typing import Dict, List, Tuple, Optional
from models import ComponentModel


class DisjointSet:
    def __init__(self):
        self.parent: Dict[Tuple[str, int], Tuple[str, int]] = {}

    def find(self, item: Tuple[str, int]) -> Tuple[str, int]:
        if item not in self.parent:
            self.parent[item] = item
        if self.parent[item] != item:
            self.parent[item] = self.find(self.parent[item])
        return self.parent[item]

    def union(self, item1: Tuple[str, int], item2: Tuple[str, int]) -> None:
        root1 = self.find(item1)
        root2 = self.find(item2)
        if root1 != root2:
            self.parent[root2] = root1


class SimulationResult:
    def __init__(
        self,
        success: bool,
        message: str = "",
        meter_readings: Optional[Dict[str, str]] = None,
    ):
        self.success = success
        self.message = message
        self.meter_readings = meter_readings or {}


class DCSolver:
    @staticmethod
    def _solve_linear_system(a: List[List[float]], b: List[float]) -> Optional[List[float]]:
        n = len(b)
        if n == 0:
            return []

        m = [row[:] + [b[i]] for i, row in enumerate(a)]

        for col in range(n):
            pivot = col
            for row in range(col + 1, n):
                if abs(m[row][col]) > abs(m[pivot][col]):
                    pivot = row
            if abs(m[pivot][col]) < 1e-15:
                return None
            m[col], m[pivot] = m[pivot], m[col]

            div = m[col][col]
            for j in range(col, n + 1):
                m[col][j] /= div

            for row in range(n):
                if row != col:
                    factor = m[row][col]
                    for j in range(col, n + 1):
                        m[row][j] -= factor * m[col][j]

        return [m[i][n] for i in range(n)]

    def _run_mna(
        self,
        components: Dict[str, ComponentModel],
        wires: List[Tuple[Tuple[str, int], Tuple[str, int]]],
        zero_dc_sources: bool = False,
        test_ohmmeter_id: Optional[str] = None,
    ) -> Optional[Tuple[DisjointSet, Tuple[str, int], Dict[Tuple[str, int], int], List[float]]]:
        grounds = [c for c in components.values() if c.comp_type == "ground"]
        dsu = DisjointSet()
        for comp_id, comp in components.items():
            if comp.comp_type == "ground":
                pin_count = 1
            elif comp.comp_type == "potentiometer":
                pin_count = 3
            else:
                pin_count = 2
            for p in range(pin_count):
                dsu.find((comp_id, p))

        for p1, p2 in wires:
            dsu.union(p1, p2)

        ground_root = dsu.find((grounds[0].comp_id, 0))
        for g in grounds[1:]:
            dsu.union(ground_root, (g.comp_id, 0))
        ground_root = dsu.find(ground_root)

        node_roots = set()
        for item in dsu.parent:
            root = dsu.find(item)
            if root != ground_root:
                node_roots.add(root)

        node_list = list(node_roots)
        node_idx = {root: i for i, root in enumerate(node_list)}
        num_nodes = len(node_list)

        dc_sources = [c for c in components.values() if c.comp_type == "dc_source"]
        num_vsrc = len(dc_sources)
        size = num_nodes + num_vsrc

        if size == 0:
            return dsu, ground_root, node_idx, []

        matrix_a = [[0.0] * size for _ in range(size)]
        vector_b = [0.0] * size

        for i in range(num_nodes):
            matrix_a[i][i] += 1e-12

        def stamp_resistor(pin_a: Tuple[str, int], pin_b: Tuple[str, int], resistance: float) -> None:
            g = 1.0 / resistance
            u = node_idx.get(dsu.find(pin_a), -1)
            v = node_idx.get(dsu.find(pin_b), -1)
            if u != -1:
                matrix_a[u][u] += g
            if v != -1:
                matrix_a[v][v] += g
            if u != -1 and v != -1:
                matrix_a[u][v] -= g
                matrix_a[v][u] -= g

        for comp in components.values():
            if comp.comp_type == "potentiometer":
                r_left, r_right = comp.get_potentiometer_branches()
                # Плечо 1: вывод 0 <-> движок 2; Плечо 2: движок 2 <-> вывод 1
                stamp_resistor((comp.comp_id, 0), (comp.comp_id, 2), r_left)
                stamp_resistor((comp.comp_id, 2), (comp.comp_id, 1), r_right)
            else:
                r = comp.get_effective_resistance()
                if r is not None:
                    stamp_resistor((comp.comp_id, 0), (comp.comp_id, 1), r)

        if test_ohmmeter_id and test_ohmmeter_id in components:
            r0 = dsu.find((test_ohmmeter_id, 0))
            r1 = dsu.find((test_ohmmeter_id, 1))
            u = node_idx.get(r0, -1)
            v = node_idx.get(r1, -1)
            i_test = 1e-3
            if u != -1:
                vector_b[u] += i_test
            if v != -1:
                vector_b[v] -= i_test

        for idx, src in enumerate(dc_sources):
            row = num_nodes + idx
            r_pos = dsu.find((src.comp_id, 0))
            r_neg = dsu.find((src.comp_id, 1))
            u = node_idx.get(r_pos, -1)
            v = node_idx.get(r_neg, -1)

            if u != -1:
                matrix_a[u][row] += 1.0
                matrix_a[row][u] += 1.0
            if v != -1:
                matrix_a[v][row] -= 1.0
                matrix_a[row][v] -= 1.0

            vector_b[row] = 0.0 if zero_dc_sources else float(src.params["voltage"])

        solution = self._solve_linear_system(matrix_a, vector_b)
        if solution is None:
            return None

        return dsu, ground_root, node_idx, solution

    def simulate(
        self,
        components: Dict[str, ComponentModel],
        wires: List[Tuple[Tuple[str, int], Tuple[str, int]]],
    ) -> SimulationResult:
        if not components:
            return SimulationResult(False, "Схема пуста.")

        grounds = [c for c in components.values() if c.comp_type == "ground"]
        if not grounds:
            return SimulationResult(False, "В схеме отсутствует обязательное заземление.")

        base_res = self._run_mna(components, wires, zero_dc_sources=False)
        if base_res is None:
            return SimulationResult(
                False,
                "Ошибка расчета: в схеме короткое замыкание источника напряжения.",
            )

        def get_potential(sol_data, pin: Tuple[str, int]) -> float:
            d, gr, n_idx, sol = sol_data
            root = d.find(pin)
            if root == gr:
                return 0.0
            return sol[n_idx[root]]

        # Проверка предельных параметров на каждом из двух плеч потенциометра
        for comp in components.values():
            if comp.comp_type == "potentiometer":
                v0 = get_potential(base_res, (comp.comp_id, 0))
                v1 = get_potential(base_res, (comp.comp_id, 1))
                v2 = get_potential(base_res, (comp.comp_id, 2))
                r_left, r_right = comp.get_potentiometer_branches()

                v_drop_left = abs(v0 - v2)
                v_drop_right = abs(v2 - v1)
                v_total = abs(v0 - v1)

                i_left = v_drop_left / r_left
                i_right = v_drop_right / r_right

                max_v = float(comp.params["max_voltage"])
                max_i = float(comp.params["max_current"])

                if (
                    max(v_drop_left, v_drop_right, v_total) > max_v
                    or max(i_left, i_right) > max_i
                ):
                    return SimulationResult(False, "В схеме ошибка")

        readings: Dict[str, str] = {}
        for comp in components.values():
            if comp.comp_type == "multimeter":
                mode = comp.params.get("mode", "V")
                v0 = get_potential(base_res, (comp.comp_id, 0))
                v1 = get_potential(base_res, (comp.comp_id, 1))
                v_diff = v0 - v1

                if mode == "V":
                    if abs(v_diff) > 1000.0:
                        readings[comp.comp_id] = "ПЕРЕГРУЗКА (>1000В)"
                    else:
                        readings[comp.comp_id] = f"{v_diff:.2f} В"

                elif mode == "A":
                    r_shunt = comp.get_effective_resistance()
                    current = v_diff / r_shunt
                    if abs(current) > 100.0:
                        readings[comp.comp_id] = "ПЕРЕГРУЗКА (>100А)"
                    else:
                        readings[comp.comp_id] = f"{current:.3f} А"

                elif mode == "R":
                    if abs(v_diff) > 1e-3:
                        readings[comp.comp_id] = "ОШИБКА (цепь под напряжением)"
                        continue

                    ohm_res = self._run_mna(
                        components, wires, zero_dc_sources=True, test_ohmmeter_id=comp.comp_id
                    )
                    if ohm_res is None:
                        readings[comp.comp_id] = "∞ (обрыв)"
                    else:
                        vo0 = get_potential(ohm_res, (comp.comp_id, 0))
                        vo1 = get_potential(ohm_res, (comp.comp_id, 1))
                        r_meas = abs(vo0 - vo1) / 1e-3
                        if r_meas > 1e8:
                            readings[comp.comp_id] = "∞ (обрыв)"
                        else:
                            readings[comp.comp_id] = f"{r_meas:.2f} Ом"

        return SimulationResult(True, "Симуляция успешно завершена.", readings)
