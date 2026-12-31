from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QDoubleSpinBox,
    QSlider,
    QComboBox,
    QDialogButtonBox,
    QLabel,
    QPushButton,
)
from models import ComponentModel


class NoticeDialog(QDialog):
    def __init__(self, title: str, text: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setFixedSize(480, 260)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)

        label = QLabel(text)
        label.setWordWrap(True)
        label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        label.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        label.setStyleSheet("font-size: 13px; line-height: 1.4;")
        layout.addWidget(label, stretch=1)

        ok_btn = QPushButton("ОК")
        ok_btn.setFixedWidth(100)
        ok_btn.clicked.connect(self.accept)
        layout.addWidget(ok_btn, alignment=Qt.AlignRight)


class ComponentPropertiesDialog(QDialog):
    def __init__(self, model: ComponentModel, parent=None):
        super().__init__(parent)
        self.model = model
        self.setWindowTitle(f"Свойства: {model.name}")
        self.setMinimumWidth(360)

        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.inputs = {}

        if model.comp_type == "resistor":
            spin = self._make_spinbox(0.01, 1e7, model.params["resistance"], " Ом")
            form.addRow("Сопротивление:", spin)
            self.inputs["resistance"] = spin

        elif model.comp_type == "potentiometer":
            r_spin = self._make_spinbox(1.0, 1e7, model.params["resistance"], " Ом")
            pos_spin = self._make_spinbox(0.0, 100.0, model.params["position"], " %")
            pos_spin.setDecimals(1)

            slider = QSlider(Qt.Horizontal)
            slider.setRange(0, 1000)
            slider.setValue(int(round(float(model.params["position"]) * 10)))

            # Синхронизация ползунка и числового поля
            slider.valueChanged.connect(lambda val: pos_spin.setValue(val / 10.0))
            pos_spin.valueChanged.connect(
                lambda val: slider.blockSignals(True)
                or slider.setValue(int(round(val * 10)))
                or slider.blockSignals(False)
            )

            slider_box = QHBoxLayout()
            slider_box.addWidget(QLabel("Вывод 1"))
            slider_box.addWidget(slider, stretch=1)
            slider_box.addWidget(QLabel("Вывод 2"))

            v_max = self._make_spinbox(0.1, 1000.0, model.params["max_voltage"], " В")
            i_max = self._make_spinbox(0.001, 100.0, model.params["max_current"], " А")

            form.addRow("Номинал (общий):", r_spin)
            form.addRow("Положение движка:", pos_spin)
            form.addRow("Регулятор:", slider_box)
            form.addRow("Макс. напряжение:", v_max)
            form.addRow("Макс. ток:", i_max)

            self.inputs["resistance"] = r_spin
            self.inputs["position"] = pos_spin
            self.inputs["max_voltage"] = v_max
            self.inputs["max_current"] = i_max

        elif model.comp_type == "dc_source":
            v_spin = self._make_spinbox(0.1, 350.0, model.params["voltage"], " В")
            form.addRow("Напряжение (0.1–350 В):", v_spin)
            self.inputs["voltage"] = v_spin

        elif model.comp_type == "multimeter":
            combo = QComboBox()
            combo.addItem("Вольтметр (до 1000 В)", "V")
            combo.addItem("Амперметр (до 100 А)", "A")
            combo.addItem("Омметр (общее сопротивление)", "R")

            mode_map = {"V": 0, "A": 1, "R": 2}
            combo.setCurrentIndex(mode_map.get(model.params.get("mode", "V"), 0))

            form.addRow("Режим измерения:", combo)
            self.inputs["mode"] = combo

        elif model.comp_type == "ground":
            form.addRow(QLabel("Опорный узел с потенциалом 0 В."))

        layout.addLayout(form)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    @staticmethod
    def _make_spinbox(min_val: float, max_val: float, val: float, suffix: str) -> QDoubleSpinBox:
        sb = QDoubleSpinBox()
        sb.setRange(min_val, max_val)
        sb.setDecimals(3)
        sb.setValue(float(val))
        sb.setSuffix(suffix)
        return sb

    def apply_changes(self) -> None:
        for key, widget in self.inputs.items():
            if isinstance(widget, QDoubleSpinBox):
                self.model.params[key] = widget.value()
            elif isinstance(widget, QComboBox):
                self.model.params[key] = widget.currentData()
