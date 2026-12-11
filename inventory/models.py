"""TMZ / Inventar — stock, warehouses, receipts, issues, transfers, stocktakes."""

from __future__ import annotations

from decimal import Decimal

from django.db import models


class ActivityType(models.Model):
    """Organization activity (faoliyat turi). Needed for multi-activity EHF gate."""

    code = models.CharField(max_length=32, blank=True)
    name = models.CharField(max_length=255)
    is_default = models.BooleanField(default=False)
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class Warehouse(models.Model):
    TYPE_MAIN = 'main'
    TYPE_PRODUCTION = 'production'
    TYPE_RETAIL = 'retail'
    TYPE_FINISHED = 'finished'
    TYPE_CUSTOMS = 'customs'
    TYPE_OTHER = 'other'
    TYPE_CHOICES = [
        (TYPE_MAIN, 'main'),
        (TYPE_PRODUCTION, 'production'),
        (TYPE_RETAIL, 'retail'),
        (TYPE_FINISHED, 'finished'),
        (TYPE_CUSTOMS, 'customs'),
        (TYPE_OTHER, 'other'),
    ]

    code = models.CharField(max_length=32, unique=True)
    name = models.CharField(max_length=255)
    warehouse_type = models.CharField(max_length=16, choices=TYPE_CHOICES, default=TYPE_MAIN)
    gl_account = models.CharField(max_length=32, blank=True)
    responsible = models.ForeignKey(
        'hr.Employee', null=True, blank=True, on_delete=models.SET_NULL, related_name='warehouses',
    )
    responsible_title = models.CharField(max_length=120, blank=True)
    responsible_pinfl = models.CharField(max_length=14, blank=True)
    contract_number = models.CharField(max_length=64, blank=True)
    contract_date = models.DateField(null=True, blank=True)
    address = models.CharField(max_length=255, blank=True)
    phone = models.CharField(max_length=32, blank=True)
    note = models.TextField(blank=True)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['code']

    def __str__(self):
        return f'{self.name} ({self.code})'


class Nomenclature(models.Model):
    TYPE_RAW = 'raw'
    TYPE_GOODS = 'goods'
    TYPE_FINISHED = 'finished'
    TYPE_SERVICE = 'service'
    TYPE_CHOICES = [
        (TYPE_RAW, 'raw'),
        (TYPE_GOODS, 'goods'),
        (TYPE_FINISHED, 'finished'),
        (TYPE_SERVICE, 'service'),
    ]

    item_type = models.CharField(max_length=16, choices=TYPE_CHOICES, default=TYPE_GOODS)
    name = models.CharField(max_length=255)
    note = models.CharField(max_length=255, blank=True)
    mxik = models.CharField(max_length=32, blank=True, db_index=True)
    mxik_unit_code = models.CharField(max_length=64, blank=True)
    barcode = models.CharField(max_length=64, blank=True)
    sku = models.CharField(max_length=64, blank=True)
    unit = models.CharField(max_length=32, default='dona')
    gl_account = models.CharField(max_length=32, blank=True)
    vat_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('12'))
    min_qty = models.DecimalField(max_digits=16, decimal_places=3, default=Decimal('0'))
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'nomenclature'

    def __str__(self):
        return self.name


class PeriodLock(models.Model):
    year = models.PositiveSmallIntegerField()
    month = models.PositiveSmallIntegerField()
    locked = models.BooleanField(default=False)

    class Meta:
        unique_together = [('year', 'month')]
        ordering = ['-year', '-month']

    def __str__(self):
        state = 'locked' if self.locked else 'open'
        return f'{self.year}-{self.month:02d} ({state})'


class StockBalance(models.Model):
    """Cached qty/cost per product+warehouse. Source of truth remains KardexLine."""

    product = models.ForeignKey(Nomenclature, on_delete=models.CASCADE, related_name='balances')
    warehouse = models.ForeignKey(Warehouse, on_delete=models.CASCADE, related_name='balances')
    qty = models.DecimalField(max_digits=16, decimal_places=3, default=Decimal('0'))
    unit_cost = models.DecimalField(max_digits=16, decimal_places=2, default=Decimal('0'))
    total_cost = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = [('product', 'warehouse')]
        indexes = [models.Index(fields=['warehouse', 'product'])]

    def __str__(self):
        return f'{self.product} @ {self.warehouse}: {self.qty}'


