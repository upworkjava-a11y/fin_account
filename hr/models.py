import uuid
from decimal import Decimal

from django.db import models


class Department(models.Model):
    parent = models.ForeignKey(
        'self',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='children',
    )
    name_uz = models.CharField(max_length=255)
    name_ru = models.CharField(max_length=255, blank=True)
    is_none = models.BooleanField(default=False)
    sort_order = models.PositiveIntegerField(default=0)
    closed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['sort_order', 'id']

    def __str__(self):
        return self.name_uz

    @property
    def employee_count(self):
        """Active staff on this node (occupied seats). Used by hiring rules."""
        return self.workplaces.filter(closed_at__isnull=True, status=Workplace.STATUS_OCCUPIED).count()

    @property
    def seat_count(self):
        """Open workplaces on this node (occupied + vacant). Closed seats are excluded."""
        return self.workplaces.filter(closed_at__isnull=True).count()

    @property
    def vacant_count(self):
        return self.workplaces.filter(closed_at__isnull=True, status=Workplace.STATUS_VACANT).count()

    def display_name(self, lang='uz'):
        if lang == 'ru' and self.name_ru:
            return self.name_ru
        return self.name_uz

    @property
    def can_close(self):
        """Close when this node and every open descendant have zero active employees."""
        if self.is_none or self.closed_at:
            return False
        from .org import tree_active_count
        return tree_active_count(self) == 0


class Workplace(models.Model):
    STATUS_VACANT = 'vacant'
    STATUS_OCCUPIED = 'occupied'
    STATUS_CHOICES = [
        (STATUS_VACANT, 'Vakant'),
        (STATUS_OCCUPIED, 'Band'),
    ]
    SALARY_AMOUNT = 'amount'
    SALARY_STAFF = 'staff_table'
    SALARY_CHOICES = [
        (SALARY_AMOUNT, 'Oklad'),
        (SALARY_STAFF, 'Shtat jadvali'),
    ]

    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name='workplaces')
    classifier_title = models.CharField(max_length=255)
    title_uz = models.CharField(max_length=255)
    stavka = models.DecimalField(max_digits=4, decimal_places=2, default=Decimal('1.00'))
    salary_mode = models.CharField(max_length=20, choices=SALARY_CHOICES, default=SALARY_AMOUNT)
    salary_amount = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_VACANT)
    closed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['id']

    def __str__(self):
        return f'{self.title_uz} ({self.get_status_display()})'

    @property
    def salary_display(self):
        if self.salary_mode == self.SALARY_STAFF:
            return 'Shtat jadvaliga muvofiq'
        if self.salary_amount is None:
            return '—'
        return f'{self.salary_amount:,.0f}'.replace(',', ' ') + ' so‘m'

    @property
    def draft(self):
        """Saved unfinished hiring for this seat (None if there is none)."""
        try:
            return self.hire_draft
        except HireDraft.DoesNotExist:
            return None

    @property
    def stavka_display(self):
        return f'{self.stavka:.2f}'.replace('.', ',')

    @property
    def employee(self):
        """Currently active employee on this seat (None when vacant)."""
        cache = getattr(self, '_prefetched_objects_cache', {}).get('staff')
        items = cache if cache is not None else self.staff.all()
        for item in items:
            if item.status == Employee.STATUS_ACTIVE:
                return item
        return None


