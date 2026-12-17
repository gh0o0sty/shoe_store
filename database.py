import mysql.connector


def run_query(sql, params=None, fetch=True):
    result = None
    conn = mysql.connector.connect(
        host="localhost", user="root", password="root", database="shoe_db"
    )
    cursor = conn.cursor(dictionary=True)
    cursor.execute(sql, params)
    if fetch:
        result = cursor.fetchall()
    else:
        conn.commit()
    conn.close()
    return result


def get_user_by_login(login):
    users = run_query(
        "SELECT user_id, login, full_name, role_id FROM users WHERE login = %s",
        (login,)
    )
    if not users:
        return None
    user = users[0]

    roles = run_query(
        "SELECT role_name FROM roles WHERE role_id = %s",
        (user["role_id"],)
    )
    user["role_name"] = roles[0]["role_name"] if roles else None
    del user["role_id"]
    return user


def get_all_products():
    products = run_query("""
        SELECT product_id, manufacturer_id, product_name, subcategory_id,
               composition, description, price, image_path
        FROM products
    """)
    manufacturers = {
        m["manufacturer_id"]: m["manufacturer_name"]
        for m in run_query("SELECT manufacturer_id, manufacturer_name FROM manufacturers")
    }
    subcategories = {
        sc["subcategory_id"]: sc["category_id"]
        for sc in run_query("SELECT subcategory_id, category_id FROM subcategories")
    }
    categories = {
        c["category_id"]: c["category_name"]
        for c in run_query("SELECT category_id, category_name FROM categories")
    }

    qty_by_product = {}
    product_by_stock = {}
    for stock in run_query("SELECT stock_item_id, product_id, quantity FROM stock_items"):
        qty_by_product[stock["product_id"]] = (
            qty_by_product.get(stock["product_id"], 0) + stock["quantity"]
        )
        product_by_stock[stock["stock_item_id"]] = stock["product_id"]

    orders = {
        o["order_id"]: str(o["order_date"])
        for o in run_query("SELECT order_id, order_date FROM orders")
    }

    orders_by_product = {}
    for item in run_query("SELECT order_id, stock_item_id FROM order_items"):
        pid = product_by_stock.get(item["stock_item_id"])
        odate = orders.get(item["order_id"])
        if pid is not None and odate is not None:
            orders_by_product.setdefault(pid, []).append(odate)

    result = []
    for prod in products:
        pid = prod["product_id"]
        result.append({
            "product_id": pid,
            "manufacturer_name": manufacturers.get(prod["manufacturer_id"]),
            "product_name": prod["product_name"],
            "category_name": categories.get(subcategories.get(prod["subcategory_id"])),
            "composition": prod["composition"],
            "description": prod["description"],
            "price": float(prod["price"]),
            "image_path": prod["image_path"] or "",
            "quantity": int(qty_by_product.get(pid, 0)),
            "orders": orders_by_product.get(pid, [])
        })
    return result


def get_stock_by_product(product_id):
    stock_rows = run_query(
        "SELECT stock_item_id, size_id, quantity FROM stock_items WHERE product_id = %s",
        (product_id,)
    )
    sizes = {
        s["size_id"]: s["size_value"]
        for s in run_query("SELECT size_id, size_value FROM sizes")
    }

    result = []
    for row in stock_rows:
        result.append({
            "stock_item_id": row["stock_item_id"],
            "size_value": sizes.get(row["size_id"]),
            "quantity": row["quantity"]
        })
    result.sort(key=lambda x: x["size_value"] or 0)
    return result


def create_order(user_id, order_date, cart_items):
    run_query(
        "INSERT INTO orders (user_id, order_date) VALUES (%s, %s)",
        (user_id, order_date),
        False
    )

    rows = run_query("SELECT order_id FROM orders")
    order_id = max(row["order_id"] for row in rows)

    for item in cart_items:
        run_query(
            "INSERT INTO order_items (order_id, stock_item_id, quantity, unit_price) "
            "VALUES (%s, %s, %s, %s)",
            (order_id, item["stock_item_id"], item["quantity"], item["price"]),
            False
        )
        run_query(
            "UPDATE stock_items SET quantity = quantity - %s WHERE stock_item_id = %s",
            (item["quantity"], item["stock_item_id"]),
            False
        )
    return order_id


def get_all_orders():
    orders = run_query("SELECT order_id, order_date, user_id FROM orders")
    users = {
        u["user_id"]: u["full_name"]
        for u in run_query("SELECT user_id, full_name FROM users")
    }
    order_items = run_query("SELECT order_id, quantity, unit_price FROM order_items")

    sums_by_order = {}
    for oi in order_items:
        oid = oi["order_id"]
        sums_by_order[oid] = sums_by_order.get(oid, 0.0) + oi["quantity"] * float(oi["unit_price"])

    result = []
    for o in orders:
        oid = o["order_id"]
        result.append({
            "order_id": oid,
            "order_date": str(o["order_date"]),
            "full_name": users.get(o["user_id"]),
            "total_sum": round(sums_by_order.get(oid, 0.0), 2)
        })

    result.sort(key=lambda x: x["order_id"], reverse=True)
    return result


def get_order_items(order_id):
    items = run_query(
        "SELECT order_item_id, stock_item_id, quantity, unit_price "
        "FROM order_items WHERE order_id = %s",
        (order_id,)
    )
    if not items:
        return []

    stock_items = {
        s["stock_item_id"]: s
        for s in run_query("SELECT stock_item_id, product_id, size_id FROM stock_items")
    }
    products = {
        p["product_id"]: p
        for p in run_query("SELECT product_id, product_name, manufacturer_id FROM products")
    }
    manufacturers = {
        m["manufacturer_id"]: m["manufacturer_name"]
        for m in run_query("SELECT manufacturer_id, manufacturer_name FROM manufacturers")
    }
    sizes = {
        s["size_id"]: s["size_value"]
        for s in run_query("SELECT size_id, size_value FROM sizes")
    }

    result = []
    for item in items:
        stock = stock_items.get(item["stock_item_id"], {})
        product = products.get(stock.get("product_id"), {})
        result.append({
            "order_item_id": item["order_item_id"],
            "stock_item_id": item["stock_item_id"],
            "manufacturer_name": manufacturers.get(product.get("manufacturer_id")),
            "product_name": product.get("product_name"),
            "size_value": sizes.get(stock.get("size_id")),
            "quantity": item["quantity"],
            "unit_price": float(item["unit_price"])
        })
    return result


def update_order_date(order_id, new_date):
    run_query("UPDATE orders SET order_date = %s WHERE order_id = %s", (new_date, order_id), False)


def delete_order_item(order_item_id, stock_item_id, quantity):
    run_query("DELETE FROM order_items WHERE order_item_id = %s", (order_item_id,), False)
    run_query("UPDATE stock_items SET quantity = quantity + %s WHERE stock_item_id = %s",
              (quantity, stock_item_id), False)


def delete_order(order_id):
    items = run_query(
        "SELECT stock_item_id, quantity FROM order_items WHERE order_id = %s",
        (order_id,)
    )
    for item in items:
        run_query("UPDATE stock_items SET quantity = quantity + %s WHERE stock_item_id = %s",
                  (item["quantity"], item["stock_item_id"]), False)
    run_query("DELETE FROM orders WHERE order_id = %s", (order_id,), False)

