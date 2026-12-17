from PyQt5.QtWidgets import QWidget, QMessageBox
from ui_login_window import Ui_LoginWindow


class LoginWindow(QWidget):
    def __init__(self, controller):
        super().__init__()
        self.ui = Ui_LoginWindow()
        self.ui.setupUi(self)
        self.controller = controller
        self.ui.loginButton.clicked.connect(self.check_login)

    def check_login(self):
        entered_login = self.ui.loginEdit.text().strip()
        success, error_msg = self.controller.login(entered_login)

        if success:
            self.ui.loginEdit.clear()
            self.close()
        else:
            QMessageBox.warning(self, "Ошибка авторизации", error_msg)
