"""Line-item money math shared by Purchasing and Sales — quantity * price
(+ tax), nothing purchase- or sales-specific about the arithmetic itself.
Decimal in, Decimal out; never float (see the Decimal precedent set
throughout app.domain / app.models).
"""
from decimal import ROUND_HALF_UP, Decimal


_TWO_PLACES = Decimal("0.01")


def money(value: Decimal) -> Decimal:
    """Round to the 2 decimal places money is stored with (half-up).

    Line math above deliberately stays exact; this is applied once, where a
    figure becomes a stored/payable amount (invoice totals, return credits),
    so what is compared against a payment is what the database holds.
    """
    return value.quantize(_TWO_PLACES, rounding=ROUND_HALF_UP)


def line_subtotal(quantity: Decimal, unit_price: Decimal) -> Decimal:
    return quantity * unit_price


def line_tax(quantity: Decimal, unit_price: Decimal, tax_percent: Decimal) -> Decimal:
    return quantity * unit_price * tax_percent / Decimal("100")


def line_total(quantity: Decimal, unit_price: Decimal, tax_percent: Decimal) -> Decimal:
    return line_subtotal(quantity, unit_price) + line_tax(quantity, unit_price, tax_percent)
