import sys
import math
import json
import subprocess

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
    QAbstractItemView,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)


NODE_WIDTH = 230
NODE_HEIGHT = 140
PORT_RADIUS = 7
PORT_LABEL_WIDTH = 42

# A Node
class StoryNode(QGraphicsObject):
    def __init__(self, title, text, node_type="Dialogue"):
        super().__init__()
        self.title = title
        self.text = text
        self.node_type = node_type
        self.edges = []
        self.id = None
        self.setFlags(
            QGraphicsItem.ItemIsMovable
            | QGraphicsItem.ItemIsSelectable
            | QGraphicsItem.ItemSendsGeometryChanges
        )
        self.setZValue(1)

    def boundingRect(self):
        return QRectF(
            -PORT_LABEL_WIDTH,
            0,
            NODE_WIDTH + PORT_LABEL_WIDTH * 2,
            self.node_height(),
        )

    def node_height(self):
        return NODE_HEIGHT

    def input_port_y(self):
        return self.node_height() / 2

    def output_port_count(self):
        return 1

    def output_port_y(self, index):
        return self.node_height() / 2

    def output_label(self, index):
        return "OUT"

    def input_port(self):
        return self.mapToScene(0, self.input_port_y())

    def output_port(self, index=0):
        return self.mapToScene(NODE_WIDTH, self.output_port_y(index))

    def paint_content(self, painter):
        painter.drawText(
            QRectF(13, 64, NODE_WIDTH - 26, self.node_height() - 72),
            Qt.AlignTop | Qt.TextWordWrap,
            self.text,
        )

    def paint(self, painter, option, widget=None):
        colors = {
            "Start": QColor("#ffffff"),
            "Dialogue": QColor("#d8d8d8"),
            "Choice": QColor("#aaaaaa"),
        }
        color = colors.get(self.node_type, QColor("#d8d8d8"))
        outline = QColor("#ffffff") if self.isSelected() else QColor("#777777")
        height = self.node_height()

        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QPen(outline, 2 if self.isSelected() else 1))
        painter.setBrush(QColor("#080808"))
        painter.drawRoundedRect(QRectF(0, 0, NODE_WIDTH, height), 10, 10)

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
        self.paint_content(painter)

        input_y = self.input_port_y()
        painter.setPen(QPen(QColor("#080808"), 2))
        painter.setBrush(QColor("#aaaaaa"))
        painter.drawEllipse(
            QRectF(-PORT_RADIUS, input_y - PORT_RADIUS, 14, 14)
        )
        painter.setPen(QColor("#bbbbbb"))
        painter.drawText(
            QRectF(-PORT_LABEL_WIDTH, input_y - 8, PORT_LABEL_WIDTH - 10, 16),
            Qt.AlignRight | Qt.AlignVCenter,
            "IN",
        )

        scene = self.scene()
        pending = scene.pending_source if isinstance(scene, StoryGraphScene) else None
        for index in range(self.output_port_count()):
            output_y = self.output_port_y(index)
            is_pending = (
                pending is not None
                and pending[0] is self
                and pending[1] == index
            )
            painter.setPen(QPen(QColor("#080808"), 2))
            painter.setBrush(
                QColor("#ffffff") if is_pending else QColor("#aaaaaa")
            )
            painter.drawEllipse(
                QRectF(
                    NODE_WIDTH - PORT_RADIUS,
                    output_y - PORT_RADIUS,
                    14,
                    14,
                )
            )
            label = self.output_label(index)
            if label:
                painter.setPen(QColor("#bbbbbb"))
                painter.drawText(
                    QRectF(
                        NODE_WIDTH + 10,
                        output_y - 8,
                        PORT_LABEL_WIDTH - 10,
                        16,
                    ),
                    Qt.AlignLeft | Qt.AlignVCenter,
                    label,
                )

    def mousePressEvent(self, event):
        local_pos = event.pos()
        if abs(local_pos.x()) <= PORT_RADIUS + 5 and abs(
            local_pos.y() - self.input_port_y()
        ) <= PORT_RADIUS + 5:
            scene = self.scene()
            if isinstance(scene, StoryGraphScene):
                scene.handle_input_click(self)
            event.accept()
            return

        if abs(local_pos.x() - NODE_WIDTH) <= PORT_RADIUS + 5:
            for index in range(self.output_port_count()):
                if abs(local_pos.y() - self.output_port_y(index)) <= PORT_RADIUS + 5:
                    scene = self.scene()
                    if isinstance(scene, StoryGraphScene):
                        scene.handle_output_click(self, index)
                    event.accept()
                    return

        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event):
        self.edit_dialog()
        event.accept()

    def edit_dialog(self):
        dialog = QDialog()
        dialog.setWindowTitle("Edit story node")
        form = QFormLayout(dialog)

        title_input = QLineEdit(self.title)
        text_input = QTextEdit()
        text_input.setPlainText(self.text)
        form.addRow("Node title:", title_input)
        form.addRow("Dialogue or choice text:", text_input)

        buttons = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        )
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)

        if dialog.exec() == QDialog.Accepted:
            title = title_input.text().strip()
            if title:
                self.title = title
            self.text = text_input.toPlainText().strip()
            self.update()

    def itemChange(self, change, value):
        if change == QGraphicsItem.ItemPositionHasChanged:
            for edge in self.edges:
                edge.update_path()
        return super().itemChange(change, value)



