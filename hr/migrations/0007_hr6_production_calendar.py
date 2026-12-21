from datetime import date

from django.db import migrations, models

SOURCE = 'PF-257, 24.12.2025'

# (date, kind, applies_to, name) — Uzbekistan 2026 production calendar (see prompts/hr6 Appendix A).
SEED_2026 = [
    (date(2026, 1, 1), 'holiday', 'all', 'Yangi yil'),
    (date(2026, 1, 2), 'extra_off', 'all', 'Qo‘shimcha dam olish'),
    (date(2026, 1, 3), 'extra_off', '6', 'Qo‘shimcha dam olish'),
    (date(2026, 3, 8), 'holiday', 'all', 'Xotin-qizlar kuni'),
    (date(2026, 3, 9), 'moved_off', 'all', 'Dam olish ko‘chirilgan (8-mart)'),
    (date(2026, 3, 20), 'holiday', 'all', 'Ramazon hayiti'),
    (date(2026, 3, 21), 'holiday', 'all', 'Navro‘z'),
    (date(2026, 3, 23), 'moved_off', '5', 'Dam olish ko‘chirilgan (21-mart)'),
    (date(2026, 5, 9), 'holiday', 'all', 'Xotira va qadrlash kuni'),
    (date(2026, 5, 11), 'moved_off', '5', 'Dam olish ko‘chirilgan (9-may)'),
    (date(2026, 5, 27), 'holiday', 'all', 'Qurbon hayiti'),
    (date(2026, 5, 28), 'extra_off', 'all', 'Qo‘shimcha dam olish'),
    (date(2026, 5, 29), 'extra_off', 'all', 'Qo‘shimcha dam olish'),
    (date(2026, 5, 30), 'extra_off', '6', 'Qo‘shimcha dam olish'),
    (date(2026, 8, 31), 'extra_off', 'all', 'Qo‘shimcha dam olish'),
    (date(2026, 9, 1), 'holiday', 'all', 'Mustaqillik kuni'),
    (date(2026, 10, 1), 'holiday', 'all', 'O‘qituvchi va murabbiylar kuni'),
    (date(2026, 12, 8), 'holiday', 'all', 'Konstitutsiya kuni'),
    (date(2026, 12, 12), 'worked_weekend', 'all', 'Ish kuni (dam olish 31-dekabrga ko‘chirilgan)'),
    (date(2026, 12, 31), 'moved_off', 'all', 'Dam olish ko‘chirilgan (12-dekabr)'),
]


def seed_2026(apps, schema_editor):
    Day = apps.get_model('hr', 'ProductionCalendarDay')
    for d, kind, applies_to, name in SEED_2026:
        Day.objects.get_or_create(
            date=d,
            kind=kind,
            applies_to=applies_to,
            defaults={'name_uz': name, 'source': SOURCE},
        )


def unseed_2026(apps, schema_editor):
    apps.get_model('hr', 'ProductionCalendarDay').objects.filter(source=SOURCE).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('hr', '0006_hr5_payroll_approval_tabel'),
    ]

    operations = [
        migrations.CreateModel(
            name='ProductionCalendarDay',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('date', models.DateField()),
                ('kind', models.CharField(choices=[('holiday', 'Bayram'), ('extra_off', 'Qo‘shimcha dam olish'), ('moved_off', 'Ko‘chirilgan dam olish'), ('worked_weekend', 'Ish kuni (dam olish ko‘chirilgan)')], default='holiday', max_length=16)),
                ('applies_to', models.CharField(choices=[('all', 'Hammasi'), ('5', '5 kunlik'), ('6', '6 kunlik')], default='all', max_length=3)),
                ('name_uz', models.CharField(blank=True, max_length=160)),
                ('source', models.CharField(blank=True, max_length=160)),
            ],
            options={
                'ordering': ['date', 'applies_to'],
                'unique_together': {('date', 'kind', 'applies_to')},
            },
        ),
        migrations.DeleteModel(
            name='PayrollArchiveFile',
        ),
        migrations.RunPython(seed_2026, unseed_2026),
    ]
