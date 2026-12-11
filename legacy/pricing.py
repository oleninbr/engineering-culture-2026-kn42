"""Розрахунок вартості замовлення.

Модуль дістався разом із проєктом від попередньої команди. Він працює: тести
в `tests/legacy/` фіксують його поточну поведінку. Рефакторити цей модуль ви
будете на ЛР3, і ті самі тести мають лишитись зеленими без жодної правки.
"""

BULK_MIN_QUANTITY = 10
BULK_DISCOUNT = 0.05

WELCOME_DISCOUNT = 0.05
SPRING_MIN_TOTAL = 300
SPRING_AMOUNT_OFF = 50

FREE_DELIVERY_FROM = 800
NATIONAL_DELIVERY = 60
INTERNATIONAL_DELIVERY = 150
INTERNATIONAL_DELIVERY_REDUCED = 100


def calculate_order_total(items, customer_type, promo_code, region):
    total = 0
    for item in items:
        if item["quantity"] > 0:
            if item["price"] > 0:
                line = item["price"] * item["quantity"]
                if item["quantity"] >= BULK_MIN_QUANTITY:
                    line = line - line * BULK_DISCOUNT
                total = total + line

    if customer_type == "regular":
        if total > 1000:
            total = total - total * 0.1
        elif total > 500:
            total = total - total * 0.05
    elif customer_type == "vip":
        if total > 1000:
            total = total - total * 0.15
        elif total > 500:
            total = total - total * 0.1
    elif customer_type == "staff":
        if total > 1000:
            total = total - total * 0.2
        elif total > 500:
            total = total - total * 0.15

    if promo_code == "WELCOME":
        total = total - total * WELCOME_DISCOUNT
    if promo_code == "SPRING":
        if total > SPRING_MIN_TOTAL:
            total = total - SPRING_AMOUNT_OFF

    if region == "local":
        delivery = 0
    elif region == "national":
        if total > FREE_DELIVERY_FROM:
            delivery = 0
        else:
            delivery = NATIONAL_DELIVERY
    else:
        if total > FREE_DELIVERY_FROM:
            delivery = INTERNATIONAL_DELIVERY_REDUCED
        else:
            delivery = INTERNATIONAL_DELIVERY

    total = total + delivery
    if total < 0:
        total = 0
    return round(total, 2)
