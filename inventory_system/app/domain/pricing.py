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


def too_precise(value: Decimal, places: int) -> bool:
    """True when ``value`` has more decimal places than the database column
    it is going into keeps. Such a value used to be rounded silently on the
    way in (10.125 became 10.13, 0.0015 became 0.002) and 0.0004 became 0.000
    and hit a CHECK constraint as a raw database error."""
    exponent = value.normalize().as_tuple().exponent
    return isinstance(exponent, int) and exponent < -places


MONEY_PLACES = 2
QUANTITY_PLACES = 3
PERCENT_PLACES = 2


def precision_errors(*, quantity: Decimal | None = None, money: dict | None = None,
                     percents: dict | None = None) -> list[str]:
    """Friendly messages for values the database would have to round.
    ``money`` and ``percents`` map a label to its value."""
    errors = []
    if quantity is not None and too_precise(quantity, QUANTITY_PLACES):
        errors.append("Quantity can have at most 3 decimal places.")
    for label, value in (money or {}).items():
        if too_precise(value, MONEY_PLACES):
            errors.append(f"{label} can have at most 2 decimal places.")
    for label, value in (percents or {}).items():
        if too_precise(value, PERCENT_PLACES):
            errors.append(f"{label} can have at most 2 decimal places.")
    return errors


def line_subtotal(quantity: Decimal, unit_price: Decimal) -> Decimal:
    return quantity * unit_price


def line_tax(quantity: Decimal, unit_price: Decimal, tax_percent: Decimal) -> Decimal:
    return quantity * unit_price * tax_percent / Decimal("100")


def line_total(quantity: Decimal, unit_price: Decimal, tax_percent: Decimal) -> Decimal:
    return line_subtotal(quantity, unit_price) + line_tax(quantity, unit_price, tax_percent)
