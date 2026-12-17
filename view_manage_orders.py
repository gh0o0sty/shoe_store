from PyQt5.QtWidgets import QWidget, QMessageBox, QListWidgetItem
from PyQt5.QtCore import Qt, QDate

from ui_orders_window import Ui_OrdersWindow
from ui_order_details_window import Ui_OrderDetailsWindow
from ui_select_product_window import Ui_SelectProductWindow


class OrdersWindow(QWidget):
    def __init__(self, controller):
        super().__init__()
        self.ui = Ui_OrdersWindow()
        self.ui.setupUi(self)
        self.controller = controller

        self.ui.openDetailsButton.clicked.connect(self.handle_open_details)
        self.ui.addOrderButton.clicked.connect(lambda: self.controller.start_manager_order(self))
        self.ui.deleteOrderButton.clicked.connect(self.handle_delete_order)
        self.ui.backButton.clicked.connect(lambda: self.controller.go_back(self))

    def refresh_orders(self):
        self.ui.ordersListWidget.clear()
        for order in self.controller.load_orders_list():
            text = (
                f"Заказ №{order['order_id']} | Дата: {order['order_date']} | "
                f"Клиент: {order['full_name']} | Сумма: {order['total_sum']} руб."
            )
            item = QListWidgetItem(text)
            item.setData(Qt.UserRole, order)
            self.ui.ordersListWidget.addItem(item)

    def get_selected_order(self):
        current_item = self.ui.ordersListWidget.currentItem()
        if current_item is None:
            QMessageBox.warning(self, "Выбор заказа", "Выберите заказ из списка.")
            return None
        return current_item.data(Qt.UserRole)

    def handle_open_details(self):
        order = self.get_selected_order()
        if order:
            self.controller.open_order_details(order, self)

    def handle_delete_order(self):
        order = self.get_selected_order()
        if not order:
            return

        reply = QMessageBox.question(
            self,
            "Удаление заказа",
            f"Удалить заказ №{order['order_id']} от {order['order_date']}? "
            "Остатки будут возвращены на склад.",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            success, msg = self.controller.remove_order(order["order_id"])
            QMessageBox.information(self, "Удаление заказа", msg)
            if success:
                self.refresh_orders()


class OrderDetailsWindow(QWidget):
    def __init__(self, controller):
        super().__init__()
        self.ui = Ui_OrderDetailsWindow()
        self.ui.setupUi(self)
        self.controller = controller
        self.current_order = None

        self.ui.saveDateButton.clicked.connect(self.handle_save_date)
        self.ui.deleteItemButton.clicked.connect(self.handle_delete_item)
        self.ui.backButton.clicked.connect(lambda: self.controller.go_back(self))

    def set_order(self, order):
        self.current_order = order
        self.ui.orderHeaderLabel.setText(
            f"Заказ №{order['order_id']} от {order['order_date']} | Клиент: {order['full_name']}"
        )

        parsed_date = QDate.fromString(str(order["order_date"]), "yyyy-MM-dd")
        if parsed_date.isValid():
            self.ui.orderDateEdit.setDate(parsed_date)

        # Редактирование доступно только Администратору
        user = self.controller.current_user
        is_admin = bool(user and user["role_name"] == "Администратор")
        self.ui.dateRowWidget.setVisible(is_admin)
        self.ui.deleteItemButton.setVisible(is_admin)

        self.refresh_items()

    def refresh_items(self):
        self.ui.orderItemsListWidget.clear()
        total_sum = 0.0

        for row in self.controller.load_order_items(self.current_order["order_id"]):
            line_sum = float(row["unit_price"]) * int(row["quantity"])
            total_sum += line_sum
            text = (
                f"{row['manufacturer_name']} | {row['product_name']} | "
                f"Размер: {row['size_value']} | Кол-во: {row['quantity']} шт. | "
                f"Цена: {row['unit_price']} руб. | Сумма: {round(line_sum, 2)} руб."
            )
            item = QListWidgetItem(text)
            item.setData(Qt.UserRole, row)
            self.ui.orderItemsListWidget.addItem(item)

        self.ui.totalSumLabel.setText(f"Итоговая сумма по заказу: {round(total_sum, 2)} руб.")

    def handle_save_date(self):
        new_date = self.ui.orderDateEdit.date().toString("yyyy-MM-dd")
        success, msg = self.controller.change_order_date(self.current_order["order_id"], new_date)
        if success:
            self.current_order["order_date"] = new_date
            self.ui.orderHeaderLabel.setText(
                f"Заказ №{self.current_order['order_id']} от {new_date} | "
                f"Клиент: {self.current_order['full_name']}"
            )
            QMessageBox.information(self, "Дата обновлена", msg)

    def handle_delete_item(self):
        selected = self.ui.orderItemsListWidget.currentItem()
        if selected is None:
            QMessageBox.warning(self, "Выбор позиции", "Выберите товарную позицию для удаления.")
            return

        item_data = selected.data(Qt.UserRole)
        reply = QMessageBox.question(
            self,
            "Удаление позиции",
            f"Удалить «{item_data['product_name']}» (размер {item_data['size_value']}) из заказа?",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            success, msg = self.controller.remove_order_item(
                item_data["order_item_id"],
                item_data["stock_item_id"],
                item_data["quantity"]
            )
            QMessageBox.information(self, "Удаление позиции", msg)
            if success:
                self.refresh_items()


class SelectProductWindow(QWidget):
    def __init__(self, controller):
        super().__init__()
        self.ui = Ui_SelectProductWindow()
        self.ui.setupUi(self)
        self.controller = controller

        self.ui.searchProductEdit.textEdited.connect(self.filter_products)
        self.ui.chooseProductButton.clicked.connect(self.handle_choose_product)
        self.ui.backButton.clicked.connect(lambda: self.controller.go_back(self))

    def open_selection(self):
        self.ui.searchProductEdit.clear()
        self.filter_products()

    def filter_products(self):
        query = self.ui.searchProductEdit.text().strip().lower()
        self.ui.productsListWidget.clear()

        for product in self.controller.products:
            if query and query not in product["product_name"].lower():
                continue

            final_price = self.controller.get_final_price(product)
            text = (
                f"{product['manufacturer_name']} | {product['product_name']} | "
                f"Цена: {final_price} руб. | В наличии: {product['quantity']} шт."
            )
            item = QListWidgetItem(text)
            item.setData(Qt.UserRole, product)
            self.ui.productsListWidget.addItem(item)

    def handle_choose_product(self):
        current_item = self.ui.productsListWidget.currentItem()
        if current_item is None:
            QMessageBox.warning(self, "Выбор товара", "Выберите модель обуви из списка.")
            return

        product = current_item.data(Qt.UserRole)
        self.controller.open_product_view(product, self)

