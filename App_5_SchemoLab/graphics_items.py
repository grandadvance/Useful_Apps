from typing import List, Optional, Tuple
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QPainter, QPen, QBrush, QColor, QFont, QPainterPath
from PySide6.QtWidgets import (
    QGraphicsScene,
    QGraphicsItem,
    QGraphicsEllipseItem,
    QGraphicsPathItem,
)
from models import ComponentModel
from dialogs import ComponentPropertiesDialog

GRID_SIZE = 20


class CircuitScene(QGraphicsScene):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setSceneRect(0, 0, 2400, 1800)
        self.bg_color = QColor("#F5F0E6")
        self.grid_pen = QPen(QColor("#C8C0B0"), 1, Qt.DashDotLine)

    def drawBackground(self, painter: QPainter, rect: QRectF) -> None:
        painter.fillRect(rect, self.bg_color)
        painter.setPen(self.grid_pen)

        left = int(rect.left()) - (int(rect.left()) % GRID_SIZE)
        top = int(rect.top()) - (int(rect.top()) % GRID_SIZE)

        for x in range(left, int(rect.right()), GRID_SIZE):
            painter.drawLine(x, int(rect.top()), x, int(rect.bottom()))
        for y in range(top, int(rect.bottom()), GRID_SIZE):
            painter.drawLine(int(rect.left()), y, int(rect.right()), y)


class PinItem(QGraphicsEllipseItem):
    def __init__(self, parent_comp: "ComponentItem", pin_index: int, x: float, y: float):
        super().__init__(-5, -5, 10, 10, parent_comp)
        self.parent_comp = parent_comp
        self.pin_index = pin_index
        self.setPos(x, y)
        self.default_brush = QBrush(QColor("#D32F2F"))
        self.hover_brush = QBrush(QColor("#00C853"))
        self.setBrush(self.default_brush)
        self.setPen(QPen(Qt.black, 1))
        self.setZValue(4)
        self.setAcceptHoverEvents(True)
        self.wires: List["WireItem"] = []

    def get_id(self) -> Tuple[str, int]:
        return (self.parent_comp.model.comp_id, self.pin_index)

    def set_highlighted(self, state: bool) -> None:
        if state:
            self.setRect(-7, -7, 14, 14)
            self.setBrush(self.hover_brush)
        else:
            self.setRect(-5, -5, 10, 10)
            self.setBrush(self.default_brush)

    def hoverEnterEvent(self, event) -> None:
        self.set_highlighted(True)
        super().hoverEnterEvent(event)

    def hoverLeaveEvent(self, event) -> None:
        self.set_highlighted(False)
        super().hoverLeaveEvent(event)


class WireItem(QGraphicsPathItem):
    def __init__(self, start_pin: PinItem, end_pin: Optional[PinItem] = None):
        super().__init__()
        self.start_pin = start_pin
        self.end_pin = end_pin
        self.temp_end_pos: Optional[QPointF] = None

        self.setFlags(QGraphicsItem.ItemIsSelectable)
        self.default_pen = QPen(QColor("#1B5E20"), 2.2)
        self.default_pen.setCapStyle(Qt.RoundCap)
        self.default_pen.setJoinStyle(Qt.RoundJoin)

        self.selected_pen = QPen(QColor("#0D47A1"), 3.0)
        self.selected_pen.setCapStyle(Qt.RoundCap)
        self.selected_pen.setJoinStyle(Qt.RoundJoin)

        self.setPen(self.default_pen)
        self.setZValue(1)

        self.start_pin.wires.append(self)
        if self.end_pin:
            self.end_pin.wires.append(self)
        self.update_path()

    def set_end_pin(self, end_pin: PinItem) -> None:
        self.end_pin = end_pin
        self.temp_end_pos = None
        self.end_pin.wires.append(self)
        self.update_path()

    def update_temp_end(self, pos: QPointF) -> None:
        self.temp_end_pos = pos
        self.update_path()

    def update_path(self) -> None:
        p1 = self.start_pin.scenePos()
        p2 = self.end_pin.scenePos() if self.end_pin else (self.temp_end_pos or p1)

        path = QPainterPath(p1)
        mid_x = (p1.x() + p2.x()) / 2.0
        path.lineTo(mid_x, p1.y())
        path.lineTo(mid_x, p2.y())
        path.lineTo(p2)
        self.setPath(path)

    def paint(self, painter: QPainter, option, widget=None) -> None:
        self.setPen(self.selected_pen if self.isSelected() else self.default_pen)
        super().paint(painter, option, widget)

    def detach(self) -> None:
        if self in self.start_pin.wires:
            self.start_pin.wires.remove(self)
        if self.end_pin and self in self.end_pin.wires:
            self.end_pin.wires.remove(self)


