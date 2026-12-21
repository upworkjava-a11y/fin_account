from django.db import migrations, models
from django.utils import timezone


def mark_seed_and_dedupe(apps, schema_editor):
    Department = apps.get_model('hr', 'Department')
    Employee = apps.get_model('hr', 'Employee')
    HrFlag = apps.get_model('hr', 'HrFlag')
    if Department.objects.exists():
        HrFlag.objects.get_or_create(key='hr_demo_seeded', defaults={'value': '1'})
    # Keep the oldest active card; later copies of the same PINFL leave the active set
    # so the unique constraint can be applied. History on the later card is kept.
    seen = {}
    for emp in Employee.objects.filter(status='active').exclude(pinfl='').order_by('id'):
        if emp.pinfl in seen:
            emp.status = 'dismissed'
            emp.dismissed_at = timezone.now().date()
            emp.dismissal_reason = 'Takroriy JShShIR (HR7)'
            emp.save(update_fields=['status', 'dismissed_at', 'dismissal_reason'])
        else:
            seen[emp.pinfl] = emp.id


class Migration(migrations.Migration):

    dependencies = [
        ('hr', '0007_hr6_production_calendar'),
    ]

    operations = [
        migrations.AddField(
            model_name='department',
            name='closed_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='workplace',
            name='closed_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.CreateModel(
            name='HrFlag',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('key', models.CharField(max_length=64, unique=True)),
                ('value', models.CharField(blank=True, max_length=255)),
            ],
        ),
        migrations.RunPython(mark_seed_and_dedupe, migrations.RunPython.noop),
        migrations.AddConstraint(
            model_name='employee',
            constraint=models.UniqueConstraint(
                condition=models.Q(('status', 'active')) & ~models.Q(('pinfl', '')),
                fields=('pinfl',),
                name='hr_employee_unique_active_pinfl',
            ),
        ),
    ]
