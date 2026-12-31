from dataclasses import dataclass, field
from typing import Dict, Any, Optional, Tuple


@dataclass
class ComponentModel:
    comp_id: str
    comp_type: str
    name: str
    is_ac_only: bool = False
    params: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def create(cls, comp_id: str, comp_type: str) -> "ComponentModel":
        if comp_type == "resistor":
            return cls(
                comp_id=comp_id,
                comp_type=comp_type,
                name="Резистор",
                params={"resistance": 100.0},
            )
        elif comp_type == "potentiometer":
            return cls(
                comp_id=comp_id,
                comp_type=comp_type,
                name="Потенциометр",
                params={
                    "resistance": 1000.0,  # Общее сопротивление, Ом
                    "position": 50.0,      # Положение движка, % (0% = у левого вывода, 100% = у правого)
                    "max_voltage": 50.0,   # Предел по напряжению, В
                    "max_current": 0.5,    # Предел по току, А
                },
            )
        elif comp_type == "dc_source":
            return cls(
                comp_id=comp_id,
                comp_type=comp_type,
                name="Источник DC",
                params={"voltage": 12.0},
            )
        elif comp_type == "ac_source":
            return cls(
                comp_id=comp_id,
                comp_type=comp_type,
                name="Источник AC",
                is_ac_only=True,
                params={"voltage": 220.0, "frequency": 50.0},
            )
        elif comp_type == "capacitor":
            return cls(
                comp_id=comp_id,
                comp_type=comp_type,
                name="Конденсатор",
                is_ac_only=True,
                params={"capacitance": 10.0},
            )
        elif comp_type == "inductor":
            return cls(
                comp_id=comp_id,
                comp_type=comp_type,
                name="Катушка",
                is_ac_only=True,
                params={"inductance": 10.0},
            )
        elif comp_type == "multimeter":
            return cls(
                comp_id=comp_id,
                comp_type=comp_type,
                name="Мультиметр",
                params={"mode": "V"},
            )
        elif comp_type == "ground":
            return cls(
                comp_id=comp_id,
                comp_type=comp_type,
                name="Заземление",
                params={},
            )
        raise ValueError(f"Неизвестный тип компонента: {comp_type}")

    def get_potentiometer_branches(self) -> Tuple[float, float]:
        total_r = max(1e-4, float(self.params["resistance"]))
        pos = max(0.0, min(100.0, float(self.params["position"]))) / 100.0
        r_left = max(1e-6, total_r * pos)
        r_right = max(1e-6, total_r * (1.0 - pos))
        return r_left, r_right

    def get_effective_resistance(self) -> Optional[float]:
        if self.comp_type == "resistor":
            return max(1e-6, float(self.params["resistance"]))
        if self.comp_type == "multimeter":
            mode = self.params["mode"]
            if mode == "V":
                return 1e9
            elif mode == "A":
                return 1e-4
            elif mode == "R":
                return 1e9
        return None
