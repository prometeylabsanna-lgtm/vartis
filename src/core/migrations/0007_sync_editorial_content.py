from django.db import migrations


def sync_saved_content(apps, schema_editor):
    # Контент з’являється пізнішими міграціями / loaddata.
    # Цей крок не повинен чіпати поточні моделі з полями перекладу.
    return


class Migration(migrations.Migration):

    dependencies = [
        ('blog', '0001_initial'),
        ('cases', '0001_initial'),
        ('core', '0006_official_contacts_and_translit'),
        ('pages', '0008_official_contacts_and_translit'),
    ]

    operations = [
        migrations.RunPython(sync_saved_content, migrations.RunPython.noop),
    ]
