from PySide6.QtCore import *
from PySide6.QtWidgets import *
from pathlib import Path
import sys


PROJECT_ROOT = Path(__file__).resolve().parent
PROJECTS_DIR = PROJECT_ROOT / "projects"


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Visual Novel Engine")
        self.resize(500, 400)

        container = QWidget()
        layout = QVBoxLayout(container)

        layout.addWidget(QLabel("Projects"))

        self.project_list = QListWidget()
        self.project_list.itemDoubleClicked.connect(self.open_selected_project)
        layout.addWidget(self.project_list)

        buttons = QHBoxLayout()
        self.open_button = QPushButton("Open selected")
        self.open_button.setEnabled(False)
        self.open_button.clicked.connect(self.open_selected_project)
        self.project_list.itemSelectionChanged.connect(
            lambda: self.open_button.setEnabled(bool(self.project_list.selectedItems()))
        )
        buttons.addWidget(self.open_button)

        refresh_button = QPushButton("Refresh")
        refresh_button.clicked.connect(self.scan_projects)
        buttons.addWidget(refresh_button)

        new_button = QPushButton("New project")
        new_button.clicked.connect(self.open_engine)
        buttons.addWidget(new_button)

        layout.addLayout(buttons)

        self.setCentralWidget(container)
        self.scan_projects()

    def open_engine(self, project_path=None):
        self.proc = QProcess(self)
        args = [str(PROJECT_ROOT / "editor" / "main.py")]
        if project_path:
            args.append(str(project_path))
        self.proc.setWorkingDirectory(str(PROJECT_ROOT))
        self.proc.setProcessChannelMode(QProcess.ProcessChannelMode.ForwardedChannels)
        self.proc.start(sys.executable, args)

    def scan_projects(self):
        self.project_list.clear()
        if PROJECTS_DIR.is_dir():
            for project_file in sorted(PROJECTS_DIR.glob("*.json")):
                item = QListWidgetItem(project_file.name)
                item.setData(Qt.ItemDataRole.UserRole, str(project_file))
                self.project_list.addItem(item)

        if self.project_list.count() == 0:
            self.project_list.addItem("No JSON projects found")
            self.project_list.item(0).setFlags(Qt.ItemFlag.NoItemFlags)

    def open_selected_project(self, item=None):
        if not isinstance(item, QListWidgetItem):
            selected = self.project_list.selectedItems()
            if not selected:
                return
            item = selected[0]

        project_path = item.data(Qt.ItemDataRole.UserRole)
        if project_path:
            self.open_engine(project_path)


def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()



