from django.db import migrations


def sync_saved_content(apps, schema_editor):
    # Контент з’являється пізнішими міграціями / loaddata.
    # Цей крок не повинен чіпати поточні моделі з полями перекладу.
    return


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0007_sync_editorial_content'),
    ]

    operations = [
        migrations.RunPython(sync_saved_content, migrations.RunPython.noop),
    ]