class StartNode(StoryNode):
    next_id = 0
    def __init__(self):
        super().__init__("Start", "The story begins here.", "Start")
        self.id = "Start" + "-" + str(StartNode.next_id)
        StartNode.next_id += 1

    


class DialogueNode(StoryNode):
    next_id = 0
    def __init__(self):
        super().__init__(
            "Dialogue", "Double-click to write dialogue.", "Dialogue"
        )
        self.id = "Dialogue" + "-" + str(DialogueNode.next_id)
        DialogueNode.next_id += 1


class ChoiceNode(StoryNode):
    CHOICE_TOP = 66
    CHOICE_ROW_HEIGHT = 32
    next_id = 0
    def __init__(self):
        super().__init__("Choice", "Choose what happens next.", "Choice")
        self.choices = ["Option 1", "Option 2"]
        self.id = "Choice" + "-" + str(ChoiceNode.next_id)
        ChoiceNode.next_id += 1

    def node_height(self):
        return (
            self.CHOICE_TOP
            + max(1, len(self.choices)) * self.CHOICE_ROW_HEIGHT
            + 8
        )

    def input_port_y(self):
        return self.node_height() / 2

    def output_port_count(self):
        return len(self.choices)

    def output_port_y(self, index):
        return (
            self.CHOICE_TOP
            + index * self.CHOICE_ROW_HEIGHT
            + self.CHOICE_ROW_HEIGHT / 2
        )

    def output_label(self, index):
        return ""

    def paint_content(self, painter):
        for index, choice in enumerate(self.choices):
            painter.drawText(
                QRectF(
                    13,
                    self.CHOICE_TOP + index * self.CHOICE_ROW_HEIGHT,
                    NODE_WIDTH - 40,
                    self.CHOICE_ROW_HEIGHT,
                ),
                Qt.AlignVCenter | Qt.TextWordWrap,
                choice,
            )

    def edit_dialog(self):
        dialog = QDialog()
        dialog.setWindowTitle("Edit choices")
        form = QFormLayout(dialog)

        title_input = QLineEdit(self.title)
        choices_list = QListWidget()
        choices_list.setEditTriggers(
            QAbstractItemView.DoubleClicked | QAbstractItemView.EditKeyPressed
        )
        for choice in self.choices:
            item = QListWidgetItem(choice)
            item.setFlags(item.flags() | Qt.ItemIsEditable)
            choices_list.addItem(item)

        add_button = QPushButton("Add choice")

        def add_choice():
            item = QListWidgetItem("New choice")
            item.setFlags(item.flags() | Qt.ItemIsEditable)
            choices_list.addItem(item)
            choices_list.setCurrentItem(item)
            choices_list.editItem(item)

        add_button.clicked.connect(add_choice)
        form.addRow("Node title:", title_input)
        form.addRow("Choices (double-click to edit):", choices_list)
        form.addRow(add_button)

        buttons = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        )
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)

        if dialog.exec() == QDialog.Accepted:
            title = title_input.text().strip()
            if title:
                self.title = title
            choices = []
            for index in range(choices_list.count()):
                choice = choices_list.item(index).text().strip()
                choices.append(choice or f"Option {index + 1}")
            self.prepareGeometryChange()
            self.choices = choices or ["Option 1"]
            self.update()
            for edge in self.edges:
                edge.update_path()