class KardexLine(models.Model):
    DOC_OPENING = 'opening'
    DOC_RECEIPT = 'receipt'
    DOC_ISSUE = 'issue'
    DOC_TRANSFER = 'transfer'
    DOC_STOCKTAKE = 'stocktake'
    DOC_CHOICES = [
        (DOC_OPENING, 'opening'),
        (DOC_RECEIPT, 'receipt'),
        (DOC_ISSUE, 'issue'),
        (DOC_TRANSFER, 'transfer'),
        (DOC_STOCKTAKE, 'stocktake'),
    ]

    product = models.ForeignKey(Nomenclature, on_delete=models.PROTECT, related_name='kardex')
    warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name='kardex')
    activity = models.ForeignKey(ActivityType, null=True, blank=True, on_delete=models.SET_NULL)
    occurred_at = models.DateTimeField(db_index=True)
    doc_type = models.CharField(max_length=16, choices=DOC_CHOICES)
    doc_id = models.PositiveIntegerField()
    doc_number = models.CharField(max_length=64, blank=True)
    label = models.CharField(max_length=64, blank=True)
    party = models.CharField(max_length=255, blank=True)
    qty_in = models.DecimalField(max_digits=16, decimal_places=3, default=Decimal('0'))
    qty_out = models.DecimalField(max_digits=16, decimal_places=3, default=Decimal('0'))
    unit_cost = models.DecimalField(max_digits=16, decimal_places=2, default=Decimal('0'))
    amount = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    balance_qty = models.DecimalField(max_digits=16, decimal_places=3, default=Decimal('0'))
    balance_cost = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['occurred_at', 'id']
        indexes = [
            models.Index(fields=['product', 'warehouse', 'occurred_at']),
            models.Index(fields=['doc_type', 'doc_id']),
        ]


# ----- Documents -----

class DocStatus(models.TextChoices):
    DRAFT = 'draft', 'draft'
    PENDING_ACTIVITY = 'pending_activity', 'pending_activity'
    CONFIRMED = 'confirmed', 'confirmed'
    IN_PROGRESS = 'in_progress', 'in_progress'
    CANCELLED = 'cancelled', 'cancelled'


class Receipt(models.Model):
    KIND_EHF = 'ehf'
    KIND_CASH = 'cash'
    KIND_PRODUCTION = 'production'
    KIND_OTHER = 'other'
    KIND_CHOICES = [
        (KIND_EHF, 'ehf'),
        (KIND_CASH, 'cash'),
        (KIND_PRODUCTION, 'production'),
        (KIND_OTHER, 'other'),
    ]

    number = models.CharField(max_length=64, blank=True)
    receipt_date = models.DateField()
    kind = models.CharField(max_length=16, choices=KIND_CHOICES, default=KIND_EHF)
    status = models.CharField(max_length=24, choices=DocStatus.choices, default=DocStatus.DRAFT)
    activity = models.ForeignKey(ActivityType, null=True, blank=True, on_delete=models.SET_NULL)
    counterparty = models.ForeignKey(
        'ehf.Counterparty', null=True, blank=True, on_delete=models.SET_NULL, related_name='tmz_receipts',
    )
    counterparty_name = models.CharField(max_length=255, blank=True)
    stir = models.CharField(max_length=14, blank=True)
    doc_number = models.CharField(max_length=64, blank=True)
    doc_date = models.DateField(null=True, blank=True)
    payment_type = models.CharField(max_length=64, blank=True)
    warehouse = models.ForeignKey(Warehouse, null=True, blank=True, on_delete=models.SET_NULL)
    attachment = models.FileField(upload_to='tmz/receipts/%Y/%m/', blank=True)
    power_of_attorney = models.BooleanField(default=False)
    poa_number = models.CharField(max_length=64, blank=True)
    poa_date = models.DateField(null=True, blank=True)
    poa_pinfl = models.CharField(max_length=14, blank=True)
    poa_name = models.CharField(max_length=255, blank=True)
    vat_offset = models.BooleanField(default=True)
    add_to_cost = models.BooleanField(default=False)
    proportional = models.BooleanField(default=False)
    period_expense = models.BooleanField(default=False)
    note = models.TextField(blank=True)
    total_net = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    total_vat = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    total_gross = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    confirmed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-receipt_date', '-id']

    def __str__(self):
        return self.number or f'Receipt#{self.pk}'


class ReceiptLine(models.Model):
    receipt = models.ForeignKey(Receipt, on_delete=models.CASCADE, related_name='lines')
    product = models.ForeignKey(Nomenclature, on_delete=models.PROTECT)
    warehouse = models.ForeignKey(Warehouse, null=True, blank=True, on_delete=models.SET_NULL)
    qty = models.DecimalField(max_digits=16, decimal_places=3, default=Decimal('0'))
    price = models.DecimalField(max_digits=16, decimal_places=2, default=Decimal('0'))
    delivery = models.DecimalField(max_digits=16, decimal_places=2, default=Decimal('0'))
    vat_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('12'))
    vat_amount = models.DecimalField(max_digits=16, decimal_places=2, default=Decimal('0'))
    total = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    unit_cost = models.DecimalField(max_digits=16, decimal_places=2, default=Decimal('0'))


