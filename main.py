from PySide6.QtCore import *
from PySide6.QtWidgets import *
import sys


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        container = QWidget()
        layout = QVBoxLayout(container)
        button = QPushButton("Open")
        layout.addWidget(button)

        button.clicked.connect(self.open_engine)

        self.setCentralWidget(container)


    def open_engine(self):
        self.proc = QProcess(self) 
        self.proc.start(sys.executable, ["editor/main.py"])

main = QApplication()
window = MainWindow()
window.show()

main.exec()



