"""Fixed assets, leases, counts, and archive exits."""

from decimal import Decimal

from django.db import models


class FixedAsset(models.Model):
    STATUS_WAREHOUSE = 'warehouse'
    STATUS_ACTIVE = 'active'
    STATUS_CONSERVED = 'conserved'
    STATUS_FINISHED = 'finished'
    STATUS_ARCHIVED = 'archived'
    STATUS_SOLD = 'sold'
    STATUS_FREE = 'free'
    STATUS_UTILIZED = 'utilized'
    STATUS_CHOICES = [
        (STATUS_WAREHOUSE, 'warehouse'),
        (STATUS_ACTIVE, 'active'),
        (STATUS_CONSERVED, 'conserved'),
        (STATUS_FINISHED, 'finished'),
        (STATUS_ARCHIVED, 'archived'),
        (STATUS_SOLD, 'sold'),
        (STATUS_FREE, 'free'),
        (STATUS_UTILIZED, 'utilized'),
    ]

    VAT_CREDIT = 'credit'
    VAT_COST = 'cost'
    VAT_PROP = 'proportional'
    VAT_EXPENSE = 'expense'
    VAT_CHOICES = [
        (VAT_CREDIT, 'credit'),
        (VAT_COST, 'cost'),
        (VAT_PROP, 'proportional'),
        (VAT_EXPENSE, 'expense'),
    ]

    inv_number = models.CharField(max_length=32, unique=True)
    name = models.CharField(max_length=255)
    mxik = models.CharField(max_length=32, blank=True)
    asset_type = models.CharField(max_length=120)
    description = models.CharField(max_length=255, blank=True)
    serial = models.CharField(max_length=120, blank=True)
    gl_account = models.CharField(max_length=16, blank=True)
    accum_account = models.CharField(max_length=16, blank=True)
    expense_account = models.CharField(max_length=16, blank=True)
    source = models.CharField(max_length=120, blank=True)
    doc_number = models.CharField(max_length=64, blank=True)
    doc_date = models.DateField(null=True, blank=True)
    supplier = models.CharField(max_length=255, blank=True)
    purchase_net = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    vat_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('12'))
    vat_amount = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    vat_mode = models.CharField(max_length=16, choices=VAT_CHOICES, default=VAT_CREDIT)
    credit_percent = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('100'))
    extra_total = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    purchase_cost = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    modernization_total = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    gross_value = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    accumulated = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    residual = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    annual_rate = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal('0'))
    life_months = models.PositiveIntegerField(default=0)
    remaining_months = models.PositiveIntegerField(default=0)
    method = models.CharField(max_length=64, default='To‘g‘ri chiziqli')
    department = models.CharField(max_length=120, blank=True)
    mol_name = models.CharField(max_length=120, blank=True)
    warehouse = models.ForeignKey(
        'inventory.Warehouse', null=True, blank=True, on_delete=models.SET_NULL, related_name='fixed_assets',
    )
    purchase_date = models.DateField(null=True, blank=True)
    commissioned_on = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_WAREHOUSE)
    attachment = models.FileField(upload_to='assets/%Y/%m/', blank=True)
    archive_act = models.CharField(max_length=64, blank=True)
    archive_date = models.DateField(null=True, blank=True)
    assessed_value = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['inv_number']

    def __str__(self):
        return f'{self.inv_number} {self.name}'

    @property
    def in_operation(self):
        return self.status in (self.STATUS_ACTIVE, self.STATUS_CONSERVED, self.STATUS_FINISHED)

    @property
    def in_archive(self):
        return self.status == self.STATUS_ARCHIVED


class ExtraCost(models.Model):
    asset = models.ForeignKey(FixedAsset, on_delete=models.CASCADE, related_name='extra_costs')
    cost_type = models.CharField(max_length=255)
    doc_number = models.CharField(max_length=64, blank=True)
    doc_date = models.DateField(null=True, blank=True)
    amount_net = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    vat_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0'))
    vat_amount = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    vat_credited = models.BooleanField(default=True)
    added_to_cost = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))