class ReceiptExtraCost(models.Model):
    ALLOC_VALUE = 'value'
    ALLOC_QTY = 'qty'
    ALLOC_CHOICES = [(ALLOC_VALUE, 'value'), (ALLOC_QTY, 'qty')]

    receipt = models.ForeignKey(Receipt, on_delete=models.CASCADE, related_name='extra_costs')
    cost_type = models.CharField(max_length=64, blank=True)
    counterparty_name = models.CharField(max_length=255, blank=True)
    doc_number = models.CharField(max_length=64, blank=True)
    amount = models.DecimalField(max_digits=16, decimal_places=2, default=Decimal('0'))
    vat_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('12'))
    alloc_method = models.CharField(max_length=8, choices=ALLOC_CHOICES, default=ALLOC_VALUE)


class Issue(models.Model):
    KIND_SALE = 'sale'
    KIND_WRITEOFF = 'writeoff'
    KIND_PRODUCTION = 'production'
    KIND_RETURN = 'return'
    KIND_SHORTAGE = 'shortage'
    KIND_CHOICES = [
        (KIND_SALE, 'sale'),
        (KIND_WRITEOFF, 'writeoff'),
        (KIND_PRODUCTION, 'production'),
        (KIND_RETURN, 'return'),
        (KIND_SHORTAGE, 'shortage'),
    ]

    SALE_EHF = 'ehf'
    SALE_POS = 'pos'
    SALE_CASH = 'cash'
    SALE_CHOICES = [(SALE_EHF, 'ehf'), (SALE_POS, 'pos'), (SALE_CASH, 'cash')]

    GUILTY_FOUND = 'found'
    GUILTY_NONE = 'none'
    GUILTY_CHOICES = [(GUILTY_FOUND, 'found'), (GUILTY_NONE, 'none')]

    number = models.CharField(max_length=64, blank=True)
    issued_at = models.DateTimeField()
    kind = models.CharField(max_length=16, choices=KIND_CHOICES, default=KIND_SALE)
    status = models.CharField(max_length=24, choices=DocStatus.choices, default=DocStatus.DRAFT)
    activity = models.ForeignKey(ActivityType, null=True, blank=True, on_delete=models.SET_NULL)
    warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name='issues')
    counterparty = models.ForeignKey(
        'ehf.Counterparty', null=True, blank=True, on_delete=models.SET_NULL, related_name='tmz_issues',
    )
    counterparty_name = models.CharField(max_length=255, blank=True)
    stir = models.CharField(max_length=14, blank=True)
    contract_number = models.CharField(max_length=64, blank=True)
    sale_type = models.CharField(max_length=8, choices=SALE_CHOICES, blank=True)
    power_of_attorney = models.BooleanField(default=False)
    poa_number = models.CharField(max_length=64, blank=True)
    poa_date = models.DateField(null=True, blank=True)
    poa_pinfl = models.CharField(max_length=14, blank=True)
    poa_name = models.CharField(max_length=255, blank=True)
    writeoff_reason = models.CharField(max_length=64, blank=True)
    commission = models.CharField(max_length=255, blank=True)
    production_shop = models.CharField(max_length=120, blank=True)
    production_receiver = models.CharField(max_length=120, blank=True)
    production_order = models.CharField(max_length=64, blank=True)
    source_receipt = models.ForeignKey(
        Receipt, null=True, blank=True, on_delete=models.SET_NULL, related_name='returns',
    )
    return_reason = models.CharField(max_length=255, blank=True)
    responsible = models.ForeignKey(
        'hr.Employee', null=True, blank=True, on_delete=models.SET_NULL, related_name='tmz_shortages',
    )
    stocktake_ref = models.CharField(max_length=64, blank=True)
    shortage_reason = models.CharField(max_length=255, blank=True)
    mjs_name = models.CharField(max_length=255, blank=True)
    guilty_status = models.CharField(max_length=8, choices=GUILTY_CHOICES, blank=True)
    attachment = models.FileField(upload_to='tmz/issues/%Y/%m/', blank=True)
    note = models.TextField(blank=True)
    ehf_document = models.ForeignKey(
        'ehf.Document', null=True, blank=True, on_delete=models.SET_NULL, related_name='tmz_issues',
    )
    total_cost = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    total_sale = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    total_vat = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    total_profit = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    confirmed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-issued_at', '-id']

    def __str__(self):
        return self.number or f'Issue#{self.pk}'