class Employee(models.Model):
    CITIZEN_UZ = 'uz'
    CITIZEN_FOREIGN = 'foreign'
    CITIZEN_CHOICES = [
        (CITIZEN_UZ, "O'zbekiston Respublikasi fuqarosi"),
        (CITIZEN_FOREIGN, "Chet el fuqarosi / Fuqaroligi bo'lmagan shaxs"),
    ]
    FOREIGN_STATELESS = 'stateless'
    FOREIGN_RESIDENT = 'resident'
    FOREIGN_NONRESIDENT = 'nonresident'
    FOREIGN_CHOICES = [
        (FOREIGN_STATELESS, "Fuqaroligi bo'lmagan shaxs"),
        (FOREIGN_RESIDENT, "Yashash uchun ruxsatnomasi mavjud chet el fuqarosi (O'zbekiston rezidenti)"),
        (FOREIGN_NONRESIDENT, "Chet el fuqarosi (O'zbekiston norezidenti)"),
    ]
    GENDER_M = 'male'
    GENDER_F = 'female'
    GENDER_CHOICES = [
        (GENDER_M, 'Erkak'),
        (GENDER_F, 'Ayol'),
    ]
    STATUS_ACTIVE = 'active'
    STATUS_DISMISSED = 'dismissed'
    STATUS_CHOICES = [
        (STATUS_ACTIVE, 'Aktiv'),
        (STATUS_DISMISSED, "Ishdan bo'shagan"),
    ]

    workplace = models.ForeignKey(Workplace, on_delete=models.CASCADE, related_name='staff')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_ACTIVE)
    dismissed_at = models.DateField(null=True, blank=True)
    dismissal_reason = models.TextField(blank=True)
    dismissal_order_number = models.CharField(max_length=64, blank=True)
    dismissal_order_date = models.DateField(null=True, blank=True)
    citizenship = models.CharField(max_length=20, choices=CITIZEN_CHOICES, default=CITIZEN_UZ)
    foreign_status = models.CharField(max_length=20, choices=FOREIGN_CHOICES, blank=True)
    country = models.CharField(max_length=120, blank=True)
    address = models.TextField(blank=True)
    email = models.CharField(max_length=120, blank=True)
    passport_series = models.CharField(max_length=10, blank=True)
    passport_number = models.CharField(max_length=20, blank=True)
    pinfl = models.CharField(max_length=14, blank=True, db_index=True)
    last_name = models.CharField(max_length=120)
    first_name = models.CharField(max_length=120)
    middle_name = models.CharField(max_length=120, blank=True)
    birth_date = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, blank=True)
    phone = models.CharField(max_length=32, blank=True)
    hired_at = models.DateField(null=True, blank=True)
    # Months of insurance tenure before hire (feeds sick-leave calc / Xodim ma'lumoti).
    insurance_tenure_months = models.PositiveIntegerField(default=0)
    # Unique payroll "Tabel raqami"; assigned at hire (next free number), kept on re-hire.
    tabel_number = models.PositiveIntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['last_name', 'first_name']
        constraints = [
            models.UniqueConstraint(
                fields=['tabel_number'],
                condition=models.Q(tabel_number__isnull=False),
                name='hr_employee_unique_tabel_number',
            ),
            models.UniqueConstraint(
                fields=['pinfl'],
                condition=models.Q(status='active') & ~models.Q(pinfl=''),
                name='hr_employee_unique_active_pinfl',
            ),
        ]

    def __str__(self):
        return self.full_name

    @classmethod
    def next_tabel_number(cls) -> int:
        top = cls.objects.exclude(tabel_number__isnull=True).aggregate(m=models.Max('tabel_number'))['m']
        return (top or 0) + 1

    def save(self, *args, **kwargs):
        if self.tabel_number is None:
            self.tabel_number = Employee.next_tabel_number()
            update_fields = kwargs.get('update_fields')
            if update_fields is not None:
                kwargs['update_fields'] = list(update_fields) + ['tabel_number']
        super().save(*args, **kwargs)

    @property
    def full_name(self):
        parts = [self.last_name, self.first_name, self.middle_name]
        return ' '.join(p for p in parts if p).strip()

    @property
    def fio_short(self):
        return f'{self.last_name} {self.first_name}'.strip()

    @property
    def is_active(self):
        return self.status == self.STATUS_ACTIVE

    @property
    def passport_full(self):
        return f'{self.passport_series}{self.passport_number}'.strip()

    @property
    def current_contract(self):
        return self.contracts.order_by('-created_at', '-id').first()