class Modernization(models.Model):
    asset = models.ForeignKey(FixedAsset, on_delete=models.CASCADE, related_name='modernizations')
    event_date = models.DateField()
    name = models.CharField(max_length=255, blank=True)
    amount = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    added_months = models.PositiveIntegerField(default=0)
    act_number = models.CharField(max_length=64, blank=True)
    act_date = models.DateField(null=True, blank=True)
    confirmed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)


class DepreciationEntry(models.Model):
    asset = models.ForeignKey(FixedAsset, on_delete=models.CASCADE, related_name='depreciation_entries')
    year = models.PositiveSmallIntegerField()
    month = models.PositiveSmallIntegerField()
    amount = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    opening_residual = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    opening_accumulated = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    opening_remaining = models.PositiveIntegerField(default=0)
    posted = models.BooleanField(default=False)

    class Meta:
        unique_together = [('asset', 'year', 'month')]
        ordering = ['year', 'month']


class ConservationEvent(models.Model):
    ACTION_START = 'start'
    ACTION_RETURN = 'return'
    asset = models.ForeignKey(FixedAsset, on_delete=models.CASCADE, related_name='conservation_events')
    event_date = models.DateField()
    action = models.CharField(max_length=12)
    order_number = models.CharField(max_length=64)
    reason = models.CharField(max_length=255)


class AssetMovement(models.Model):
    KIND_TRANSFER = 'transfer'
    KIND_WRITEOFF = 'writeoff'
    asset = models.ForeignKey(FixedAsset, on_delete=models.CASCADE, related_name='movements')
    kind = models.CharField(max_length=16)
    event_date = models.DateField()
    disposal_type = models.CharField(max_length=64, blank=True)
    reason = models.CharField(max_length=255, blank=True)
    act_number = models.CharField(max_length=64, blank=True)
    act_date = models.DateField(null=True, blank=True)
    assessed_value = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    from_department = models.CharField(max_length=120, blank=True)
    to_department = models.CharField(max_length=120, blank=True)
    from_person = models.CharField(max_length=120, blank=True)
    to_person = models.CharField(max_length=120, blank=True)


class LeaseContract(models.Model):
    LESSOR_COMPANY = 'company'
    LESSOR_YATT = 'yatt'
    LESSOR_PERSON = 'person'
    STATUS_ACTIVE = 'active'
    STATUS_CLOSED = 'closed'

    number = models.CharField(max_length=32, unique=True)
    contract_date = models.DateField()
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    indefinite = models.BooleanField(default=False)
    lease_type = models.CharField(max_length=64, default='Operativ ijara (001)')
    e_status = models.CharField(max_length=64, blank=True)
    e_id = models.CharField(max_length=64, blank=True)
    lessor_type = models.CharField(max_length=16, default=LESSOR_COMPANY)
    lessor_name = models.CharField(max_length=255)
    tax_id = models.CharField(max_length=20, blank=True)
    account = models.CharField(max_length=64, blank=True)
    mfo = models.CharField(max_length=16, blank=True)
    certificate = models.CharField(max_length=64, blank=True)
    vat_payer = models.BooleanField(default=False)
    property_type = models.CharField(max_length=64)
    mxik = models.CharField(max_length=32, blank=True)
    property_name = models.CharField(max_length=255, blank=True)
    property_data = models.JSONField(default=dict, blank=True)
    department = models.CharField(max_length=120, blank=True)
    mol_name = models.CharField(max_length=120, blank=True)
    free_use = models.BooleanField(default=False)
    monthly_amount = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    vat_included = models.BooleanField(default=False)
    calc_mode = models.CharField(max_length=16, default='brutto')
    period = models.CharField(max_length=32, default='Oylik')
    tax_kind = models.CharField(max_length=16, blank=True)
    tax_amount = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    payable = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    status = models.CharField(max_length=16, default=STATUS_ACTIVE)
    attachment = models.FileField(upload_to='assets/leases/%Y/%m/', blank=True)

    class Meta:
        ordering = ['number']


