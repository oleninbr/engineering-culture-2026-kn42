"""Межові випадки `calculate_order_total`, яких немає в тестах курсу.

Кожен тест перевіряє одну поведінку. Очікуване значення пораховане вручну в
коментарі поруч, а не скопійоване з того, що функція повертає зараз.
Тести звертаються лише до публічної функції: внутрішні функції модуля після
рефакторингу ЛР3 можуть зникнути або змінитись.
"""

from legacy.pricing import calculate_order_total


def one(price, quantity=1):
    return [{"price": price, "quantity": quantity}]


def test_empty_order_costs_only_delivery():
    # товарів немає: 0 + доставка за кордон 150
    assert calculate_order_total([], "regular", None, "international") == 150


def test_item_with_zero_quantity_is_ignored():
    items = [{"price": 100, "quantity": 0}, {"price": 50, "quantity": 1}]
    # рахується лише друга позиція: 50
    assert calculate_order_total(items, "regular", None, "local") == 50


def test_item_with_negative_price_is_ignored():
    items = [{"price": -20, "quantity": 3}, {"price": 50, "quantity": 1}]
    # позиція з від'ємною ціною не зменшує суму: 50
    assert calculate_order_total(items, "regular", None, "local") == 50


def test_single_item_with_quantity_one():
    # 40 × 1 = 40, без знижок і без доставки
    assert calculate_order_total(one(40), "regular", None, "local") == 40


def test_nine_items_do_not_get_bulk_discount():
    # 10 × 9 = 90, оптова знижка починається з 10 штук
    assert calculate_order_total(one(10, 9), "regular", None, "local") == 90


def test_ten_items_get_bulk_discount():
    # 10 × 10 = 100, мінус 5 % = 95
    assert calculate_order_total(one(10, 10), "regular", None, "local") == 95


def test_regular_customer_at_exactly_500_gets_no_discount():
    # знижка вмикається, коли сума більша за 500, а не дорівнює їй
    assert calculate_order_total(one(500), "regular", None, "local") == 500


def test_regular_customer_above_500_gets_5_percent():
    # 600 − 5 % = 570
    assert calculate_order_total(one(600), "regular", None, "local") == 570


def test_regular_customer_at_exactly_1000_stays_on_lower_rate():
    # 1000 ще не більше за 1000, тож діє нижча ставка: 1000 − 5 % = 950
    assert calculate_order_total(one(1000), "regular", None, "local") == 950


def test_regular_customer_above_1000_gets_10_percent():
    # 2000 − 10 % = 1800
    assert calculate_order_total(one(2000), "regular", None, "local") == 1800


def test_vip_customer_above_500_gets_10_percent():
    # 600 − 10 % = 540
    assert calculate_order_total(one(600), "vip", None, "local") == 540


def test_vip_customer_above_1000_gets_15_percent():
    # 2000 − 15 % = 1700
    assert calculate_order_total(one(2000), "vip", None, "local") == 1700


def test_staff_customer_above_500_gets_15_percent():
    # 600 − 15 % = 510
    assert calculate_order_total(one(600), "staff", None, "local") == 510


def test_staff_customer_above_1000_gets_20_percent():
    # 2000 − 20 % = 1600
    assert calculate_order_total(one(2000), "staff", None, "local") == 1600


def test_vip_customer_at_exactly_500_gets_no_discount():
    # для vip межа та сама: 500 ще не більше за 500, знижки немає
    assert calculate_order_total(one(500), "vip", None, "local") == 500


def test_vip_customer_at_exactly_1000_stays_on_lower_rate():
    # 1000 ще не більше за 1000, тож для vip діє нижча ставка: 1000 − 10 % = 900
    assert calculate_order_total(one(1000), "vip", None, "local") == 900


def test_staff_customer_at_exactly_500_gets_no_discount():
    # для staff 500 теж ще без знижки
    assert calculate_order_total(one(500), "staff", None, "local") == 500


def test_staff_customer_at_exactly_1000_stays_on_lower_rate():
    # для staff на 1000 діє нижча ставка: 1000 − 15 % = 850
    assert calculate_order_total(one(1000), "staff", None, "local") == 850


def test_unknown_customer_type_gets_no_discount():
    # типу guest у таблиці знижок немає: 2000 без змін
    assert calculate_order_total(one(2000), "guest", None, "local") == 2000


def test_welcome_promo_takes_5_percent():
    # 200 − 5 % = 190
    assert calculate_order_total(one(200), "regular", "WELCOME", "local") == 190


def test_spring_promo_takes_50_above_300():
    # 400 > 300, тож мінус 50 = 350
    assert calculate_order_total(one(400), "regular", "SPRING", "local") == 350


def test_spring_promo_does_nothing_at_exactly_300():
    # 300 не більше за 300, промокод не спрацьовує
    assert calculate_order_total(one(300), "regular", "SPRING", "local") == 300


def test_unknown_promo_code_changes_nothing():
    # промокод чутливий до регістру: «welcome» не те саме, що «WELCOME»
    assert calculate_order_total(one(200), "regular", "welcome", "local") == 200


def test_promo_applies_after_customer_discount():
    # 1100 − 10 % = 990, потім WELCOME: 990 − 5 % = 940.5
    assert calculate_order_total(one(1100), "regular", "WELCOME", "local") == 940.5


def test_national_delivery_is_paid_at_exactly_800():
    # 800 не більше за 800: доставка 60, разом 860
    assert calculate_order_total(one(800), "guest", None, "national") == 860


def test_national_delivery_is_free_above_800():
    # 801 > 800: доставка безплатна
    assert calculate_order_total(one(801), "guest", None, "national") == 801


def test_international_delivery_is_cheaper_above_800():
    # 900 > 800: доставка 100 замість 150, разом 1000
    assert calculate_order_total(one(900), "guest", None, "international") == 1000


def test_international_delivery_is_full_at_exactly_800():
    # 800 ще не більше за 800: доставка за кордон повна, 150, разом 950
    assert calculate_order_total(one(800), "guest", None, "international") == 950


def test_delivery_threshold_uses_total_after_discount():
    # 840 − 5 % = 798, це вже не більше за 800: доставка 60, разом 858
    assert calculate_order_total(one(840), "regular", None, "national") == 858


def test_unknown_region_is_charged_as_international():
    # регіон, якого модуль не знає, платить як за кордон: 100 + 150 = 250
    assert calculate_order_total(one(100), "regular", None, "moon") == 250


def test_result_is_rounded_to_cents():
    # 0.1 × 3 у дробових числах дає 0.30000000000000004, а функція округлює до 0.3
    assert calculate_order_total(one(0.1, 3), "regular", None, "local") == 0.3


def test_result_keeps_two_decimal_places():
    # копійки не зрізаються до десятих: 12.34 лишається 12.34, а не 12.3
    assert calculate_order_total(one(12.34), "guest", None, "local") == 12.34
