import sys
import math

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QFontDatabase,
    QPainter,
    QPainterPath,
    QPen,
    QPolygonF,
    QKeySequence,
    QShortcut,
)
from PySide6.QtWidgets import (
    QApplication,
    QGraphicsItem,
    QGraphicsObject,
    QGraphicsPathItem,
    QGraphicsScene,
    QGraphicsView,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMainWindow,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


NODE_WIDTH = 230
NODE_HEIGHT = 140
PORT_RADIUS = 7

# A Node
class StoryNode(QGraphicsObject):
    def __init__(self, title, text, node_type="Dialogue"):
        super().__init__()
        self.title = title
        self.text = text
        self.node_type = node_type
        self.edges = []
        self.setFlags(
            QGraphicsItem.ItemIsMovable
            | QGraphicsItem.ItemIsSelectable
            | QGraphicsItem.ItemSendsGeometryChanges
        )
        self.setZValue(1)

    def boundingRect(self):
        return QRectF(-PORT_RADIUS, 0, NODE_WIDTH + PORT_RADIUS * 2, NODE_HEIGHT)

    def input_port(self):
        return self.mapToScene(0, NODE_HEIGHT / 2)

    def output_port(self):
        return self.mapToScene(NODE_WIDTH, NODE_HEIGHT / 2)

    def paint(self, painter, option, widget=None):
        colors = {
            "Start": QColor("#ffffff"),
            "Dialogue": QColor("#d8d8d8"),
            "Choice": QColor("#aaaaaa"),
        }
        color = colors.get(self.node_type, QColor("#d8d8d8"))
        outline = QColor("#ffffff") if self.isSelected() else QColor("#777777")

        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QPen(outline, 2 if self.isSelected() else 1))
        painter.setBrush(QColor("#080808"))
        painter.drawRoundedRect(QRectF(0, 0, NODE_WIDTH, NODE_HEIGHT), 10, 10)

        painter.setPen(Qt.NoPen)
        painter.setBrush(color)
        painter.drawRoundedRect(QRectF(0, 0, NODE_WIDTH, 36), 10, 10)
        painter.drawRect(QRectF(0, 22, NODE_WIDTH, 14))

        painter.setPen(QColor("#080808"))
        painter.drawText(
            QRectF(13, 0, NODE_WIDTH - 26, 36),
            Qt.AlignVCenter | Qt.AlignLeft,
            self.title,
        )
        painter.setPen(QColor("#555555"))
        painter.drawText(
            QRectF(13, 43, NODE_WIDTH - 26, 17),
            Qt.AlignVCenter | Qt.AlignLeft,
            self.node_type.upper(),
        )
        painter.setPen(QColor("#eeeeee"))
        painter.drawText(
            QRectF(13, 64, NODE_WIDTH - 26, 62),
            Qt.AlignTop | Qt.TextWordWrap,
            self.text,
        )

        painter.setPen(QPen(QColor("#080808"), 2))
        painter.setBrush(QColor("#aaaaaa"))
        painter.drawEllipse(QRectF(-PORT_RADIUS, NODE_HEIGHT / 2 - PORT_RADIUS, 14, 14))
        scene = self.scene()
        if isinstance(scene, StoryGraphScene) and scene.pending_source is self:
            painter.setBrush(QColor("#ffffff"))
        else:
            painter.setBrush(QColor("#aaaaaa"))
        painter.drawEllipse(
            QRectF(NODE_WIDTH - PORT_RADIUS, NODE_HEIGHT / 2 - PORT_RADIUS, 14, 14)
        )
        painter.setPen(QColor("#bbbbbb"))
        painter.drawText(QRectF(-20, NODE_HEIGHT / 2 + 12, 45, 16), "IN")
        painter.drawText(
            QRectF(NODE_WIDTH - 20, NODE_HEIGHT / 2 + 12, 45, 16), "OUT"
        )

    def mousePressEvent(self, event):
        local_pos = event.pos()
        if abs(local_pos.x()) <= PORT_RADIUS + 5 and abs(
            local_pos.y() - NODE_HEIGHT / 2
        ) <= PORT_RADIUS + 5:
            scene = self.scene()
            if isinstance(scene, StoryGraphScene):
                scene.handle_input_click(self)
            event.accept()
            return

        if abs(local_pos.x() - NODE_WIDTH) <= PORT_RADIUS + 5 and abs(
            local_pos.y() - NODE_HEIGHT / 2
        ) <= PORT_RADIUS + 5:
            scene = self.scene()
            if isinstance(scene, StoryGraphScene):
                scene.handle_output_click(self)
            event.accept()
            return

        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event):
        title, accepted = QInputDialog.getText(
            None, "Edit story node", "Node title:", text=self.title
        )
        if accepted and title.strip():
            self.title = title.strip()
        text, accepted = QInputDialog.getMultiLineText(
            None, "Edit story node", "Dialogue or choice text:", self.text
        )
        if accepted:
            self.text = text.strip()
        self.update()
        event.accept()

    def itemChange(self, change, value):
        if change == QGraphicsItem.ItemPositionHasChanged:
            for edge in self.edges:
                edge.update_path()
        return super().itemChange(change, value)