class AssetCount(models.Model):
    STATUS_OPEN = 'open'
    STATUS_CONFIRMED = 'confirmed'
    STATUS_CANCELLED = 'cancelled'

    number = models.CharField(max_length=32, unique=True)
    counted_at = models.DateTimeField()
    order_ref = models.CharField(max_length=64, blank=True)
    chair = models.CharField(max_length=120, blank=True)
    members = models.CharField(max_length=255, blank=True)
    method = models.CharField(max_length=64, default='Oddiy inventarizatsiya')
    departments = models.CharField(max_length=255, blank=True)
    mol_names = models.CharField(max_length=255, blank=True)
    blind = models.BooleanField(default=False)
    book_total = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    actual_total = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    difference = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    reason = models.CharField(max_length=255, blank=True)
    guilty = models.CharField(max_length=120, blank=True)
    status = models.CharField(max_length=16, default=STATUS_OPEN)
    attachment = models.FileField(upload_to='assets/counts/%Y/%m/', blank=True)

    class Meta:
        ordering = ['-counted_at', '-id']


class AssetCountLine(models.Model):
    count = models.ForeignKey(AssetCount, on_delete=models.CASCADE, related_name='lines')
    inv_number = models.CharField(max_length=32)
    name = models.CharField(max_length=255)
    mxik = models.CharField(max_length=32, blank=True)
    department = models.CharField(max_length=120, blank=True)
    unit = models.CharField(max_length=32, default='dona')
    book_qty = models.DecimalField(max_digits=12, decimal_places=3, default=Decimal('1'))
    book_amount = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    actual_qty = models.DecimalField(max_digits=12, decimal_places=3, default=Decimal('0'))
    actual_amount = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    difference = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    reason = models.CharField(max_length=255, blank=True)
    responsible = models.CharField(max_length=120, blank=True)
    condition = models.CharField(max_length=32, default='Yaxshi')


class ArchiveExit(models.Model):
    KIND_SALE = 'sale'
    KIND_FREE = 'free'
    KIND_RETURN = 'return'
    KIND_UTIL = 'util'
    STATUS_DRAFT = 'draft'
    STATUS_CONFIRMED = 'confirmed'

    asset = models.ForeignKey(FixedAsset, on_delete=models.CASCADE, related_name='archive_exits')
    kind = models.CharField(max_length=12)
    status = models.CharField(max_length=16, default=STATUS_DRAFT)
    payload = models.JSONField(default=dict, blank=True)
    amount = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    profit = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    contract_state = models.CharField(max_length=32, default='Yaratilmagan')
    ehf_state = models.CharField(max_length=32, default='Yaratilmagan')
    poa_state = models.CharField(max_length=32, default='Yaratilmagan')
    posted = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = [('asset', 'kind')]


class ArchiveLine(models.Model):
    exit = models.ForeignKey(ArchiveExit, on_delete=models.CASCADE, related_name='lines')
    name = models.CharField(max_length=255)
    mxik = models.CharField(max_length=32, blank=True)
    unit = models.CharField(max_length=32, default='dona')
    qty = models.DecimalField(max_digits=12, decimal_places=3, default=Decimal('0'))
    price = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    total = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))


class Posting(models.Model):
    asset = models.ForeignKey(FixedAsset, null=True, blank=True, on_delete=models.SET_NULL, related_name='postings')
    kind = models.CharField(max_length=32)
    event_date = models.DateField()
    debit = models.CharField(max_length=16, blank=True)
    credit = models.CharField(max_length=16, blank=True)
    amount = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    note = models.CharField(max_length=255, blank=True)
    correction = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-event_date', '-id']
