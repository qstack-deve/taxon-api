from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0011_debtadjustment_finewaiver_manualexemption'),
    ]

    operations = [
        migrations.RunSQL(
            sql="""
            ALTER TABLE core_payment RENAME COLUMN refrence TO reference;
            """,
            reverse_sql="""
            ALTER TABLE core_payment RENAME COLUMN reference TO refrence;
            """,
        ),
    ]
