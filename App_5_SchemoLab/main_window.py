import copy
import json
import uuid
from typing import Dict, List, Optional, Any
from PySide6.QtCore import Qt, QMimeData, QPointF, QRectF, QPoint
from PySide6.QtGui import (
    QDrag,
    QMouseEvent,
    QKeyEvent,
    QKeySequence,
    QShortcut,
    QWheelEvent,
)
from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QHBoxLayout,
    QVBoxLayout,
    QListWidget,
    QListWidgetItem,
    QGraphicsView,
    QPushButton,
    QLabel,
    QMessageBox,
    QFrame,
    QFileDialog,
)
from models import ComponentModel
from solver import DCSolver
from dialogs import NoticeDialog
from graphics_items import CircuitScene, ComponentItem, PinItem, WireItem, GRID_SIZE

AC_ERROR_TEXT = (
    'Это тестовый образец программы, созданный только для раздела "Постоянный ток". '
    "Пожалуйста, обратитесь к разработчику для модернизации программы:\n\n"
    "Name: Ильдар Мустафин\n"
    "Email: main@brainsburg.university"
)


class ComponentPalette(QListWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(240)
        self.setDragEnabled(True)

        items = [
            ("capacitor", "┤├ Конденсатор (твердотельный)"),
            ("inductor", "⌇⌇ Катушка индуктивности"),
            ("resistor", "▭ Резистор"),
            ("potentiometer", "⍍ Потенциометр"),
            ("dc_source", "⎓ Источник пост. тока (0.1–350В)"),
            ("ac_source", "∿ Источник перем. тока (1Гц–5кГц)"),
            ("multimeter", "⏣ Мультиметр (100А / 1000В)"),
            ("ground", "⏚ Заземление"),
        ]

        for comp_type, label in items:
            item = QListWidgetItem(label)
            item.setData(Qt.UserRole, comp_type)
            self.addItem(item)

    def startDrag(self, supportedActions) -> None:
        item = self.currentItem()
        if not item:
            return
        comp_type = item.data(Qt.UserRole)

        mime = QMimeData()
        mime.setText(comp_type)
        drag = QDrag(self)
        drag.setMimeData(mime)
        drag.exec(Qt.CopyAction)


class CircuitView(QGraphicsView):
    def __init__(self, scene: CircuitScene, main_window: "MainWindow"):
        super().__init__(scene)
        self.main_window = main_window
        self.setAcceptDrops(True)
        self.setMouseTracking(True)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.active_wire: Optional[WireItem] = None
        self.hovered_pin: Optional[PinItem] = None
        self.zoom_factor = 1.0

        self._is_panning = False
        self._pan_start = QPoint()

    def wheelEvent(self, event: QWheelEvent) -> None:
        zoom_in_factor = 1.15
        zoom_out_factor = 1.0 / zoom_in_factor

        if event.angleDelta().y() > 0:
            factor = zoom_in_factor
        else:
            factor = zoom_out_factor

        new_zoom = self.zoom_factor * factor
        if 0.25 <= new_zoom <= 4.0:
            self.zoom_factor = new_zoom
            self.scale(factor, factor)

    def _find_pin_near(self, scene_pos: QPointF, radius: float = 10.0) -> Optional[PinItem]:
        search_rect = QRectF(
            scene_pos.x() - radius,
            scene_pos.y() - radius,
            radius * 2,
            radius * 2,
        )
        for item in self.scene().items(search_rect):
            if isinstance(item, PinItem):
                return item
        return None

    def cancel_active_wire(self) -> None:
        if self.active_wire is not None:
            self.active_wire.detach()
            self.scene().removeItem(self.active_wire)
            self.active_wire = None
            self.main_window.set_status("Режим: Редактирование схемы", "#1565C0")

    def dragEnterEvent(self, event) -> None:
        if event.mimeData().hasText():
            event.acceptProposedAction()

    def dragMoveEvent(self, event) -> None:
        if event.mimeData().hasText():
            event.acceptProposedAction()

    def dropEvent(self, event) -> None:
        comp_type = event.mimeData().text()
        pos = self.mapToScene(event.position().toPoint())
        snapped = QPointF(
            round(pos.x() / GRID_SIZE) * GRID_SIZE,
            round(pos.y() / GRID_SIZE) * GRID_SIZE,
        )
        self.main_window.add_component(comp_type, snapped, record_undo=True)
        event.acceptProposedAction()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        scene_pos = self.mapToScene(event.pos())

        if event.button() == Qt.MiddleButton:
            self._is_panning = True
            self._pan_start = event.pos()
            self.setCursor(Qt.ClosedHandCursor)
            event.accept()
            return

        if event.button() == Qt.RightButton:
            if self.active_wire is not None:
                self.cancel_active_wire()
                return
            if self.main_window.paste_on_click:
                self.main_window.cancel_paste_mode()
                return
            self._is_panning = True
            self._pan_start = event.pos()
            self.setCursor(Qt.ClosedHandCursor)
            event.accept()
            return

        if event.button() == Qt.LeftButton:
            if self.main_window.paste_on_click and self.main_window.copied_template:
                snapped = QPointF(
                    round(scene_pos.x() / GRID_SIZE) * GRID_SIZE,
                    round(scene_pos.y() / GRID_SIZE) * GRID_SIZE,
                )
                self.main_window.paste_at(snapped)
                return

            pin = self._find_pin_near(scene_pos)
            if pin is not None:
                if self.active_wire is None:
                    self.active_wire = WireItem(pin)
                    self.scene().addItem(self.active_wire)
                    self.main_window.set_status(
                        "Прокладка провода: коснитесь другой клеммы (ESC — отмена)",
                        "#2E7D32",
                    )
                else:
                    if pin != self.active_wire.start_pin:
                        self.main_window.save_undo_snapshot()
                        self.active_wire.set_end_pin(pin)
                        self.main_window.register_wire(self.active_wire)
                        self.active_wire = None
                        self.main_window.set_status("Режим: Редактирование схемы", "#1565C0")
                return
            elif self.active_wire is not None:
                self.cancel_active_wire()
                return

        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._is_panning:
            delta = event.pos() - self._pan_start
            self._pan_start = event.pos()
            self.horizontalScrollBar().setValue(
                self.horizontalScrollBar().value() - delta.x()
            )
            self.verticalScrollBar().setValue(
                self.verticalScrollBar().value() - delta.y()
            )
            event.accept()
            return

        scene_pos = self.mapToScene(event.pos())

        pin = self._find_pin_near(scene_pos)
        if pin != self.hovered_pin:
            if self.hovered_pin is not None:
                self.hovered_pin.set_highlighted(False)
            self.hovered_pin = pin
            if self.hovered_pin is not None:
                self.hovered_pin.set_highlighted(True)

        if self.active_wire is not None:
            self.active_wire.update_temp_end(scene_pos)
            if pin is not None and pin != self.active_wire.start_pin:
                self.main_window.save_undo_snapshot()
                self.active_wire.set_end_pin(pin)
                self.main_window.register_wire(self.active_wire)
                self.active_wire = None
                self.main_window.set_status("Режим: Редактирование схемы", "#1565C0")

        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if self._is_panning and event.button() in (Qt.MiddleButton, Qt.RightButton):
            self._is_panning = False
            self.setCursor(Qt.ArrowCursor)
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if (event.modifiers() & Qt.ControlModifier) and event.key() == Qt.Key_Z:
            self.main_window.undo()
            return
        if (event.modifiers() & Qt.ControlModifier) and event.key() == Qt.Key_R:
            self.main_window.rotate_selected()
            return
        if (event.modifiers() & Qt.ControlModifier) and event.key() == Qt.Key_C:
            self.main_window.copy_selected()
            return
        if (event.modifiers() & Qt.ControlModifier) and event.key() == Qt.Key_V:
            cursor_scene_pos = self.mapToScene(self.mapFromGlobal(self.cursor().pos()))
            snapped = QPointF(
                round(cursor_scene_pos.x() / GRID_SIZE) * GRID_SIZE,
                round(cursor_scene_pos.y() / GRID_SIZE) * GRID_SIZE,
            )
            self.main_window.paste_at(snapped)
            return

        if event.key() in (Qt.Key_Delete, Qt.Key_Backspace):
            self.main_window.delete_selected()
        elif event.key() == Qt.Key_Escape:
            self.cancel_active_wire()
            self.main_window.cancel_paste_mode()
        super().keyPressEvent(event)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Учебный симулятор электрических цепей (Постоянный ток)")
        self.resize(1120, 740)

        self.component_items: Dict[str, ComponentItem] = {}
        self.wires: List[WireItem] = []
        self.solver = DCSolver()

        self.copied_template: Optional[Dict[str, Any]] = None
        self.paste_on_click: bool = False
        self.undo_stack: List[Dict[str, Any]] = []

        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)

        # Левая панель
        left_panel = QFrame()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(4, 4, 4, 4)

        left_layout.addWidget(QLabel("<b>Элементы схемы:</b>"))
        self.palette = ComponentPalette()
        self.palette.itemClicked.connect(self._on_palette_clicked)
        left_layout.addWidget(self.palette)

        self.mode_label = QLabel("Режим: Редактирование схемы")
        self.mode_label.setWordWrap(True)
        self.mode_label.setStyleSheet("color: #1565C0; font-weight: bold;")
        left_layout.addWidget(self.mode_label)

        hint = QLabel(
            "• Колесо мыши — масштаб поля\n"
            "• Зажатое колесо / ПКМ — сдвиг поля\n"
            "• Наведение на клемму + ЛКМ — провод\n"
            "• Двойной клик — номиналы\n"
            "• Клик + Ctrl+R — поворот на 90°\n"
            "• Ctrl+C, затем ЛКМ (или Ctrl+V) — копия\n"
            "• Ctrl+Z — отмена последнего действия\n"
            "• Del — удалить | ESC — отмена"
        )
        hint.setStyleSheet("color: #555555; font-size: 11px;")
        left_layout.addWidget(hint)

        # Кнопки копирования, вставки и отмены
        cp_layout = QHBoxLayout()
        self.copy_btn = QPushButton("Копировать")
        self.copy_btn.clicked.connect(self.copy_selected)
        cp_layout.addWidget(self.copy_btn)

        self.paste_btn = QPushButton("Вставить ЛКМ")
        self.paste_btn.clicked.connect(self.enable_paste_mode)
        cp_layout.addWidget(self.paste_btn)
        left_layout.addLayout(cp_layout)

        self.undo_btn = QPushButton("↩ Отменить (Ctrl+Z)")
        self.undo_btn.clicked.connect(self.undo)
        left_layout.addWidget(self.undo_btn)

        # Кнопки сохранения и загрузки
        file_layout = QHBoxLayout()
        self.save_btn = QPushButton("Сохранить")
        self.save_btn.clicked.connect(self.save_circuit)
        file_layout.addWidget(self.save_btn)

        self.load_btn = QPushButton("Загрузить")
        self.load_btn.clicked.connect(self.load_circuit)
        file_layout.addWidget(self.load_btn)
        left_layout.addLayout(file_layout)

        self.run_btn = QPushButton("▶ Запустить расчет")
        self.run_btn.setStyleSheet(
            "background-color: #2E7D32; color: white; font-weight: bold; padding: 8px;"
        )
        self.run_btn.clicked.connect(self.run_simulation)
        left_layout.addWidget(self.run_btn)

        self.clear_btn = QPushButton("Очистить поле")
        self.clear_btn.clicked.connect(lambda: self.clear_circuit(record_undo=True))
        left_layout.addWidget(self.clear_btn)

        main_layout.addWidget(left_panel)

        # Правая часть — холст
        self.scene = CircuitScene(self)
        self.view = CircuitView(self.scene, self)
        main_layout.addWidget(self.view, stretch=1)

        # Глобальные горячие клавиши
        QShortcut(QKeySequence("Ctrl+Z"), self).activated.connect(self.undo)
        QShortcut(QKeySequence("Ctrl+R"), self).activated.connect(self.rotate_selected)
        QShortcut(QKeySequence("Ctrl+C"), self).activated.connect(self.copy_selected)
        QShortcut(QKeySequence("Ctrl+S"), self).activated.connect(self.save_circuit)

    def set_status(self, text: str, color: str = "#1565C0") -> None:
        self.mode_label.setText(text)
        self.mode_label.setStyleSheet(f"color: {color}; font-weight: bold;")

    # --- Механизм Undo (Ctrl+Z) ---

    def capture_state(self) -> Dict[str, Any]:
        return {
            "components": [
                {
                    "comp_id": cid,
                    "comp_type": item.model.comp_type,
                    "params": copy.deepcopy(item.model.params),
                    "x": item.pos().x(),
                    "y": item.pos().y(),
                    "rotation": item.rotation(),
                }
                for cid, item in self.component_items.items()
            ],
            "wires": [
                {
                    "start": list(w.start_pin.get_id()),
                    "end": list(w.end_pin.get_id()),
                }
                for w in self.wires
                if w.end_pin is not None
            ],
        }

    def push_undo_state(self, state: Dict[str, Any]) -> None:
        if self.undo_stack and self.undo_stack[-1] == state:
            return
        self.undo_stack.append(state)
        if len(self.undo_stack) > 50:
            self.undo_stack.pop(0)

    def save_undo_snapshot(self) -> None:
        self.push_undo_state(self.capture_state())

    def push_undo_from_move(self, moved_cid: str, old_pos: QPointF) -> None:
        state = self.capture_state()
        for comp in state["components"]:
            if comp["comp_id"] == moved_cid:
                comp["x"] = old_pos.x()
                comp["y"] = old_pos.y()
                break
        self.push_undo_state(state)

    def restore_state(self, data: Dict[str, Any]) -> None:
        self.clear_circuit(record_undo=False)

        for c_data in data.get("components", []):
            self.add_component(
                comp_type=c_data["comp_type"],
                pos=QPointF(float(c_data["x"]), float(c_data["y"])),
                comp_id=c_data["comp_id"],
                params=c_data.get("params", {}),
                rotation=float(c_data.get("rotation", 0.0)),
                record_undo=False,
            )

        for w_data in data.get("wires", []):
            s_id, s_idx = w_data["start"]
            e_id, e_idx = w_data["end"]
            start_comp = self.component_items.get(s_id)
            end_comp = self.component_items.get(e_id)
            if start_comp and end_comp:
                if 0 <= s_idx < len(start_comp.pins) and 0 <= e_idx < len(end_comp.pins):
                    wire = WireItem(start_comp.pins[s_idx], end_comp.pins[e_idx])
                    self.scene.addItem(wire)
                    self.register_wire(wire)

    def undo(self) -> None:
        if self.view.active_wire is not None:
            self.view.cancel_active_wire()
            return
        if not self.undo_stack:
            self.set_status("Нет действий для отмены", "#D84315")
            return
        prev_state = self.undo_stack.pop()
        self.restore_state(prev_state)
        self.set_status("Последнее действие отменено", "#2E7D32")

    # -------------------------------

    def _on_palette_clicked(self, item: QListWidgetItem) -> None:
        comp_type = item.data(Qt.UserRole)
        temp_model = ComponentModel.create("check", comp_type)
        if temp_model.is_ac_only:
            dialog = NoticeDialog("Ограничение версии", AC_ERROR_TEXT, self)
            dialog.exec()

    def add_component(
        self,
        comp_type: str,
        pos: QPointF,
        comp_id: Optional[str] = None,
        params: Optional[Dict[str, Any]] = None,
        rotation: float = 0.0,
        record_undo: bool = False,
    ) -> Optional[ComponentItem]:
        cid = comp_id or str(uuid.uuid4())
        model = ComponentModel.create(cid, comp_type)

        if model.is_ac_only:
            dialog = NoticeDialog("Ограничение версии", AC_ERROR_TEXT, self)
            dialog.exec()
            return None

        if record_undo:
            self.save_undo_snapshot()

        if params:
            model.params.update(copy.deepcopy(params))

        item = ComponentItem(model)
        item.setPos(pos)
        if rotation:
            item.setRotation(rotation)
        self.scene.addItem(item)
        self.component_items[cid] = item
        return item

    def register_wire(self, wire: WireItem) -> None:
        self.wires.append(wire)

    def rotate_selected(self) -> None:
        selected = [it for it in self.scene.selectedItems() if isinstance(it, ComponentItem)]
        if not selected:
            return
        self.save_undo_snapshot()
        for item in selected:
            item.rotate_90()

    def copy_selected(self) -> None:
        selected_comps = [
            it for it in self.scene.selectedItems() if isinstance(it, ComponentItem)
        ]
        if not selected_comps:
            self.set_status("Сначала выделите элемент кликом ЛКМ", "#D84315")
            return

        src = selected_comps[0]
        self.copied_template = {
            "comp_type": src.model.comp_type,
            "params": copy.deepcopy(src.model.params),
            "rotation": src.rotation(),
        }
        self.paste_on_click = True
        self.set_status(
            "Элемент скопирован: кликните ЛКМ по полю для вставки (ESC — выход)",
            "#6A1B9A",
        )

    def enable_paste_mode(self) -> None:
        if not self.copied_template:
            self.set_status("Буфер пуст: выделите элемент и нажмите Ctrl+C", "#D84315")
            return
        self.paste_on_click = True
        self.set_status(
            "Режим вставки: кликните ЛКМ по полю (ESC — выход)",
            "#6A1B9A",
        )

    def cancel_paste_mode(self) -> None:
        self.paste_on_click = False
        self.set_status("Режим: Редактирование схемы", "#1565C0")

    def paste_at(self, pos: QPointF) -> None:
        if not self.copied_template:
            return
        new_item = self.add_component(
            comp_type=self.copied_template["comp_type"],
            pos=pos,
            params=self.copied_template["params"],
            rotation=self.copied_template["rotation"],
            record_undo=True,
        )
        if new_item:
            self.scene.clearSelection()
            new_item.setSelected(True)
            self.cancel_paste_mode()

    def delete_selected(self) -> None:
        selected = list(self.scene.selectedItems())
        if not selected:
            return
        self.save_undo_snapshot()
        for item in selected:
            if isinstance(item, ComponentItem):
                for pin in item.pins:
                    for wire in list(pin.wires):
                        wire.detach()
                        if wire in self.wires:
                            self.wires.remove(wire)
                        self.scene.removeItem(wire)
                self.component_items.pop(item.model.comp_id, None)
                self.scene.removeItem(item)
            elif isinstance(item, WireItem):
                item.detach()
                if item in self.wires:
                    self.wires.remove(item)
                self.scene.removeItem(item)

    def clear_circuit(self, record_undo: bool = False) -> None:
        if record_undo and (self.component_items or self.wires):
            self.save_undo_snapshot()
        self.view.cancel_active_wire()
        self.view.hovered_pin = None
        self.scene.clear()
        self.component_items.clear()
        self.wires.clear()
        self.cancel_paste_mode()

    def save_circuit(self) -> None:
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Сохранить схему",
            "circuit.json",
            "Файлы схем (*.json)",
        )
        if not file_path:
            return

        data = self.capture_state()

        try:
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            self.set_status("Схема успешно сохранена", "#2E7D32")
        except OSError as exc:
            QMessageBox.critical(self, "Ошибка сохранения", f"Не удалось сохранить файл:\n{exc}")

    def load_circuit(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Загрузить схему",
            "",
            "Файлы схем (*.json)",
        )
        if not file_path:
            return

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as exc:
            QMessageBox.critical(self, "Ошибка загрузки", f"Не удалось прочитать файл:\n{exc}")
            return

        self.save_undo_snapshot()
        self.restore_state(data)
        self.set_status("Схема загружена", "#2E7D32")

    def run_simulation(self) -> None:
        models = {cid: item.model for cid, item in self.component_items.items()}
        wire_pairs = [
            (w.start_pin.get_id(), w.end_pin.get_id())
            for w in self.wires
            if w.end_pin is not None
        ]

        result = self.solver.simulate(models, wire_pairs)

        for item in self.component_items.values():
            item.display_reading = ""
            item.update()

        if not result.success:
            dialog = NoticeDialog("Результат проверки", result.message, self)
            dialog.exec()
            return

        for comp_id, reading in result.meter_readings.items():
            if comp_id in self.component_items:
                self.component_items[comp_id].display_reading = reading
                self.component_items[comp_id].update()
