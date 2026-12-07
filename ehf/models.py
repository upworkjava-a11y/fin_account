import uuid
from decimal import Decimal

from django.db import models
from django.db.models import Sum


class Counterparty(models.Model):
    name = models.CharField(max_length=255)
    stir = models.CharField(max_length=14, unique=True)
    phone = models.CharField(max_length=32, blank=True)
    address = models.CharField(max_length=255, blank=True)
    bank_name = models.CharField(max_length=255, blank=True)
    mfo = models.CharField(max_length=16, blank=True)
    account = models.CharField(max_length=32, blank=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f'{self.name} ({self.stir})'


class Document(models.Model):
    DIR_IN = 'in'
    DIR_OUT = 'out'
    DIRECTION_CHOICES = [(DIR_IN, 'in'), (DIR_OUT, 'out')]

    KIND_INVOICE = 'invoice'
    KIND_ACT = 'act'
    KIND_POWER = 'power'
    KIND_TTN = 'ttn'
    KIND_HYBRID = 'hybrid'
    KIND_FREE = 'free'
    KIND_CHOICES = [
        (KIND_INVOICE, 'invoice'),
        (KIND_ACT, 'act'),
        (KIND_POWER, 'power'),
        (KIND_TTN, 'ttn'),
        (KIND_HYBRID, 'hybrid'),
        (KIND_FREE, 'free'),
    ]

    ST_DRAFT = 'draft'
    ST_WAIT_SELF = 'wait_self'
    ST_WAIT_PARTNER = 'wait_partner'
    ST_WAIT_AGENT = 'wait_agent'
    ST_SIGNED = 'signed'
    ST_REJECTED = 'rejected'
    ST_CANCELLED = 'cancelled'
    STATUS_CHOICES = [
        (ST_DRAFT, 'draft'),
        (ST_WAIT_SELF, 'wait_self'),
        (ST_WAIT_PARTNER, 'wait_partner'),
        (ST_WAIT_AGENT, 'wait_agent'),
        (ST_SIGNED, 'signed'),
        (ST_REJECTED, 'rejected'),
        (ST_CANCELLED, 'cancelled'),
    ]

    RISK_LOW = 'low'
    RISK_UNKNOWN = 'unknown'

    direction = models.CharField(max_length=8, choices=DIRECTION_CHOICES, default=DIR_OUT)
    kind = models.CharField(max_length=16, choices=KIND_CHOICES, default=KIND_INVOICE)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=ST_DRAFT)
    is_draft = models.BooleanField(default=False)
    trusted = models.BooleanField(default=False)
    risk = models.CharField(max_length=16, default=RISK_LOW)

    number = models.CharField(max_length=64, blank=True)
    doc_date = models.DateField(null=True, blank=True)
    contract_number = models.CharField(max_length=64, blank=True)
    contract_date = models.DateField(null=True, blank=True)

    counterparty = models.ForeignKey(
        Counterparty, null=True, blank=True, on_delete=models.SET_NULL, related_name='documents',
    )
    counterparty_name = models.CharField(max_length=255, blank=True)
    stir = models.CharField(max_length=14, blank=True)
    phone = models.CharField(max_length=32, blank=True)
    buyer_address = models.CharField(max_length=255, blank=True)
    buyer_bank = models.CharField(max_length=255, blank=True)
    buyer_mfo = models.CharField(max_length=16, blank=True)
    buyer_account = models.CharField(max_length=32, blank=True)

    seller_name = models.CharField(max_length=255, blank=True)
    seller_stir = models.CharField(max_length=14, blank=True)
    seller_address = models.CharField(max_length=255, blank=True)
    seller_bank = models.CharField(max_length=255, blank=True)
    seller_mfo = models.CharField(max_length=16, blank=True)
    seller_account = models.CharField(max_length=32, blank=True)

    amount_wo_vat = models.DecimalField(max_digits=16, decimal_places=2, default=Decimal('0'))
    vat_amount = models.DecimalField(max_digits=16, decimal_places=2, default=Decimal('0'))
    amount_with_vat = models.DecimalField(max_digits=16, decimal_places=2, default=Decimal('0'))

    factoring = models.BooleanField(default=False)
    unilateral = models.BooleanField(default=False)
    intermediary = models.BooleanField(default=False)
    vat_exempt = models.BooleanField(default=False)
    marked = models.BooleanField(default=False)
    unpaid = models.BooleanField(default=False)

    transport_note = models.TextField(blank=True)
    note = models.TextField(blank=True)
    attachment = models.FileField(upload_to='ehf/%Y/%m/', blank=True)
    roaming_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at', '-id']

    def __str__(self):
        return self.number or f'#{self.pk}'

    def recalculate(self):
        net = Decimal('0')
        vat = Decimal('0')
        gross = Decimal('0')
        for line in self.lines.all():
            net += line.line_net
            vat += line.line_vat
            gross += line.line_gross
        if self.lines.exists():
            self.amount_wo_vat = net
            self.vat_amount = vat
            self.amount_with_vat = gross

    @property
    def roaming_short(self):
        return str(self.roaming_id)[:8] + '…'


class DocumentLine(models.Model):
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name='lines')
    position = models.PositiveSmallIntegerField(default=1)
    name = models.CharField(max_length=255, blank=True)
    unit = models.CharField(max_length=32, blank=True)
    qty = models.DecimalField(max_digits=14, decimal_places=3, default=Decimal('0'))
    price = models.DecimalField(max_digits=16, decimal_places=2, default=Decimal('0'))
    vat_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('12'))

    class Meta:
        ordering = ['position', 'id']

    @property
    def line_net(self):
        return (self.qty * self.price).quantize(Decimal('0.01'))

    @property
    def line_vat(self):
        if self.document.vat_exempt:
            return Decimal('0.00')
        return (self.line_net * self.vat_rate / Decimal('100')).quantize(Decimal('0.01'))

    @property
    def line_gross(self):
        return self.line_net + self.line_vat


class ExcelUpload(models.Model):
    kind = models.CharField(max_length=16)
    original_name = models.CharField(max_length=255, blank=True)
    file = models.FileField(upload_to='ehf/excel/%Y/%m/', blank=True)
    created_count = models.PositiveIntegerField(default=0)
    skipped_count = models.PositiveIntegerField(default=0)
    message = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


class LedgerEntry(models.Model):
    amount = models.DecimalField(max_digits=16, decimal_places=2)
    service_code = models.CharField(max_length=32)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    @classmethod
    def balance(cls):
        total = cls.objects.aggregate(s=Sum('amount'))['s']
        return total or Decimal('0.00')


class SavedCard(models.Model):
    KIND_PERSONAL = 'personal'
    KIND_CORPORATE = 'corporate'
    brand = models.CharField(max_length=32, blank=True)
    last4 = models.CharField(max_length=4)
    kind = models.CharField(max_length=16, default=KIND_PERSONAL)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        brand = self.brand or 'Card'
        return f'{brand} •••• {self.last4}'
