def get_categories_list(products):
    # сбор уникальных категорий из списка товаров для выпадающего списка
    categories = []
    for product in products:
        category = product.get("category_name")
        if category not in categories:
            categories.append(category)
    return ["Все категории"] + categories

def filter_and_sort_products(products, search_text, selected_category, sort_mode, get_price_func):
    result = []
    query = search_text.strip().lower()

    # Совместная фильтрация по категории и поиск по наименованию и описанию
    for product in products:
        if selected_category != "Все категории":
            if product.get("category_name") != selected_category:
                continue
        if query:
            name = product.get("product_name", "").lower()
            description = product.get("description", "").lower()
            if query not in name and query not in description:
                continue
        result.append(product)

    # Сортировка по цене с учётом скидки
    if sort_mode == "По возрастанию цены":
        result.sort(key=get_price_func)
    elif sort_mode == "По убыванию цены":
        result.sort(key=get_price_func, reverse=True)
    return result