class LaborContract(models.Model):
    MODE_PAPER = 'paper'
    MODE_ELECTRONIC = 'electronic'
    MODE_CHOICES = [
        (MODE_PAPER, "Qog'oz"),
        (MODE_ELECTRONIC, 'Elektron'),
    ]
    TYPE_MAIN = 'main'
    TYPE_EXTERNAL = 'external'
    TYPE_CHOICES = [
        (TYPE_MAIN, 'Asosiy ish bo‘yicha'),
        (TYPE_EXTERNAL, 'Tashqi o‘rindoshlik bo‘yicha'),
    ]

    workplace = models.ForeignKey(Workplace, on_delete=models.CASCADE, related_name='contracts')
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='contracts')
    mode = models.CharField(max_length=20, choices=MODE_CHOICES)
    form_type = models.PositiveSmallIntegerField(null=True, blank=True)
    contract_number = models.CharField(max_length=64, blank=True)
    contract_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    indefinite = models.BooleanField(default=False)
    contract_type = models.CharField(max_length=20, choices=TYPE_CHOICES, blank=True)
    start_date = models.DateField(null=True, blank=True)
    stavka = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    order_number = models.CharField(max_length=64, blank=True)
    order_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=32, default='active')
    data = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


class EmployeeDocument(models.Model):
    KIND_CONTRACT = 'contract'
    KIND_ORDER_HIRE = 'order_hire'
    KIND_ORDER_DISMISS = 'order_dismiss'
    KIND_UPLOAD = 'upload'
    KIND_CHOICES = [
        (KIND_CONTRACT, 'Mehnat shartnomasi'),
        (KIND_ORDER_HIRE, 'Ishga qabul qilish buyrug‘i'),
        (KIND_ORDER_DISMISS, 'Ishdan bo‘shatish buyrug‘i'),
        (KIND_UPLOAD, 'Yuklangan hujjat'),
    ]

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='documents')
    kind = models.CharField(max_length=20, choices=KIND_CHOICES, default=KIND_UPLOAD)
    title = models.CharField(max_length=255)
    doc_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=64, blank=True)
    number = models.CharField(max_length=64, blank=True)
    file = models.FileField(upload_to='hr_docs/%Y/%m/', blank=True)
    blocks = models.JSONField(default=list, blank=True)
    token = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-id']

    def __str__(self):
        return self.title

    @property
    def is_generated(self):
        return self.kind != self.KIND_UPLOAD