# the link between Nodes
class StoryConnection(QGraphicsPathItem):
    def __init__(self, source, target):
        super().__init__()
        self.source = source
        self.target = target
        self.setZValue(0)
        self.setPen(QPen(QColor("#aaaaaa"), 2.5, Qt.SolidLine, Qt.RoundCap))
        self.setFlag(QGraphicsItem.ItemIsSelectable, True)
        self.setAcceptedMouseButtons(Qt.LeftButton)
        source.edges.append(self)
        target.edges.append(self)
        self.update_path()

    def update_path(self):
        start = self.source.output_port()
        end = self.target.input_port()
        bend = max(55, abs(end.x() - start.x()) * 0.45)

        path = QPainterPath(start)
        path.cubicTo(
            start.x() + bend,
            start.y(),
            end.x() - bend,
            end.y(),
            end.x(),
            end.y(),
        )
        self.setPath(path)

    def paint(self, painter, option, widget=None):
        pen = QPen(
            QColor("#ffffff") if self.isSelected() else QColor("#aaaaaa"),
            3 if self.isSelected() else 2.5,
            Qt.SolidLine,
            Qt.RoundCap,
        )
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        painter.drawPath(self.path())

        end = self.target.input_port()
        painter.setPen(Qt.NoPen)
        painter.setBrush(pen.color())
        painter.drawPolygon(
            QPolygonF(
                [
                    end,
                    end + QPointF(10, -5),
                    end + QPointF(10, 5),
                ]
            )
        )

# Editor itself / contents + logic
class StoryGraphScene(QGraphicsScene):
    connectionMessage = Signal(str)

    def __init__(self):
        super().__init__()
        self.setSceneRect(-1600, -1200, 3200, 2400)
        self.nodes = []
        self.connections = []
        self.pending_source = None

    def drawBackground(self, painter, rect):
        painter.fillRect(rect, QColor("#000000"))
        grid_size = 24
        left = math.floor(rect.left() / grid_size) * grid_size
        top = math.floor(rect.top() / grid_size) * grid_size
        lines = []
        x = left
        while x < rect.right():
            lines.append((x, rect.top(), x, rect.bottom()))
            x += grid_size
        y = top
        while y < rect.bottom():
            lines.append((rect.left(), y, rect.right(), y))
            y += grid_size
        painter.setPen(QPen(QColor("#1c1c1c"), 1))
        for line in lines:
            painter.drawLine(*line)

    def add_node(self, position, node_type="Dialogue"):
        defaults = {
            "Start": ("Start", "The story begins here."),
            "Choice": ("Choice", "Choose what happens next."),
            "Dialogue": ("Dialogue", "Double-click to write dialogue."),
        }
        title, text = defaults[node_type]
        node = StoryNode(title, text, node_type)
        self.addItem(node)
        node.setPos(position)
        self.nodes.append(node)
        return node

    def handle_output_click(self, node):
        if self.pending_source is node:
            self.pending_source = None
            self.connectionMessage.emit("Connection cancelled.")
        else:
            self.pending_source = node
            self.connectionMessage.emit(
                "Output selected — click another node's IN port to connect."
            )
        self.update()

    def handle_input_click(self, target):
        source = self.pending_source
        if source is None:
            self.connectionMessage.emit("Select a node's OUT port first.")
            return
        if source is target:
            self.connectionMessage.emit("A node cannot connect to itself.")
            return
        if any(
            edge.source is source and edge.target is target
            for edge in self.connections
        ):
            self.connectionMessage.emit("Those nodes are already connected.")
            self.pending_source = None
            return

        edge = StoryConnection(source, target)
        self.addItem(edge)
        self.connections.append(edge)
        self.pending_source = None
        self.connectionMessage.emit("Nodes connected.")

    def delete_selected(self):
        for item in self.selectedItems():
            if isinstance(item, StoryNode):
                for edge in list(item.edges):
                    self.remove_connection(edge)
                self.removeItem(item)
                self.nodes.remove(item)
            elif isinstance(item, StoryConnection):
                self.remove_connection(item)

    def remove_connection(self, edge):
        if edge in self.connections:
            self.connections.remove(edge)
        if edge in edge.source.edges:
            edge.source.edges.remove(edge)
        if edge in edge.target.edges:
            edge.target.edges.remove(edge)
        self.removeItem(edge)

