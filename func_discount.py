DISCOUNT_RATE = 0.25


def calculate_discount_price(product, calculation_date):
    base_price = float(product["price"])
    calc_year = int(calculation_date.split("-")[0])
    calc_month = int(calculation_date.split("-")[1])

    # прошлый год и месяц
    prev_year, prev_month = (calc_year - 1, 12) if calc_month == 1 else (calc_year, calc_month - 1)

    # Если хоть 1 заказ за прошлый месяц, то обычная цена
    for order_date in product.get("orders", []):
        order_parts = str(order_date).split("-")
        if int(order_parts[0]) == prev_year and int(order_parts[1]) == prev_month:
            return round(base_price, 2)

    # Если заказов не нашлось, то скидка 25%
    return round(base_price * (1 - DISCOUNT_RATE), 2)