class HrOrder(models.Model):
    number = models.CharField(max_length=64)
    date = models.DateField()
    employee_name = models.CharField(max_length=255)
    order_type = models.CharField(max_length=120)
    status = models.CharField(max_length=64, default='Yuborilgan')
    workplace = models.ForeignKey(
        Workplace,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='orders',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date', '-id']

    def __str__(self):
        return f'{self.number} — {self.employee_name}'


def _seat(department, *, title, stavka, salary_mode, salary_amount=None, status):
    existing = Workplace.objects.filter(department=department, title_uz=title).first()
    if existing:
        return existing
    return Workplace.objects.create(
        department=department,
        classifier_title=title,
        title_uz=title,
        stavka=Decimal(stavka),
        salary_mode=salary_mode,
        salary_amount=salary_amount,
        status=status,
    )


def _employee(workplace, **kwargs):
    existing = Employee.objects.filter(workplace=workplace).first()
    if existing:
        return existing
    return Employee.objects.create(workplace=workplace, **kwargs)


class HireDraft(models.Model):
    """Unfinished hiring (candidate data + electronic-contract wizard) saved by "Qoralama saqlash"."""

    workplace = models.OneToOneField(Workplace, on_delete=models.CASCADE, related_name='hire_draft')
    candidate = models.JSONField(default=dict, blank=True)
    contract_draft = models.JSONField(default=dict, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']

    @property
    def has_contract_draft(self):
        return bool(self.contract_draft)

    def __str__(self):
        return f'Draft for workplace {self.workplace_id}'


# ---- Payroll / tabel (HR3) -------------------------------------------------

class PayrollMonthCalendar(models.Model):
    """Production-calendar numbers for a year/month (extra rest days are manual)."""

    year = models.PositiveIntegerField()
    month = models.PositiveSmallIntegerField()
    extra_rest_5 = models.PositiveSmallIntegerField(default=0)
    extra_rest_6 = models.PositiveSmallIntegerField(default=0)
    # Concrete day numbers marked as extra rest (e.g. [31] for 31-Dec).
    extra_days_5 = models.JSONField(default=list, blank=True)
    extra_days_6 = models.JSONField(default=list, blank=True)
    note = models.CharField(max_length=255, blank=True)
    # "Korxonada shu oyda ish bo'lmadi": every Tabel row becomes 0 (manual values are kept, not overwritten).
    no_work = models.BooleanField(default=False)

    class Meta:
        unique_together = [('year', 'month')]
        ordering = ['-year', '-month']

    def __str__(self):
        return f'{self.year}-{self.month:02d}'

    def sync_extra_counts(self):
        days5 = sorted({int(d) for d in (self.extra_days_5 or []) if str(d).isdigit() or isinstance(d, int)})
        days6 = sorted({int(d) for d in (self.extra_days_6 or []) if str(d).isdigit() or isinstance(d, int)})
        self.extra_days_5 = days5
        self.extra_days_6 = days6
        self.extra_rest_5 = len(days5)
        self.extra_rest_6 = len(days6)


class HrFlag(models.Model):
    """One-time markers (demo seed already applied, and similar)."""

    key = models.CharField(max_length=64, unique=True)
    value = models.CharField(max_length=255, blank=True)

    def __str__(self):
        return self.key


class ProductionCalendarDay(models.Model):
    """Official production-calendar day (holiday, moved day off or a worked weekend).

    Years with no rows have no automatic days: only weekends plus manual extra days count.
    """

    HOLIDAY = 'holiday'
    EXTRA_OFF = 'extra_off'
    MOVED_OFF = 'moved_off'
    WORKED_WEEKEND = 'worked_weekend'
    KIND_CHOICES = [
        (HOLIDAY, 'Bayram'),
        (EXTRA_OFF, 'Qo‘shimcha dam olish'),
        (MOVED_OFF, 'Ko‘chirilgan dam olish'),
        (WORKED_WEEKEND, 'Ish kuni (dam olish ko‘chirilgan)'),
    ]
    OFF_KINDS = (HOLIDAY, EXTRA_OFF, MOVED_OFF)
    APPLIES_CHOICES = [('all', 'Hammasi'), ('5', '5 kunlik'), ('6', '6 kunlik')]

    date = models.DateField()
    kind = models.CharField(max_length=16, choices=KIND_CHOICES, default=HOLIDAY)
    applies_to = models.CharField(max_length=3, choices=APPLIES_CHOICES, default='all')
    name_uz = models.CharField(max_length=160, blank=True)
    source = models.CharField(max_length=160, blank=True)

    class Meta:
        unique_together = [('date', 'kind', 'applies_to')]
        ordering = ['date', 'applies_to']

    def __str__(self):
        return f'{self.date} {self.kind} ({self.applies_to})'


class EmployeeMonthSnapshot(models.Model):
    """Frozen Xodim ma'lumoti row for a payroll month (later card edits do not rewrite)."""

    WORK_TIME = '1'
    WORK_PIECE = '2'
    WORK_DAY = '3'
    WORK_CHOICES = [
        (WORK_TIME, '1-Vaqtbay'),
        (WORK_PIECE, '2-Ishbay'),
        (WORK_DAY, '3-Kunlik'),
    ]
    WEEK_5 = '5'
    WEEK_6 = '6'
    WEEK_CHOICES = [(WEEK_5, '5 kun'), (WEEK_6, '6 kun')]

    year = models.PositiveIntegerField()
    month = models.PositiveSmallIntegerField()
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='month_snapshots')
    full_name = models.CharField(max_length=255)
    position = models.CharField(max_length=255, blank=True)
    department_name = models.CharField(max_length=255, blank=True)
    pinfl = models.CharField(max_length=14, blank=True)
    workplace_created = models.DateField(null=True, blank=True)
    person_type_code = models.CharField(max_length=8, blank=True, default='1')
    status_code = models.CharField(max_length=8, blank=True, default='1')
    contract_type_code = models.CharField(max_length=8, blank=True, default='1')
    stavka = models.DecimalField(max_digits=4, decimal_places=2, default=Decimal('1.00'))
    workplace_type_code = models.CharField(max_length=8, blank=True, default='1')
    work_type = models.CharField(max_length=8, choices=WORK_CHOICES, default=WORK_TIME)
    week_days = models.CharField(max_length=4, choices=WEEK_CHOICES, default=WEEK_5)
    salary_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0'))
    avg_monthly = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0'))
    avg_daily = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0'))
    insurance_tenure_months = models.PositiveIntegerField(default=0)
    tabel_number = models.PositiveIntegerField(null=True, blank=True)

    class Meta:
        unique_together = [('year', 'month', 'employee')]
        ordering = ['full_name', 'id']


class PayrollPeriod(models.Model):
    """Approval state of a payroll month. Approved = locked (inputs and imports disabled)."""

    year = models.PositiveIntegerField()
    month = models.PositiveSmallIntegerField()
    approved = models.BooleanField(default=False)
    approved_at = models.DateTimeField(null=True, blank=True)
    approved_by = models.CharField(max_length=120, blank=True)

    class Meta:
        unique_together = [('year', 'month')]
        ordering = ['-year', '-month']

    def __str__(self):
        return f'{self.year}-{self.month:02d} {"approved" if self.approved else "open"}'


class PayrollAudit(models.Model):
    """Who approved / cancelled approval of a month and why."""

    year = models.PositiveIntegerField()
    month = models.PositiveSmallIntegerField()
    action = models.CharField(max_length=32)  # approve | unapprove
    by = models.CharField(max_length=120, blank=True)
    reason = models.TextField(blank=True)
    at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-at', '-id']


class PayrollSettings(models.Model):
    """Single-row payroll settings (rates, divisors, tables). Use PayrollSettings.load()."""

    jshds_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('12'))
    inps_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.1'))
    yait_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('12'))
    avg_divisor = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal('25.3'))
    sick_employer_days = models.PositiveSmallIntegerField(default=3)
    deduct_cap_pct = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('50'))
    trip_exempt_per_day = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0'))
    deadline_days = models.PositiveSmallIntegerField(default=0)  # days after month end before "Muddati o'tgan"
    # [[max_staj_months_inclusive, pct], ...] ascending; last row catches the rest.
    sick_tiers = models.JSONField(default=list, blank=True)
    # {"9": 1000000} — tax-free limit per material-aid type number (empty = unknown, all taxable)
    aid_limits = models.JSONField(default=dict, blank=True)

    DEFAULT_TIERS = [[60, 60], [96, 80], [100000, 100]]

    @classmethod
    def load(cls) -> 'PayrollSettings':
        obj = cls.objects.first()
        if obj is None:
            obj = cls.objects.create(sick_tiers=cls.DEFAULT_TIERS)
        elif not obj.sick_tiers:
            obj.sick_tiers = cls.DEFAULT_TIERS
        return obj