class IssueLine(models.Model):
    issue = models.ForeignKey(Issue, on_delete=models.CASCADE, related_name='lines')
    product = models.ForeignKey(Nomenclature, on_delete=models.PROTECT)
    qty = models.DecimalField(max_digits=16, decimal_places=3, default=Decimal('0'))
    book_qty = models.DecimalField(max_digits=16, decimal_places=3, default=Decimal('0'))
    actual_qty = models.DecimalField(max_digits=16, decimal_places=3, null=True, blank=True)
    unit_cost = models.DecimalField(max_digits=16, decimal_places=2, default=Decimal('0'))
    markup_pct = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal('0'))
    sale_price = models.DecimalField(max_digits=16, decimal_places=2, default=Decimal('0'))
    delivery = models.DecimalField(max_digits=16, decimal_places=2, default=Decimal('0'))
    vat_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('12'))
    vat_amount = models.DecimalField(max_digits=16, decimal_places=2, default=Decimal('0'))
    total = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    market_price = models.DecimalField(max_digits=16, decimal_places=2, default=Decimal('0'))
    loss_amount = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))


class IssueGuilty(models.Model):
    issue = models.ForeignKey(Issue, on_delete=models.CASCADE, related_name='guilty_parties')
    employee = models.ForeignKey('hr.Employee', null=True, blank=True, on_delete=models.SET_NULL)
    employee_name = models.CharField(max_length=255, blank=True)
    recover_method = models.CharField(max_length=64, blank=True)
    basis_file = models.FileField(upload_to='tmz/guilty/%Y/%m/', blank=True)
    amount = models.DecimalField(max_digits=16, decimal_places=2, default=Decimal('0'))
    share_pct = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal('0'))


class IssueSignatory(models.Model):
    issue = models.ForeignKey(Issue, on_delete=models.CASCADE, related_name='signatories')
    full_name = models.CharField(max_length=255)
    title = models.CharField(max_length=120, blank=True)
    role = models.CharField(max_length=120, blank=True)
    signed = models.BooleanField(default=False)


class WarehouseTransfer(models.Model):
    number = models.CharField(max_length=64, blank=True)
    transferred_at = models.DateTimeField()
    status = models.CharField(max_length=24, choices=DocStatus.choices, default=DocStatus.DRAFT)
    source = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name='transfers_out')
    destination = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name='transfers_in')
    note = models.CharField(max_length=255, blank=True)
    handed_by = models.CharField(max_length=120, blank=True)
    received_by = models.CharField(max_length=120, blank=True)
    total_cost = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    confirmed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-transferred_at', '-id']


class TransferLine(models.Model):
    transfer = models.ForeignKey(WarehouseTransfer, on_delete=models.CASCADE, related_name='lines')
    product = models.ForeignKey(Nomenclature, on_delete=models.PROTECT)
    qty = models.DecimalField(max_digits=16, decimal_places=3, default=Decimal('0'))
    unit_cost = models.DecimalField(max_digits=16, decimal_places=2, default=Decimal('0'))
    total = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))


class Stocktake(models.Model):
    number = models.CharField(max_length=64, blank=True)
    taken_at = models.DateTimeField()
    status = models.CharField(max_length=24, choices=DocStatus.choices, default=DocStatus.DRAFT)
    warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name='stocktakes')
    basis = models.CharField(max_length=255, blank=True)
    chair = models.CharField(max_length=120, blank=True)
    members = models.CharField(max_length=255, blank=True)
    surplus_total = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    shortage_total = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    book_total = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    actual_total = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    confirmed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-taken_at', '-id']


class StocktakeLine(models.Model):
    stocktake = models.ForeignKey(Stocktake, on_delete=models.CASCADE, related_name='lines')
    product = models.ForeignKey(Nomenclature, on_delete=models.PROTECT)
    note = models.CharField(max_length=255, blank=True)
    book_qty = models.DecimalField(max_digits=16, decimal_places=3, default=Decimal('0'))
    actual_qty = models.DecimalField(max_digits=16, decimal_places=3, default=Decimal('0'))
    unit_cost = models.DecimalField(max_digits=16, decimal_places=2, default=Decimal('0'))
    shortage_amount = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    surplus_amount = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    comment = models.CharField(max_length=255, blank=True)


class OpeningBalance(models.Model):
    number = models.CharField(max_length=64, blank=True)
    as_of = models.DateField()
    status = models.CharField(max_length=24, choices=DocStatus.choices, default=DocStatus.DRAFT)
    warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name='openings')
    activity = models.ForeignKey(ActivityType, null=True, blank=True, on_delete=models.SET_NULL)
    note = models.CharField(max_length=255, blank=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class OpeningBalanceLine(models.Model):
    opening = models.ForeignKey(OpeningBalance, on_delete=models.CASCADE, related_name='lines')
    product = models.ForeignKey(Nomenclature, on_delete=models.PROTECT)
    qty = models.DecimalField(max_digits=16, decimal_places=3, default=Decimal('0'))
    unit_cost = models.DecimalField(max_digits=16, decimal_places=2, default=Decimal('0'))
    total = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
