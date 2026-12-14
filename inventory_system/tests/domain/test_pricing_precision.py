"""Values the database would have to round are refused up front, with a
message, instead of being silently changed or failing a CHECK constraint."""
from decimal import Decimal

import pytest

from app.domain.inventory import validate_quantity
from app.domain.pricing import precision_errors, too_precise
from app.domain.product import validate_product
from app.domain.purchasing import validate_purchase_order_item
from app.domain.sales import validate_sales_order_item


@pytest.mark.parametrize("value,places,expected", [
    ("10.12", 2, False), ("10.125", 2, True), ("10.100", 2, False),   # trailing zeros are fine
    ("100", 2, False), ("1E+2", 2, False), ("0.001", 3, False), ("0.0004", 3, True),
])
def test_too_precise(value, places, expected):
    assert too_precise(Decimal(value), places) is expected


def test_precision_errors_name_what_is_wrong():
    errors = precision_errors(quantity=Decimal("0.0004"),
                              money={"Unit price": Decimal("1.005")},
                              percents={"Tax percent": Decimal("13")})
    assert errors == ["Quantity can have at most 3 decimal places.",
                      "Unit price can have at most 2 decimal places."]


def test_sales_and_purchase_items_apply_it():
    assert validate_sales_order_item(quantity_ordered=Decimal("0.0004"), unit_price=Decimal("1"),
                                     tax_percent=Decimal("0"))
    assert validate_purchase_order_item(quantity_ordered=Decimal("1"), unit_price=Decimal("1.005"),
                                        tax_percent=Decimal("0"))
    assert not validate_sales_order_item(quantity_ordered=Decimal("2.5"), unit_price=Decimal("10.25"),
                                         tax_percent=Decimal("13"))


def test_stock_quantity_and_product_prices_apply_it():
    assert validate_quantity(Decimal("1.2345"))
    assert not validate_quantity(Decimal("1.234"))
    errors = validate_product(sku="S", name="N", purchase_price=Decimal("1"),
                              selling_price=Decimal("10.12345"), tax_percent=Decimal("0"),
                              minimum_stock_level=Decimal("0"))
    assert any("Selling price" in e for e in errors)