class PayrollRow(models.Model):
    """One employee line in a payroll sub-section for a given month (values in JSON)."""

    SECTION_SUMMARY = 'summary'
    SECTION_TABEL = 'tabel'
    SECTION_LEAVE = 'leave'
    SECTION_SICK = 'sick'
    SECTION_TRIP = 'trip'
    SECTION_BONUS = 'bonus'
    SECTION_AID = 'aid'
    SECTION_TAX = 'tax'
    SECTION_DEDUCT = 'deduct'
    SECTION_JSHDS = 'jshds'
    SECTION_CHOICES = [
        (SECTION_SUMMARY, 'Maosh jami hisobi'),
        (SECTION_TABEL, 'Tabel'),
        (SECTION_LEAVE, "Mehnat ta'tili"),
        (SECTION_SICK, 'Vaqtincha mehnatga layoqatsizlik'),
        (SECTION_TRIP, 'Xizmat safari'),
        (SECTION_BONUS, 'Ustamalar va mukofotlar'),
        (SECTION_AID, "Moddiy yordam va bo'naklar"),
        (SECTION_TAX, 'Soliq hisob-kitoblari'),
        (SECTION_DEDUCT, 'Maoshdan ushlanmalar'),
        (SECTION_JSHDS, 'JShDS forma'),
    ]

    year = models.PositiveIntegerField()
    month = models.PositiveSmallIntegerField()
    section = models.CharField(max_length=20, choices=SECTION_CHOICES)
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='payroll_rows')
    values = models.JSONField(default=dict, blank=True)
    attachment = models.FileField(upload_to='hr_payroll/%Y/%m/', blank=True)

    class Meta:
        unique_together = [('year', 'month', 'section', 'employee')]
        ordering = ['employee_id', 'id']


