from func_discount import calculate_discount_price
from func_search import get_categories_list, filter_and_sort_products
from database import (
    get_user_by_login,
    get_all_products,
    get_stock_by_product,
    create_order,
    get_all_orders,
    get_order_items,
    update_order_date,
    delete_order_item,
    delete_order,
)
from view_login import LoginWindow
from view_order import ProductViewWindow, CartWindow
from view_manage_orders import OrdersWindow, OrderDetailsWindow, SelectProductWindow
from view_main_product import MainWindow


class AppController:  # pylint: disable=too-many-instance-attributes,too-many-public-methods
    def __init__(self):
        self.window_history = []
        self.current_user = None
        self.cart = []
        self.calc_date = "2026-05-15"

        try:
            self.products = get_all_products()
        except Exception:  # pylint: disable=broad-exception-caught
            self.products = []

        self.login_window = LoginWindow(self)
        self.main_window = MainWindow(self)
        self.product_view_window = ProductViewWindow(self)
        self.cart_window = CartWindow(self)
        self.orders_window = OrdersWindow(self)
        self.order_details_window = OrderDetailsWindow(self)
        self.select_product_window = SelectProductWindow(self)

    def start(self):
        self.main_window.update_access()
        self.main_window.show()

    # навигация между окнами
    def switch_window(self, from_window, to_window):
        self.window_history.append(from_window)
        from_window.hide()
        to_window.show()

    def open_product_view(self, product, from_window):
        self.product_view_window.set_product(product)
        self.switch_window(from_window, self.product_view_window)

    def open_cart(self, from_window):
        self.cart_window.refresh_cart()
        self.switch_window(from_window, self.cart_window)

    def open_orders(self, from_window):
        self.orders_window.refresh_orders()
        self.switch_window(from_window, self.orders_window)

    def open_order_details(self, order, from_window):
        self.order_details_window.set_order(order)
        self.switch_window(from_window, self.order_details_window)

    def start_manager_order(self, from_window):
        self.select_product_window.open_selection()
        self.switch_window(from_window, self.select_product_window)

    def go_back(self, current_window):
        current_window.hide()
        if not self.window_history:
            self.main_window.show()
            return

        prev = self.window_history.pop()
        if prev is self.orders_window:
            self.orders_window.refresh_orders()
        elif prev is self.select_product_window:
            self.select_product_window.filter_products()
        prev.show()

    # каталог и авторизация
    def reload_catalog(self):
        self.products = get_all_products()
        self.main_window.apply_filters()

    def get_final_price(self, product):
        return calculate_discount_price(product, self.calc_date)

    def get_categories(self):
        return get_categories_list(self.products)

    def get_filtered_products(self, search_text, selected_category, sort_mode):
        return filter_and_sort_products(
            self.products, search_text, selected_category, sort_mode, self.get_final_price
        )

    def login(self, entered_login):
        if not entered_login:
            return False, "Введите логин пользователя!"
        try:
            user = get_user_by_login(entered_login)
        except Exception as exc:  # pylint: disable=broad-exception-caught
            return False, f"Ошибка подключения к БД: {exc}"

        if not user:
            return False, "Пользователь с таким логином не найден!"

        self.current_user = user
        self.cart.clear()
        self.main_window.update_access()
        return True, ""

    def handle_auth_click(self):
        if self.current_user is None:
            self.login_window.show()
        else:
            self.current_user = None
            self.cart.clear()
            self.main_window.update_access()

    # корзина и заказы
    def get_product_sizes(self, product_id):
        return get_stock_by_product(product_id)

    def add_to_cart(self, product, stock_item, qty):
        stock_id = stock_item["stock_item_id"]
        available = stock_item["quantity"]

        # Ищем, есть ли этот размер уже в корзине
        existing_item = next(
            (item for item in self.cart if item["stock_item_id"] == stock_id), None
        )
        already_in_cart = existing_item["quantity"] if existing_item else 0

        if already_in_cart + qty > available:
            return False, f"Доступно только {available} шт. (в корзине уже {already_in_cart} шт.)."

        if existing_item:
            existing_item["quantity"] += qty
        else:
            self.cart.append({
                "stock_item_id": stock_id,
                "product_id": product["product_id"],
                "manufacturer_name": product["manufacturer_name"],
                "product_name": product["product_name"],
                "size_value": stock_item["size_value"],
                "quantity": qty,
                "price": self.get_final_price(product)
            })
        return True, (
            f"Товар «{product['product_name']}» "
            f"(размер {stock_item['size_value']}, {qty} шт.) добавлен в заказ."
        )

    def confirm_order(self):
        if not self.current_user or not self.cart:
            return False, "Невозможно оформить пустой заказ."
        try:
            order_id = create_order(self.current_user["user_id"], self.calc_date, self.cart)
            self.cart.clear()
            self.reload_catalog()
            self.orders_window.refresh_orders()
            return True, f"Заказ №{order_id} от {self.calc_date} успешно оформлен!"
        except Exception as exc:  # pylint: disable=broad-exception-caught
            return False, f"Не удалось сохранить заказ в БД: {exc}"

    # управление заказами (админ и менеджер)
    def load_orders_list(self):
        return get_all_orders()

    def load_order_items(self, order_id):
        return get_order_items(order_id)

    def change_order_date(self, order_id, new_date):
        update_order_date(order_id, new_date)
        return True, f"Дата заказа №{order_id} изменена на {new_date}."

    def remove_order_item(self, order_item_id, stock_item_id, quantity):
        delete_order_item(order_item_id, stock_item_id, quantity)
        self.reload_catalog()
        return True, "Товарная позиция удалена, остатки обновлены."

    def remove_order(self, order_id):
        delete_order(order_id)
        self.reload_catalog()
        return True, f"Заказ №{order_id} удалён, остатки возвращены на склад."