class ComponentItem(QGraphicsItem):
    def __init__(self, model: ComponentModel):
        super().__init__()
        self.model = model
        self.display_reading: str = ""
        self._drag_start_pos: Optional[QPointF] = None
        self.setFlags(
            QGraphicsItem.ItemIsMovable
            | QGraphicsItem.ItemIsSelectable
            | QGraphicsItem.ItemSendsGeometryChanges
        )
        self.setZValue(2)

        self.pins: List[PinItem] = []
        if model.comp_type == "ground":
            self.pins.append(PinItem(self, 0, 0, -20))
        elif model.comp_type == "potentiometer":
            # 0 — левый вывод, 1 — правый вывод, 2 — подвижный движок (сверху)
            self.pins.append(PinItem(self, 0, -40, 0))
            self.pins.append(PinItem(self, 1, 40, 0))
            self.pins.append(PinItem(self, 2, 0, -40))
        else:
            self.pins.append(PinItem(self, 0, -40, 0))
            self.pins.append(PinItem(self, 1, 40, 0))

    def boundingRect(self) -> QRectF:
        return QRectF(-120, -120, 240, 240)

    def shape(self) -> QPainterPath:
        path = QPainterPath()
        if self.model.comp_type == "ground":
            path.addRect(QRectF(-20, -20, 40, 35))
        elif self.model.comp_type == "potentiometer":
            path.addRect(QRectF(-35, -30, 70, 50))
        else:
            path.addRect(QRectF(-35, -20, 70, 40))
        return path

    def rotate_90(self) -> None:
        self.prepareGeometryChange()
        new_angle = (self.rotation() + 90) % 360
        self.setRotation(new_angle)
        for pin in self.pins:
            for wire in pin.wires:
                wire.update_path()
        self.update()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self._drag_start_pos = self.pos()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if (
            event.button() == Qt.LeftButton
            and self._drag_start_pos is not None
            and self.pos() != self._drag_start_pos
        ):
            scene = self.scene()
            if scene and hasattr(scene.parent(), "push_undo_from_move"):
                scene.parent().push_undo_from_move(self.model.comp_id, self._drag_start_pos)
        self._drag_start_pos = None
        super().mouseReleaseEvent(event)

    def itemChange(self, change, value):
        if change == QGraphicsItem.ItemPositionChange and self.scene():
            new_pos: QPointF = value
            snapped_x = round(new_pos.x() / GRID_SIZE) * GRID_SIZE
            snapped_y = round(new_pos.y() / GRID_SIZE) * GRID_SIZE
            return QPointF(snapped_x, snapped_y)
        elif change == QGraphicsItem.ItemPositionHasChanged:
            for pin in self.pins:
                for wire in pin.wires:
                    wire.update_path()
        return super().itemChange(change, value)

    def mouseDoubleClickEvent(self, event):
        scene = self.scene()
        main_win = scene.parent() if scene else None
        prev_state = main_win.capture_state() if main_win and hasattr(main_win, "capture_state") else None

        dialog = ComponentPropertiesDialog(self.model)
        if dialog.exec():
            if prev_state is not None:
                main_win.push_undo_state(prev_state)
            dialog.apply_changes()
            self.display_reading = ""
            self.update()
        super().mouseDoubleClickEvent(event)

    def _get_subtitle(self) -> str:
        t = self.model.comp_type
        p = self.model.params
        if t == "resistor":
            return f"{p['resistance']:g} Ом"
        if t == "potentiometer":
            return f"{p['resistance']:g} Ом ({p['position']:g}%)"
        if t == "dc_source":
            return f"{p['voltage']:g} В"
        if t == "multimeter":
            mode_names = {"V": "Вольтметр", "A": "Амперметр", "R": "Омметр"}
            mode_label = mode_names.get(p["mode"], "Вольтметр")
            return self.display_reading if self.display_reading else mode_label
        return ""

    def paint(self, painter: QPainter, option, widget=None) -> None:
        painter.setRenderHint(QPainter.Antialiasing)

        t = self.model.comp_type

        if self.isSelected():
            painter.save()
            sel_pen = QPen(QColor("#1976D2"), 1.5, Qt.DashLine)
            sel_brush = QBrush(QColor(25, 118, 210, 30))
            painter.setPen(sel_pen)
            painter.setBrush(sel_brush)
            if t == "ground":
                painter.drawRoundedRect(QRectF(-22, -22, 44, 38), 6, 6)
            elif t == "potentiometer":
                painter.drawRoundedRect(QRectF(-36, -32, 72, 54), 6, 6)
            else:
                painter.drawRoundedRect(QRectF(-36, -22, 72, 44), 6, 6)
            painter.restore()

        pen_color = QColor("#0D47A1") if self.isSelected() else QColor("#212121")
        pen = QPen(pen_color, 2)
        painter.setPen(pen)

        if t == "resistor":
            painter.drawLine(-40, 0, -20, 0)
            painter.drawLine(20, 0, 40, 0)
            painter.setBrush(QBrush(QColor("#FFF8E1")))
            painter.drawRect(-20, -8, 40, 16)

        elif t == "potentiometer":
            # Боковые выводы (0 и 1)
            painter.drawLine(-40, 0, -20, 0)
            painter.drawLine(20, 0, 40, 0)
            painter.setBrush(QBrush(QColor("#FFF8E1")))
            painter.drawRect(-20, -8, 40, 16)

            # Положение стрелки движка в зависимости от position (0..100%)
            pos_ratio = max(0.0, min(100.0, float(self.model.params["position"]))) / 100.0
            wiper_x = -16.0 + 32.0 * pos_ratio

            # Верхний вывод движка (2) и стрелка на корпус резистора
            painter.drawLine(0, -40, 0, -24)
            painter.drawLine(0, -24, int(round(wiper_x)), -24)
            painter.drawLine(int(round(wiper_x)), -24, int(round(wiper_x)), -9)
            painter.drawLine(int(round(wiper_x)), -9, int(round(wiper_x - 3)), -14)
            painter.drawLine(int(round(wiper_x)), -9, int(round(wiper_x + 3)), -14)

        elif t == "dc_source":
            painter.drawLine(-40, 0, -6, 0)
            painter.drawLine(6, 0, 40, 0)
            painter.drawLine(-6, -15, -6, 15)
            painter.setPen(QPen(pen_color, 3.5))
            painter.drawLine(6, -8, 6, 8)
            painter.setPen(pen)
            painter.drawText(-18, -10, "+")

        elif t == "multimeter":
            painter.drawLine(-40, 0, -22, 0)
            painter.drawLine(22, 0, 40, 0)
            painter.setBrush(QBrush(QColor("#E3F2FD")))
            painter.drawRoundedRect(-22, -16, 44, 32, 4, 4)
            font = QFont("Sans", 10, QFont.Bold)
            painter.setFont(font)
            labels = {"V": "V", "A": "A", "R": "Ω"}
            label = labels.get(self.model.params["mode"], "V")
            painter.drawText(QRectF(-22, -16, 44, 32), Qt.AlignCenter, label)

        elif t == "ground":
            painter.drawLine(0, -20, 0, 0)
            painter.drawLine(-16, 0, 16, 0)
            painter.drawLine(-10, 5, 10, 5)
            painter.drawLine(-4, 10, 4, 10)

        # Отрисовка текста (всегда строго горизонтально)
        painter.save()
        painter.rotate(-self.rotation())

        painter.setFont(QFont("Sans", 8))
        painter.setPen(QColor("#333333"))

        angle = int(round(self.rotation())) % 360
        is_vertical = angle in (90, 270)

        if is_vertical:
            title_rect = QRectF(28, -14, 100, 14)
            sub_rect = QRectF(28, 2, 110, 16)
            align = Qt.AlignLeft | Qt.AlignVCenter
        else:
            if t == "potentiometer":
                title_y = 28
                sub_y = 32
            elif t == "ground":
                title_y = 22
                sub_y = 18
            else:
                title_y = -22
                sub_y = 18
            title_rect = QRectF(-50, title_y - 10, 100, 14)
            sub_rect = QRectF(-55, sub_y, 110, 16)
            align = Qt.AlignCenter

        painter.drawText(title_rect, align, self.model.name)

        sub = self._get_subtitle()
        if sub:
            painter.setPen(QColor("#B71C1C") if self.display_reading else QColor("#1565C0"))
            painter.drawText(sub_rect, align, sub)

        painter.restore()
