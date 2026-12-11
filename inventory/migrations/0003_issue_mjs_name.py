from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('inventory', '0002_receipt_vat_flags'),
    ]

    operations = [
        migrations.AddField(
            model_name='issue',
            name='mjs_name',
            field=models.CharField(blank=True, max_length=255),
        ),
    ]
