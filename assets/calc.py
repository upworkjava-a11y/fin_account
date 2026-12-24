"""Money, useful life, depreciation, and lease tax."""

from decimal import Decimal, ROUND_HALF_UP

Q2 = Decimal('0.01')
ZERO = Decimal('0')


def money(value) -> Decimal:
    if value in (None, ''):
        return ZERO
    text = str(value).replace(' ', '').replace('\xa0', '').replace(',', '.')
    try:
        return Decimal(text).quantize(Q2, rounding=ROUND_HALF_UP)
    except Exception:
        return ZERO


def som(value) -> str:
    amount = money(value)
    sign = '-' if amount < 0 else ''
    whole = f'{abs(amount):,.0f}'.replace(',', ' ')
    return f'{sign}{whole}'


def life_months(rate) -> int:
    rate = money(rate)
    if rate <= 0:
        return 0
    months = (Decimal('1200') / rate).quantize(Decimal('1'), rounding=ROUND_HALF_UP)
    return int(months)


def vat_of(amount, rate) -> Decimal:
    return money(money(amount) * money(rate) / Decimal('100'))


def extra_to_cost(amount_net, vat_amount, credited: bool) -> Decimal:
    net = money(amount_net)
    if credited:
        return net
    return money(net + money(vat_amount))


def initial_cost(purchase_net, vat_amount, vat_mode, credit_percent, extra_added) -> Decimal:
    net = money(purchase_net)
    vat = money(vat_amount)
    extra = money(extra_added)
    if vat_mode == 'cost':
        base = net + vat
    elif vat_mode == 'proportional':
        creditable = money(credit_percent) / Decimal('100')
        if creditable < 0:
            creditable = ZERO
        if creditable > 1:
            creditable = Decimal('1')
        base = net + money(vat * (Decimal('1') - creditable))
    else:
        base = net
    return money(base + extra)


def monthly_amount(residual, remaining, conserved=False, finished=False) -> Decimal:
    if conserved or finished or int(remaining or 0) <= 0:
        return ZERO
    residual = money(residual)
    if residual <= 0:
        return ZERO
    return money(residual / Decimal(int(remaining)))


def lease_totals(lessor_type, vat_payer, free_use, amount, vat_included, calc_mode):
    amount = ZERO if free_use else money(amount)
    if free_use or amount == 0:
        return {'tax_kind': '', 'tax': ZERO, 'payable': ZERO, 'base': ZERO}
    if lessor_type == 'person':
        if calc_mode == 'netto':
            payable = amount
            base = money(payable / Decimal('0.88'))
            tax = money(base - payable)
            return {'tax_kind': 'jshds', 'tax': tax, 'payable': payable, 'base': base}
        tax = vat_of(amount, 12)
        return {'tax_kind': 'jshds', 'tax': tax, 'payable': money(amount - tax), 'base': amount}
    uses_vat = vat_payer and lessor_type in ('company', 'yatt')
    if uses_vat and vat_included:
        tax = vat_of(amount, 12)
        return {'tax_kind': 'vat', 'tax': tax, 'payable': money(amount + tax), 'base': amount}
    return {'tax_kind': '', 'tax': ZERO, 'payable': amount, 'base': amount}


def sale_figures(price_net, vat_rate, residual):
    price = money(price_net)
    vat = vat_of(price, vat_rate)
    total = money(price + vat)
    profit = money(price - money(residual))
    return vat, total, profit


def free_figures(market, vat_rate):
    market = money(market)
    vat = vat_of(market, vat_rate)
    return vat, money(market + vat)
