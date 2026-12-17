from PyQt5.QtWidgets import QMainWindow, QWidget, QVBoxLayout
from PyQt5.QtGui import QPixmap
from PyQt5.QtCore import Qt
from ui_main_window import Ui_MainWindow
from ui_product_card import Ui_ProductCard

MANY_STOCK_THRESHOLD = 5
LOW_STOCK_LIMIT = 3
LOW_STOCK_BG_COLOR = "#ff8080"


class ProductCardWidget(QWidget):
    def __init__(self, product, controller, parent_window):
        super().__init__()
        self.ui = Ui_ProductCard()
        self.ui.setupUi(self)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.product = product
        self.controller = controller
        self.parent_window = parent_window

        self.ui.titleLabel.setText(f"{product['manufacturer_name']} | {product['product_name']}")
        self.ui.categoryLabel.setText(f"Категория: {product['category_name']}")
        self.ui.compositionLabel.setText(f"Состав: {product['composition']}")

        total_qty = product["quantity"]
        self.ui.quantityLabel.setText(
            "Количество: много" if total_qty > MANY_STOCK_THRESHOLD else "Количество: мало"
        )

        if total_qty <= LOW_STOCK_LIMIT:
            self.setStyleSheet(self.styleSheet() + f"background-color: {LOW_STOCK_BG_COLOR};")

        base_price = float(product["price"])
        final_price = self.controller.get_final_price(product)
        if final_price < base_price:
            self.ui.priceLabel.setText(f"<s>{base_price} руб.</s><br>{final_price} руб.")
        else:
            self.ui.priceLabel.setText(f"{final_price} руб.")

        pixmap = QPixmap(f"Images/{product['image_path']}")
        if pixmap.isNull():
            pixmap = QPixmap("picture.png")
        self.ui.imageLabel.setPixmap(pixmap)

    # pylint: disable=invalid-name,unused-argument
    def mousePressEvent(self, event):
        self.controller.open_product_view(self.product, self.parent_window)


class MainWindow(QMainWindow):
    def __init__(self, controller):
        super().__init__()
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)
        self.controller = controller

        self.ui.authButton.clicked.connect(self.controller.handle_auth_click)
        self.ui.orderButton.clicked.connect(lambda: self.controller.open_cart(self))
        self.ui.ordersListButton.clicked.connect(lambda: self.controller.open_orders(self))

        # заполнение категорий
        self.ui.categoryComboBox.clear()
        self.ui.categoryComboBox.addItems(self.controller.get_categories())

        self.ui.searchEdit.textEdited.connect(self.apply_filters)
        self.ui.categoryComboBox.currentIndexChanged.connect(self.apply_filters)
        self.ui.sortComboBox.currentIndexChanged.connect(self.apply_filters)

        # Контейнер для карточек
        self.scroll_content = QWidget()
        self.cards_layout = QVBoxLayout(self.scroll_content)
        self.cards_layout.setAlignment(Qt.AlignTop)
        self.ui.catalogScrollArea.setWidget(self.scroll_content)

        self.render_products(self.controller.products)

    def apply_filters(self):
        filtered = self.controller.get_filtered_products(
            self.ui.searchEdit.text(),
            self.ui.categoryComboBox.currentText(),
            self.ui.sortComboBox.currentText()
        )
        self.render_products(filtered)

    def render_products(self, products_list):
        while self.cards_layout.count():
            item = self.cards_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        for product in products_list:
            self.cards_layout.addWidget(ProductCardWidget(product, self.controller, self))

    def update_access(self):
        self.ui.searchEdit.clear()
        self.ui.categoryComboBox.setCurrentIndex(0)
        self.ui.sortComboBox.setCurrentIndex(0)
        self.render_products(self.controller.products)

        user = self.controller.current_user
        is_auth = user is not None

        # Поиск, фильтры и оформление заказа
        controls = (
            self.ui.searchEdit,
            self.ui.categoryComboBox,
            self.ui.sortComboBox,
            self.ui.orderButton,
        )
        for widget in controls:
            widget.setVisible(is_auth)

        # Просмотр списка заказов
        is_staff = is_auth and user["role_name"] in ("Менеджер", "Администратор")
        self.ui.ordersListButton.setVisible(is_staff)

        if is_auth:
            self.ui.userLabel.setText(f"{user['full_name']} ({user['role_name']})")
            self.ui.authButton.setText("Выйти")
        else:
            self.ui.userLabel.setText("Гость")
            self.ui.authButton.setText("Войти")

