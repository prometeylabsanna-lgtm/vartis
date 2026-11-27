from django.db import migrations


def forwards(apps, schema_editor):
    # Контент з’являється пізнішими міграціями / loaddata.
    # Цей крок не повинен чіпати поточні моделі з полями перекладу.
    return


class Migration(migrations.Migration):
    dependencies = [
        ("pages", "0009_canon_page_fields"),
        ("core", "0011_canon_page_fields"),
        ("leads", "0002_canon_page_fields"),
        ("blog", "0002_canon_page_fields"),
        ("cases", "0002_canon_page_fields"),
    ]

    operations = [
        migrations.RunPython(forwards, migrations.RunPython.noop),
    ]