def ensure_hr_seed():
    """Create baseline departments and sample workplaces once.

    After the first run a marker is stored, so a department or seat the user
    closed is not recreated on the next page load.
    """
    from datetime import date

    none_dept, _ = Department.objects.get_or_create(
        is_none=True,
        defaults={'name_uz': "Bo‘linma mavjud emas", 'name_ru': '', 'sort_order': 0},
    )
    if HrFlag.objects.filter(key='hr_demo_seeded').exists():
        return

    def dept(name_uz, name_ru, sort_order, parent=None):
        parent = parent or none_dept
        obj, _ = Department.objects.get_or_create(
            name_uz=name_uz,
            defaults={'parent': parent, 'name_ru': name_ru, 'sort_order': sort_order},
        )
        if obj.parent_id != parent.id:
            obj.parent = parent
            obj.save(update_fields=['parent'])
        return obj

    kasanachilik = dept('Kasanachilik', 'Надомничество', 1)
    doctors = dept("Doktorlar bo‘limi", 'Отдел врачей', 2)
    nurses = dept('Hamshiralar', 'Медсёстры', 21, parent=doctors)
    dentists = dept('Tish doktorlar', 'Стоматологи', 22, parent=doctors)
    accounting = dept('Buxgalteriya', 'Бухгалтерия', 3)
    management = dept('Boshqaruv', 'Управление', 4)
    warehouse = dept('Ombor', 'Склад', 5)
    tech = dept('Texnik bo‘lim', 'Технический отдел', 6)
    _ = nurses, dentists

    vacant_micro = _seat(
        doctors,
        title='Bosh mikrobiolog',
        stavka='1.00',
        salary_mode=Workplace.SALARY_STAFF,
        status=Workplace.STATUS_VACANT,
    )
    occupied_doctor = _seat(
        doctors,
        title='Bosh vrach',
        stavka='1.00',
        salary_mode=Workplace.SALARY_STAFF,
        status=Workplace.STATUS_OCCUPIED,
    )
    vacant_nurse = _seat(
        doctors,
        title='Bosh hamshira',
        stavka='0.75',
        salary_mode=Workplace.SALARY_AMOUNT,
        salary_amount=Decimal('4500000'),
        status=Workplace.STATUS_VACANT,
    )
    occupied_accountant = _seat(
        accounting,
        title='Bosh buxgalter',
        stavka='1.00',
        salary_mode=Workplace.SALARY_AMOUNT,
        salary_amount=Decimal('8500000'),
        status=Workplace.STATUS_OCCUPIED,
    )
    vacant_accountant = _seat(
        accounting,
        title='Buxgalter',
        stavka='1.00',
        salary_mode=Workplace.SALARY_AMOUNT,
        salary_amount=Decimal('5500000'),
        status=Workplace.STATUS_VACANT,
    )
    occupied_director = _seat(
        management,
        title='Direktor',
        stavka='1.00',
        salary_mode=Workplace.SALARY_AMOUNT,
        salary_amount=Decimal('15000000'),
        status=Workplace.STATUS_OCCUPIED,
    )
    occupied_store = _seat(
        warehouse,
        title='Omborchi',
        stavka='1.00',
        salary_mode=Workplace.SALARY_AMOUNT,
        salary_amount=Decimal('4200000'),
        status=Workplace.STATUS_OCCUPIED,
    )
    vacant_dev = _seat(
        tech,
        title='Dasturchi',
        stavka='1.00',
        salary_mode=Workplace.SALARY_AMOUNT,
        salary_amount=Decimal('12000000'),
        status=Workplace.STATUS_VACANT,
    )
    vacant_home = _seat(
        kasanachilik,
        title='Uy ishchisi',
        stavka='0.50',
        salary_mode=Workplace.SALARY_STAFF,
        status=Workplace.STATUS_VACANT,
    )

    emp_doctor = _employee(
        occupied_doctor,
        citizenship=Employee.CITIZEN_UZ,
        passport_series='AA',
        passport_number='1234567',
        pinfl='42005933100054',
        last_name='Atajonova',
        first_name="Ma’muraxon",
        middle_name='Mansur qizi',
        birth_date=date(1990, 5, 12),
        gender=Employee.GENDER_F,
        phone='+998 90 111 22 33',
        hired_at=date(2021, 2, 1),
        insurance_tenure_months=60,
    )
    emp_acc = _employee(
        occupied_accountant,
        citizenship=Employee.CITIZEN_UZ,
        passport_series='AB',
        passport_number='7654321',
        pinfl='31234567890123',
        last_name='Karimova',
        first_name='Dilnoza',
        middle_name='Akmal qizi',
        birth_date=date(1992, 3, 12),
        gender=Employee.GENDER_F,
        phone='+998 93 222 33 44',
        hired_at=date(2021, 2, 1),
        insurance_tenure_months=48,
    )
    emp_dir = _employee(
        occupied_director,
        citizenship=Employee.CITIZEN_UZ,
        passport_series='AC',
        passport_number='1122334',
        pinfl='30111223344556',
        last_name='Rahimov',
        first_name='Aziz',
        middle_name='Karim o‘g‘li',
        birth_date=date(1988, 8, 5),
        gender=Employee.GENDER_M,
        phone='+998 97 555 66 77',
        hired_at=date(2019, 1, 15),
        insurance_tenure_months=60,
    )
    emp_store = _employee(
        occupied_store,
        citizenship=Employee.CITIZEN_UZ,
        passport_series='AD',
        passport_number='9988776',
        pinfl='30999887766554',
        last_name='Usmarov',
        first_name='Jasur',
        middle_name='Olim o‘g‘li',
        birth_date=date(1995, 11, 21),
        gender=Employee.GENDER_M,
        phone='+998 91 888 99 00',
        hired_at=date(2022, 6, 10),
        insurance_tenure_months=24,
    )
    # Backfill insurance tenure on already-seeded rows.
    for emp, months in (
        (emp_doctor, 60),
        (emp_acc, 48),
        (emp_dir, 60),
        (emp_store, 24),
    ):
        if emp.insurance_tenure_months != months:
            emp.insurance_tenure_months = months
            emp.save(update_fields=['insurance_tenure_months'])

    # Drop temporary departments left by automated QA posts.
    Department.objects.filter(name_uz__startswith='QA Test').delete()

    samples = [
        ('BY-001', date(2021, 2, 1), emp_doctor.full_name, occupied_doctor),
        ('BY-014', date(2021, 2, 1), emp_acc.full_name, occupied_accountant),
        ('BY-002', date(2019, 1, 15), emp_dir.full_name, occupied_director),
        ('BY-088', date(2022, 6, 10), emp_store.full_name, occupied_store),
        ('BY-110', date(2026, 3, 1), 'Vakant — Bosh hamshira', vacant_nurse),
    ]
    for number, order_date, name, workplace in samples:
        HrOrder.objects.get_or_create(
            number=number,
            defaults={
                'date': order_date,
                'employee_name': name,
                'order_type': 'Ishga qabul qilish',
                'status': 'Yuborilgan',
                'workplace': workplace,
            },
        )

    _ = vacant_micro, vacant_accountant, vacant_dev, vacant_home
    HrFlag.objects.get_or_create(key='hr_demo_seeded', defaults={'value': '1'})
    return none_dept
