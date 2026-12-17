USE shoe_db;

-- 1. Справочники
INSERT INTO sizes (size_value) SELECT DISTINCT `Размер` FROM tmp_sizes ORDER BY `Размер`;
INSERT INTO roles (role_name) SELECT DISTINCT `Роль` FROM tmp_users;
INSERT INTO categories (category_name) SELECT DISTINCT `Категория` FROM tmp_products;
INSERT INTO manufacturers (manufacturer_name) SELECT DISTINCT `Производство` FROM tmp_products;

-- 2.
INSERT INTO users (role_id, login, last_name, first_name, middle_name)
SELECT r.role_id, u.`Логин`, u.`Фамилия`, u.`Имя`, u.`Отчетсво`
FROM tmp_users u
JOIN roles r ON r.role_name = u.`Роль`;

INSERT INTO subcategories (category_id, subcategory_name)
SELECT DISTINCT c.category_id, p.`Подкатегория`
FROM tmp_products p
JOIN categories c ON c.category_name = p.`Категория`;

INSERT INTO orders (order_id, user_id, order_date)
SELECT DISTINCT o.`Номер заказа`, u.user_id, STR_TO_DATE(o.`Дата заказа`, '%d.%m.%Y')
FROM tmp_orders o
JOIN users u ON CONCAT_WS(' ', u.last_name, u.first_name, u.middle_name) = o.`ФИО`
ORDER BY o.`Номер заказа`;

-- 3.
INSERT INTO products (subcategory_id, manufacturer_id, product_name, composition, description, price, image_path)
SELECT s.subcategory_id, m.manufacturer_id, p.`Наименование товара`, p.`Состав`, p.`Описание`, p.`Цена`, p.`Изображение`
FROM tmp_products p
JOIN categories c ON c.category_name = p.`Категория`
JOIN subcategories s ON s.category_id = c.category_id AND s.subcategory_name = p.`Подкатегория`
JOIN manufacturers m ON m.manufacturer_name = p.`Производство`;

INSERT INTO stock_items (product_id, size_id, quantity)
SELECT pr.product_id, sz.size_id, st.`Количество доступное для заказа`
FROM tmp_stock st
JOIN manufacturers m ON m.manufacturer_name = st.`Производство`
JOIN products pr ON pr.product_name = st.`Наименование товара` AND pr.manufacturer_id = m.manufacturer_id
JOIN sizes sz ON sz.size_value = st.`Размер`;


INSERT INTO order_items (order_id, stock_item_id, quantity, unit_price)
SELECT o.`Номер заказа`, si.stock_item_id, o.`Количество`, o.`Цена за единицу`
FROM tmp_orders o
JOIN manufacturers m ON m.manufacturer_name = o.`Производство`
JOIN products pr ON pr.product_name = o.`Наименование товара` AND pr.manufacturer_id = m.manufacturer_id
JOIN sizes sz ON sz.size_value = o.`Размер`
JOIN stock_items si ON si.product_id = pr.product_id AND si.size_id = sz.size_id;