# the link between Nodes
class StoryConnection(QGraphicsPathItem):
    def __init__(self, source, target, source_port_index=0):
        super().__init__()
        self.source = source
        self.target = target
        self.source_port_index = source_port_index
        self.setZValue(0)
        self.setPen(QPen(QColor("#aaaaaa"), 2.5, Qt.SolidLine, Qt.RoundCap))
        self.setFlag(QGraphicsItem.ItemIsSelectable, True)
        self.setAcceptedMouseButtons(Qt.LeftButton)
        source.edges.append(self)
        target.edges.append(self)
        self.update_path()

    def update_path(self):
        start = self.source.output_port(self.source_port_index)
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
        node_classes = {
            "Start": StartNode,
            "Dialogue": DialogueNode,
            "Choice": ChoiceNode,
        }
        node = node_classes[node_type]()
        self.addItem(node)
        node.setPos(position)
        self.nodes.append(node)
        return node

    def handle_output_click(self, node, port_index=0):
        previous = self.pending_source
        if (
            previous is not None
            and previous[0] is node
            and previous[1] == port_index
        ):
            self.pending_source = None
            self.connectionMessage.emit("Connection cancelled.")
        else:
            self.pending_source = (node, port_index)
            self.connectionMessage.emit(
                f"Output {port_index + 1} selected — click another node's IN port."
            )
        if previous is not None:
            previous[0].update()
        node.update()
        self.update()

    def handle_input_click(self, target):
        pending = self.pending_source
        if pending is None:
            self.connectionMessage.emit("Select a node's OUT port first.")
            return
        source, source_port_index = pending
        if source is target:
            self.connectionMessage.emit("A node cannot connect to itself.")
            return
        if any(
            edge.source is source
            and edge.source_port_index == source_port_index
            and edge.target is target
            for edge in self.connections
        ):
            self.connectionMessage.emit("Those nodes are already connected.")
            self.pending_source = None
            source.update()
            return

        edge = StoryConnection(source, target, source_port_index)
        self.addItem(edge)
        self.connections.append(edge)
        self.pending_source = None
        source.update()
        self.connectionMessage.emit("Nodes connected.")

    def delete_selected(self):
        for item in self.selectedItems():
            if isinstance(item, StoryNode):
                if isinstance(item, StartNode):
                    continue
                if (
                    self.pending_source is not None
                    and self.pending_source[0] is item
                ):
                    self.pending_source = None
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
    def __init__(self, project_path=None):
        
        super().__init__()
        self.setWindowTitle("Story Graph — Visual Novel Engine")
        self.resize(1100, 720)

        self.graph = StoryGraphScene()
        self.view = StoryGraphView(self.graph)
        self.setCentralWidget(self.build_layout())

        self.graph.connectionMessage.connect(self.statusBar().showMessage)
        self.statusBar().showMessage(
            "Drag nodes • Connect OUT to IN • Double-click to edit; add/edit choices in Choice nodes"
        )
        delete_shortcut = QShortcut(QKeySequence.Delete, self)
        delete_shortcut.activated.connect(self.graph.delete_selected)
        backspace_shortcut = QShortcut(QKeySequence.Backspace, self)
        backspace_shortcut.activated.connect(self.graph.delete_selected)

        if not project_path:
            self.graph.add_node(QPointF(0, 0), "Start")
        self.view.centerOn(0, 0)

        if project_path:
            self.load_nodes_from_save(project_path)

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

        save = QPushButton("Save")
        toolbar_layout.addWidget(save)
        save.clicked.connect(self.save)

        run = QPushButton("Run")
        toolbar_layout.addWidget(run)
        run.clicked.connect(self.run)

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

    def save(self):
        res = {
            "nodes": [],
            "connections": []
        }
        nodes = self.graph.nodes
       
        c_choice = 0
        c_start = 0
        c_dialogue = 0
        for i in range(len(nodes)):
            node: StoryNode = nodes[i]
            
      
            choices = []
            _id = node.id
            if isinstance(node, ChoiceNode):
                choices = node.choices
            # if isinstance(node, StartNode):
            #     _id = node.node_type + "-" + str(c_start)
            #     c_start +=1
            # if isinstance(node, DialogueNode):
            #     _id = node.node_type + "-" + str(c_dialogue)
            #     c_dialogue += 1

            position = node.scenePos()

            pos = {
                "x": position.x(),
                "y": position.y()
            }
            
            data = self.get_dict_repr(_id, node.node_type, node.title, pos, node.text, choices)
            res["nodes"].append(data)

        connections = self.graph.connections
        for i in range(len(connections)):
            connection: StoryConnection = connections[i]
            source_id = connection.source.id
            target_id = connection.target.id
            data = self.get_dict_repr_connect(source_id, connection.source_port_index, target_id)
            res["connections"].append(data)

        with open("projects/data.json", "w", encoding="utf-8") as file:
            json.dump(res, file, indent=4)
            
            # self.title = title
            # self.text = text
            # self.node_type = node_type
            # self.edges = []

    def run(self):
        subprocess.run([sys.executable, "renderer/main.py"], check=True, capture_output=True, text=True)
            




    def get_dict_repr(self, id, type, title, position, text, choices):
        data = {
            "id": id,
            "type": type,
            "title": title,
            "position": position,
            "text": text,
            "choices": choices
        }
        return data

    def get_dict_repr_connect(self, source_node, source_port_index, target_node):
        data = {
            "source_node": source_node,
            "source_port_index": source_port_index,
            "target_node": target_node
        }
        return data
    
    def read_json_to_dict(self, file_path: str) -> dict:
        with open(file_path, "r", encoding="utf-8") as file:
            return json.load(file)

    def load_nodes_from_save(self, file_path):
        store_id_to_ref = {}
        d = self.read_json_to_dict(file_path)
        nodes = d["nodes"]
        for node in nodes:
            pos = node["position"]
            x: StoryNode = self.graph.add_node(QPointF(pos["x"], pos["y"]), node["type"])
            x.id = node["id"]
            x.title = node["title"]
            x.text = node["text"]
            if isinstance(x, ChoiceNode):
                x.choices = node["choices"]
                print(x.choices)
            store_id_to_ref[node["id"]] = x

        connections = d["connections"]
        for connection in connections:
            source = store_id_to_ref[connection["source_node"]]
            target = store_id_to_ref[connection["target_node"]]
            source_port_index = connection["source_port_index"]
            edge = StoryConnection(source, target, source_port_index)
            self.graph.addItem(edge)
            self.graph.connections.append(edge)
        store_id_to_ref = None
        d = None
        nodes = None
        connections = None



def main():
    project_path = None
    if len(sys.argv) > 1:
        project_path = sys.argv[1]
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
    window = MainWindow(project_path)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
