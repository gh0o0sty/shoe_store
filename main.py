import os
os.environ['QT_QPA_PLATFORM_PLUGIN_PATH'] = r'.venv\Lib\site-packages\PyQt5\Qt5\plugins'

# pylint: disable=wrong-import-position
from PyQt5.QtWidgets import QApplication
from controller import AppController


if __name__ == "__main__":
    app = QApplication([])
    controller = AppController()
    controller.start()
    app.exec()

