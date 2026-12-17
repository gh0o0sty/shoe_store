from PyQt5.QtWidgets import QWidget, QMessageBox, QPushButton
from PyQt5.QtGui import QPixmap
from PyQt5.QtCore import Qt
from ui_product_view_window import Ui_ProductViewWindow
from ui_cart_window import Ui_CartWindow


class ProductViewWindow(QWidget):
    def __init__(self, controller):
        super().__init__()
        self.ui = Ui_ProductViewWindow()
        self.ui.setupUi(self)
        self.controller = controller
        self.product = None
        self.stock_items = []

        self.ui.addToCartButton.clicked.connect(self.handle_add_to_cart)
        self.ui.backButton.clicked.connect(lambda: self.controller.go_back(self))

        # Кнопка отказа от заказа перед кнопкой «Назад»
        self.cancel_order_button = QPushButton("Отказаться от заказа", self)
        self.cancel_order_button.setStyleSheet("background-color: #70B2AF;")
        self.ui.verticalLayout.insertWidget(
            self.ui.verticalLayout.indexOf(self.ui.backButton),
            self.cancel_order_button
        )
        self.cancel_order_button.clicked.connect(self.handle_cancel_order)

    def get_cart_qty_for_stock(self, stock_item_id):
        for item in self.controller.cart:
            if item["stock_item_id"] == stock_item_id:
                return item["quantity"]
        return 0

    def set_product(self, product):
        self.product = product
        self.ui.qtyEdit.clear()

        pixmap = QPixmap(f"Images/{product['image_path']}")
        if pixmap.isNull():
            pixmap = QPixmap("picture.png")

        self.ui.productImageLabel.setPixmap(
            pixmap.scaled(360, 180, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        )

        self.stock_items = self.controller.get_product_sizes(product["product_id"])
        self.refresh_stock_display()

    def refresh_stock_display(self):
        all_sizes = []
        available_sizes = []
        self.ui.sizeComboBox.clear()

        for item in self.stock_items:
            size_str = str(item["size_value"])
            all_sizes.append(size_str)

            in_cart = self.get_cart_qty_for_stock(item["stock_item_id"])
            remaining_qty = max(0, item["quantity"] - in_cart)

            if remaining_qty > 0:
                available_sizes.append(f"{size_str} (остаток: {remaining_qty})")
                self.ui.sizeComboBox.addItem(
                    f"Размер {size_str} (доступно: {remaining_qty} шт.)",
                    item
                )

        size_range_text = ", ".join(all_sizes) if all_sizes else "нет данных"
        avail_text = ", ".join(available_sizes) if available_sizes else "нет в наличии"
        base_price = float(self.product["price"])
        final_price = self.controller.get_final_price(self.product)
        if final_price < base_price:
            price_text = f"<s>{base_price} руб.</s> {final_price} руб."
        else:
            price_text = f"{final_price} руб."

        self.ui.infoLabel.setText(
            f"{self.product['manufacturer_name']} | {self.product['product_name']}<br>"
            f"Категория: {self.product['category_name']}<br>"
            f"Цена со скидкой: {price_text}<br>"
            f"Состав: {self.product['composition']}<br>"
            f"Описание: {self.product['description']}<br>"
            f"Размерный ряд: {size_range_text}<br>"
            f"Доступные размеры: {avail_text}"
        )

        # Покупка доступна только авторизованному пользователю и при наличии остатков
        is_auth = self.controller.current_user is not None
        has_stock = self.ui.sizeComboBox.count() > 0

        self.ui.sizeComboBox.setEnabled(is_auth and has_stock)
        self.ui.qtyEdit.setEnabled(is_auth and has_stock)
        self.ui.addToCartButton.setVisible(is_auth)
        self.cancel_order_button.setVisible(is_auth)

        self.adjustSize()

    def handle_add_to_cart(self):
        if self.ui.sizeComboBox.count() == 0:
            QMessageBox.warning(self, "Нет в наличии", "Для данной модели нет доступных размеров.")
            return

        qty_text = self.ui.qtyEdit.text().strip()
        if not qty_text.isdigit() or int(qty_text) <= 0:
            QMessageBox.warning(
                self,
                "Ошибка ввода",
                "Введите корректное количество пар (целое число больше 0)."
            )
            return

        selected_stock = self.ui.sizeComboBox.currentData()
        success, msg = self.controller.add_to_cart(self.product, selected_stock, int(qty_text))

        if success:
            QMessageBox.information(self, "Добавлено в заказ", msg)
            self.ui.qtyEdit.clear()
            self.refresh_stock_display()
        else:
            QMessageBox.warning(self, "Недостаточно товара", msg)

    def handle_cancel_order(self):
        if not self.controller.cart:
            self.controller.go_back(self)
            return

        reply = QMessageBox.question(
            self,
            "Отказ от заказа",
            "Отказаться от заказа? Все выбранные позиции будут удалены из корзины.",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self.controller.cart.clear()
            QMessageBox.information(self, "Заказ отменён", "Корзина очищена.")
            self.controller.go_back(self)


class CartWindow(QWidget):
    def __init__(self, controller):
        super().__init__()
        self.ui = Ui_CartWindow()
        self.ui.setupUi(self)
        self.controller = controller

        self.ui.confirmOrderButton.clicked.connect(self.handle_confirm)
        self.ui.cancelOrderButton.clicked.connect(self.handle_cancel)
        self.ui.backButton.clicked.connect(lambda: self.controller.go_back(self))

    def refresh_cart(self):
        self.ui.cartListWidget.clear()
        total_sum = 0.0

        for item in self.controller.cart:
            line_sum = item["price"] * item["quantity"]
            total_sum += line_sum
            self.ui.cartListWidget.addItem(
                f"{item['manufacturer_name']} | {item['product_name']} | "
                f"Размер: {item['size_value']} | {item['quantity']} шт. x "
                f"{item['price']} руб. = {round(line_sum, 2)} руб."
            )

        self.ui.cartTitleLabel.setText(f"Корзина (итого к оплате: {round(total_sum, 2)} руб.)")

    def handle_cancel(self):
        if not self.controller.cart:
            self.controller.go_back(self)
            return

        reply = QMessageBox.question(
            self,
            "Отказ от заказа",
            "Отказаться от заказа? Все выбранные позиции будут удалены из корзины.",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self.controller.cart.clear()
            self.refresh_cart()
            QMessageBox.information(self, "Заказ отменён", "Корзина очищена.")
            self.controller.go_back(self)

    def handle_confirm(self):
        if not self.controller.cart:
            QMessageBox.warning(
                self, "Пустой заказ", "Добавьте хотя бы одну позицию перед подтверждением."
            )
            return

        reply = QMessageBox.question(
            self,
            "Подтверждение заказа",
            "Оформить заказ? После подтверждения остатки на складе будут обновлены.",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            success, msg = self.controller.confirm_order()
            if success:
                QMessageBox.information(self, "Заказ оформлен", msg)
                self.controller.go_back(self)
            else:
                QMessageBox.critical(self, "Ошибка оформления", msg)