# displays the editor and scroll / zoom / resize
class StoryGraphView(QGraphicsView):
    def __init__(self, scene):
        super().__init__(scene)
        self.setRenderHint(QPainter.Antialiasing)
        self.setRenderHint(QPainter.TextAntialiasing)
        self.setViewportUpdateMode(QGraphicsView.FullViewportUpdate)
        self.setDragMode(QGraphicsView.RubberBandDrag)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.AnchorUnderMouse)
        self.setBackgroundBrush(QColor("#000000"))

    def wheelEvent(self, event):
        factor = 1.15 if event.angleDelta().y() > 0 else 1 / 1.15
        self.scale(factor, factor)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Story Graph — Visual Novel Engine")
        self.resize(1100, 720)

        self.graph = StoryGraphScene()
        self.view = StoryGraphView(self.graph)
        self.setCentralWidget(self.build_layout())

        self.graph.connectionMessage.connect(self.statusBar().showMessage)
        self.statusBar().showMessage(
            "Drag nodes to arrange • Connect OUT to IN • Double-click a node to edit"
        )
        delete_shortcut = QShortcut(QKeySequence.Delete, self)
        delete_shortcut.activated.connect(self.graph.delete_selected)
        backspace_shortcut = QShortcut(QKeySequence.Backspace, self)
        backspace_shortcut.activated.connect(self.graph.delete_selected)

        self.graph.add_node(QPointF(0, 0), "Start")
        self.view.centerOn(0, 0)

    def build_layout(self):
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        toolbar = QWidget()
        toolbar.setObjectName("toolbar")
        toolbar_layout = QHBoxLayout(toolbar)
        toolbar_layout.setContentsMargins(16, 10, 16, 10)
        toolbar_layout.setSpacing(8)
        

        for label, node_type in (
            ("+ Dialogue", "Dialogue"),
            ("+ Choice", "Choice"),
        ):
            button = QPushButton(label)
            button.clicked.connect(
                lambda checked=False, kind=node_type: self.add_node(kind)
            )
            toolbar_layout.addWidget(button)

        toolbar_layout.addStretch()
        delete_button = QPushButton("Delete selected")
        delete_button.clicked.connect(self.graph.delete_selected)
        toolbar_layout.addWidget(delete_button)

        layout.addWidget(toolbar)
        layout.addWidget(self.view)
        return container

    def add_node(self, node_type):
        center = self.view.mapToScene(self.view.viewport().rect().center())
        offset = len(self.graph.nodes) * 28
        self.graph.add_node(center + QPointF(offset, offset), node_type)


def main():
    app = QApplication(sys.argv)
    app.setFont(QFontDatabase.systemFont(QFontDatabase.FixedFont))
    app.setStyleSheet(
        """
        QWidget {
            background: #111111;
            color: #f0f0f0;
            font-size: 13px;
        }
        QWidget#toolbar {
            background: #111111;
            border-bottom: 1px solid #444444;
        }
        QLabel#heading {
            color: #bbbbbb;
            font-size: 11px;
            font-weight: bold;
            letter-spacing: 1px;
        }
        QPushButton {
            background: #222222;
            border: 1px solid #666666;
            border-radius: 5px;
            padding: 7px 12px;
        }
        QPushButton:hover {
            background: #444444;
        }
        QStatusBar {
            background: #111111;
            color: #cccccc;
            border-top: 1px solid #444444;
        }
        """
    )
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
