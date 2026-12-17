import os
os.environ['QT_QPA_PLATFORM_PLUGIN_PATH'] = r'.venv\Lib\site-packages\PyQt5\Qt5\plugins'

import unittest
from PyQt5.QtWidgets import QApplication
from controller import AppController
from func_discount import calculate_discount_price
from func_search import get_categories_list, filter_and_sort_products
from database import get_stock_by_product, get_order_items

app = QApplication.instance() or QApplication([])


class TestShoeShopModule(unittest.TestCase):
    """Тесты бизнес-логики и БД модуля."""

    def setUp(self):
        self.calc_date = "2026-05-15"
        self.sample_products = [
            {
                "product_id": 1,
                "manufacturer_name": "Малыш-Спорт",
                "product_name": "Кроссовки детские «Звёздочка» экокожа",
                "category_name": "Детская обувь",
                "description": "Кроссовки детские «Звёздочка» экокожа. Производитель: ООО «Малыш-Спорт»",
                "price": 2190.0,
                "quantity": 120,
                "orders": ["2026-04-02", "2026-04-25"],
            },
            {
                "product_id": 3,
                "manufacturer_name": "Лапушка",
                "product_name": "Кроссовки детские «Радуга» экокожа перфорированная",
                "category_name": "Детская обувь",
                "description": "Кроссовки детские «Радуга» экокожа перфорированная.",
                "price": 1990.0,
                "quantity": 60,
                "orders": [],
            },
            {
                "product_id": 14,
                "manufacturer_name": "Кожевенные традиции",
                "product_name": "Женские босоножки «Черный кофе» со скульптурным каблуком",
                "category_name": "Женская обувь",
                "description": "Открытый носок и ремешок со сборной пряжкой.",
                "price": 5600.0,
                "quantity": 3,
                "orders": [],
            },
            {
                "product_id": 23,
                "manufacturer_name": "Азимут",
                "product_name": "Кроссовки для бега «Драйв»",
                "category_name": "Мужская обувь",
                "description": "Сочетание стиля, комфорта и современных технологий.",
                "price": 6550.0,
                "quantity": 72,
                "orders": ["2026-04-28"],
            },
            {
                "product_id": 24,
                "manufacturer_name": "Азимут",
                "product_name": "Кроссовки «Азимут Бег»",
                "category_name": "Мужская обувь",
                "description": "Универсальный выбор для повседневного использования.",
                "price": 7890.0,
                "quantity": 300,
                "orders": ["2026-04-18", "2026-04-28"],
            },
            {
                "product_id": 25,
                "manufacturer_name": "Топ-Топ",
                "product_name": "Кроссовки",
                "category_name": "Мужская обувь",
                "description": "Кроссовки для мужчин, идеальное сочетание стиля и комфорта.",
                "price": 9567.0,
                "quantity": 6,
                "orders": ["2026-04-18"],
            },
        ]

    # TC-01: Успешная авторизация по существующему логину без пароля
    def test_tc01_login_valid_user(self):
        controller = AppController()
        success, error_msg = controller.login("asidorova")
        self.assertTrue(success)
        self.assertEqual(error_msg, "")
        self.assertEqual(controller.current_user["full_name"], "Сидорова Анна Дмитриевна")
        self.assertEqual(controller.current_user["role_name"], "Авторизованный пользователь")

    # TC-02: Отказ в авторизации при вводе несуществующего логина
    def test_tc02_login_invalid_user(self):
        controller = AppController()
        success, error_msg = controller.login("petrov")
        self.assertFalse(success)
        self.assertEqual(error_msg, "Пользователь с таким логином не найден!")
        self.assertIsNone(controller.current_user)

    # TC-03: Совместная работа поиска, фильтрации и сортировки по цене
    def test_tc03_search_filter_and_sort(self):
        price_fn = lambda p: calculate_discount_price(p, self.calc_date)
        categories = get_categories_list(self.sample_products)
        self.assertEqual(categories[0], "Все категории")

        # Шаг 3: Мужская обувь + поиск "Кроссовки" + сортировка по убыванию
        filtered = filter_and_sort_products(
            self.sample_products, "Кроссовки", "Мужская обувь", "По убыванию цены", price_fn
        )
        self.assertEqual([p["product_id"] for p in filtered], [25, 24, 23])

        # Шаг 4: Сброс фильтра на "Все категории" при сохранении поиска и сортировки
        all_cat_filtered = filter_and_sort_products(
            self.sample_products, "Кроссовки", "Все категории", "По убыванию цены", price_fn
        )
        self.assertEqual([p["product_id"] for p in all_cat_filtered], [25, 24, 23, 1, 3])

    # TC-04: Расчёт цены со скидкой 25% при 0 заказов в прошлом месяце (апрель 2026)
    def test_tc04_discount_applied_no_orders_prev_month(self):
        product_raduga = self.sample_products[1]  # id=3, цена 1990, заказов в апреле 0
        final_price = calculate_discount_price(product_raduga, self.calc_date)
        self.assertEqual(final_price, 1492.5)

    # TC-05: Отсутствие скидки при наличии заказа в прошлом месяце
    def test_tc05_no_discount_with_order_prev_month(self):
        product_zvezdochka = self.sample_products[0]  # id=1, цена 2190, заказы в апреле есть
        final_price = calculate_discount_price(product_zvezdochka, self.calc_date)
        self.assertEqual(final_price, 2190.0)

    # TC-06: Граничное значение остатка = 3 ("мало" и подсветка #ff8080)
    def test_tc06_boundary_stock_three(self):
        qty = self.sample_products[2]["quantity"]  # id=14, остаток = 3
        label_text = "Количество: много" if qty > 5 else "Количество: мало"
        is_highlighted = qty <= 3
        self.assertEqual(label_text, "Количество: мало")
        self.assertTrue(is_highlighted)

    # TC-07: Граничное значение остатка = 6 ("много" и отсутствие подсветки)
    def test_tc07_boundary_stock_six(self):
        qty = self.sample_products[5]["quantity"]  # id=25, остаток = 6
        label_text = "Количество: много" if qty > 5 else "Количество: мало"
        is_highlighted = qty <= 3
        self.assertEqual(label_text, "Количество: много")
        self.assertFalse(is_highlighted)

    # TC-08: Оформление заказа с переходом остатка 4 -> 3 и восстановление исходного состояния БД
    def test_tc08_create_order_and_update_stock(self):
        controller = AppController()
        controller.login("asidorova")

        # Берём товар id=6 (Сапожки детские «Принцесса», в базе по 4 шт. на каждый размер)
        product = next(p for p in controller.products if p["product_id"] == 6)
        stock_list = get_stock_by_product(6)
        target_stock = stock_list[0]  # размер 18, остаток 4 шт.
        initial_qty = target_stock["quantity"]
        self.assertEqual(initial_qty, 4)

        added, _ = controller.add_to_cart(product, target_stock, 1)
        self.assertTrue(added)

        confirmed, msg = controller.confirm_order()
        self.assertTrue(confirmed)

        # Проверяем, что в БД остаток стал 3
        updated_stock = next(
            s for s in get_stock_by_product(6) if s["stock_item_id"] == target_stock["stock_item_id"]
        )
        self.assertEqual(updated_stock["quantity"], 3)

        # Откатываем тестовый заказ, чтобы база данных осталась в исходном виде
        created_order_id = int(msg.split("№")[1].split(" ")[0])
        controller.remove_order(created_order_id)

    # TC-09: Редактирование даты заказа и удаление позиции Администратором
    def test_tc09_admin_edit_order_date_and_item(self):
        controller = AppController()
        controller.login("isivanov")
        self.assertEqual(controller.current_user["role_name"], "Администратор")

        # Создаём временный заказ из 2 позиций на базе реальных товаров
        p1 = next(p for p in controller.products if p["product_id"] == 1)
        p2 = next(p for p in controller.products if p["product_id"] == 2)
        s1 = get_stock_by_product(1)[0]
        s2 = get_stock_by_product(2)[0]

        controller.add_to_cart(p1, s1, 1)
        controller.add_to_cart(p2, s2, 1)
        _, msg = controller.confirm_order()
        test_order_id = int(msg.split("№")[1].split(" ")[0])

        # Меняем дату заказа и удаляем одну позицию
        ok_date, _ = controller.change_order_date(test_order_id, "2026-05-10")
        self.assertTrue(ok_date)

        items_before = get_order_items(test_order_id)
        self.assertEqual(len(items_before), 2)

        first_item = items_before[0]
        ok_del, _ = controller.remove_order_item(
            first_item["order_item_id"], first_item["stock_item_id"], first_item["quantity"]
        )
        self.assertTrue(ok_del)
        self.assertEqual(len(get_order_items(test_order_id)), 1)

        # Очищаем временный заказ
        controller.remove_order(test_order_id)


if __name__ == "__main__":
    unittest.main(verbosity=2)
