"""Solishtirma dalolatnoma: counterparties, contracts, invoices, payments, taxes."""

from decimal import Decimal

from django.db import models

from ehf.models import Counterparty, Document

SIDE_DEBIT = 'debitor'
SIDE_CREDIT = 'kreditor'
SIDE_CHOICES = [(SIDE_DEBIT, 'Debitor'), (SIDE_CREDIT, 'Kreditor')]

MONEY = dict(max_digits=18, decimal_places=2, default=Decimal('0'))


class ReconProfile(models.Model):
    """Reconciliation fields for an EHF counterparty. Name, STIR, phone, MFO, account stay on the EHF row."""

    RESIDENT = 'resident'
    NONRESIDENT = 'nonresident'

    counterparty = models.OneToOneField(Counterparty, on_delete=models.CASCADE, related_name='recon')
    residency = models.CharField(max_length=16, default=RESIDENT)
    country = models.CharField(max_length=80, default='O‘zbekiston')
    foreign_id = models.CharField(max_length=40, blank=True)
    director = models.CharField(max_length=160, blank=True)
    kind = models.CharField(max_length=40, default='Yuridik shaxs')
    swift = models.CharField(max_length=16, blank=True)

    class Meta:
        ordering = ['counterparty__name']

    def __str__(self):
        return self.counterparty.name

    @property
    def name(self):
        return self.counterparty.name

    @property
    def stir(self):
        return self.counterparty.stir

    @property
    def id_label(self):
        if self.residency == self.NONRESIDENT:
            return self.foreign_id
        return self.counterparty.stir


class CounterpartyPhone(models.Model):
    profile = models.ForeignKey(ReconProfile, on_delete=models.CASCADE, related_name='phones')
    number = models.CharField(max_length=32)
    is_primary = models.BooleanField(default=False)

    class Meta:
        ordering = ['-is_primary', 'id']


class Contract(models.Model):
    counterparty = models.ForeignKey(Counterparty, on_delete=models.CASCADE, related_name='recon_contracts')
    number = models.CharField(max_length=64)
    date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    kind = models.CharField(max_length=64, default='Tovar yetkazib berish')
    amount = models.DecimalField(**MONEY)
    currency = models.CharField(max_length=8, default='UZS')
    rate = models.DecimalField(max_digits=14, decimal_places=4, default=Decimal('1'))
    payment_term_days = models.PositiveSmallIntegerField(default=10)
    file = models.FileField(upload_to='recon/contracts/%Y/%m/', blank=True)
    closed = models.BooleanField(default=False)

    class Meta:
        ordering = ['-date', '-id']
        unique_together = [('counterparty', 'number')]

    def __str__(self):
        return self.number

    def is_active(self, today):
        return not self.closed and (self.end_date is None or self.end_date >= today)

    @property
    def amount_uzs(self):
        return (self.amount * (self.rate or Decimal('1'))).quantize(Decimal('0.01'))


class Invoice(models.Model):
    counterparty = models.ForeignKey(Counterparty, on_delete=models.CASCADE, related_name='recon_invoices')
    contract = models.ForeignKey(Contract, on_delete=models.SET_NULL, null=True, blank=True, related_name='invoices')
    side = models.CharField(max_length=8, choices=SIDE_CHOICES, default=SIDE_DEBIT)
    number = models.CharField(max_length=64)
    date = models.DateField()
    due_date = models.DateField(null=True, blank=True)
    amount = models.DecimalField(**MONEY)
    paid_before = models.DecimalField(**MONEY)
    opening = models.BooleanField(default=False)
    ehf_document = models.OneToOneField(Document, on_delete=models.SET_NULL, null=True, blank=True, related_name='recon_invoice')

    class Meta:
        ordering = ['date', 'id']

    def __str__(self):
        return self.number


class BankStatement(models.Model):
    account = models.CharField(max_length=32, blank=True)
    period_from = models.DateField(null=True, blank=True)
    period_to = models.DateField()
    file_name = models.CharField(max_length=255, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-period_to', '-id']


class BankLine(models.Model):
    statement = models.ForeignKey(BankStatement, on_delete=models.CASCADE, related_name='lines')
    date = models.DateField()
    doc_number = models.CharField(max_length=64, blank=True)
    counterparty_name = models.CharField(max_length=255, blank=True)
    stir = models.CharField(max_length=20, blank=True)
    contract_number = models.CharField(max_length=64, blank=True)
    invoice_number = models.CharField(max_length=64, blank=True)
    incoming = models.DecimalField(**MONEY)
    outgoing = models.DecimalField(**MONEY)
    purpose = models.CharField(max_length=500, blank=True)
    tax_code = models.CharField(max_length=16, blank=True)

    class Meta:
        ordering = ['date', 'id']

    @property
    def amount(self):
        return self.incoming or self.outgoing

    @property
    def side(self):
        # Money received from a counterparty settles what they owe us (Debitor).
        return SIDE_DEBIT if self.incoming else SIDE_CREDIT


class TaxType(models.Model):
    name = models.CharField(max_length=120)
    code = models.CharField(max_length=16, unique=True)

    class Meta:
        ordering = ['code']

    def __str__(self):
        return self.name


class TaxDocument(models.Model):
    KIND_REPORT = 'Soliq hisoboti'
    KIND_RECALC = 'Qayta hisoblash'

    tax_type = models.ForeignKey(TaxType, on_delete=models.CASCADE, related_name='documents')
    number = models.CharField(max_length=64)
    date = models.DateField()
    kind = models.CharField(max_length=40, default=KIND_REPORT)
    assessed = models.DecimalField(**MONEY)
    paid_before = models.DecimalField(**MONEY)
    opening = models.BooleanField(default=False)
    opening_side = models.CharField(max_length=8, choices=SIDE_CHOICES, blank=True)

    class Meta:
        ordering = ['date', 'id']
        unique_together = [('tax_type', 'number')]

    def __str__(self):
        return self.number


class OpeningBatch(models.Model):
    date = models.DateField()
    subject = models.CharField(max_length=16)
    created_at = models.DateTimeField(auto_now_add=True)
