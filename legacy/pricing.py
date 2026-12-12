"""Розрахунок вартості замовлення.

Модуль дістався разом із проєктом від попередньої команди. Тести в
`tests/legacy/` фіксують його поведінку; рефакторинг на ЛР3 її не змінює.

Порядок розрахунку: сума рядків з оптовою знижкою, знижка за типом клієнта,
промокод, доставка. Кожен крок рахує від результату попереднього.
"""

BULK_MIN_QUANTITY = 10
BULK_DISCOUNT = 0.05

# Пороги від більшого до меншого: спрацьовує перший, який сума перевищує.
CUSTOMER_DISCOUNTS = {
    "regular": ((1000, 0.10), (500, 0.05)),
    "vip": ((1000, 0.15), (500, 0.10)),
    "staff": ((1000, 0.20), (500, 0.15)),
}

WELCOME_DISCOUNT = 0.05
SPRING_MIN_TOTAL = 300
SPRING_AMOUNT_OFF = 50

FREE_DELIVERY_FROM = 800
NATIONAL_DELIVERY = 60
INTERNATIONAL_DELIVERY = 150
INTERNATIONAL_DELIVERY_REDUCED = 100


def calculate_order_total(items, customer_type, promo_code, region):
    total = _items_subtotal(items)
    total = _apply_customer_discount(total, customer_type)
    total = _apply_promo(total, promo_code)
    total = total + _delivery_cost(total, region)
    if total < 0:
        total = 0
    return round(total, 2)


def _items_subtotal(items):
    subtotal = 0
    for item in items:
        if item["quantity"] > 0 and item["price"] > 0:
            subtotal = subtotal + _line_total(item)
    return subtotal


def _line_total(item):
    line = item["price"] * item["quantity"]
    if item["quantity"] >= BULK_MIN_QUANTITY:
        line = line - line * BULK_DISCOUNT
    return line


def _apply_customer_discount(total, customer_type):
    for threshold, rate in CUSTOMER_DISCOUNTS.get(customer_type, ()):
        if total > threshold:
            return total - total * rate
    return total


def _apply_promo(total, promo_code):
    if promo_code == "WELCOME":
        return total - total * WELCOME_DISCOUNT
    if promo_code == "SPRING" and total > SPRING_MIN_TOTAL:
        return total - SPRING_AMOUNT_OFF
    return total


def _delivery_cost(total, region):
    if region == "local":
        return 0
    if region == "national":
        return 0 if total > FREE_DELIVERY_FROM else NATIONAL_DELIVERY
    if total > FREE_DELIVERY_FROM:
        return INTERNATIONAL_DELIVERY_REDUCED
    return INTERNATIONAL_DELIVERY
