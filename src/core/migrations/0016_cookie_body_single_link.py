"""Cookie-банер: прибрати хвіст «Деталі — у» / «Details are in the» з тексту.

Шаблон більше не вставляє після тексту назву політики (було «Деталі — у
Політика конфіденційності» і дубль посилання) — лишається одне посилання
«Детальніше» / «Learn more». Правимо лише значення, які записала 0015;
правки адміністратора не чіпаємо.
"""

from django.db import migrations

OLD_TAILS = {
    'uk': 'Деталі — у',
    'en': 'Details are in the',
}


def strip_tail(apps, schema_editor):
    InterfaceCopy = apps.get_model('core', 'InterfaceCopy')
    for obj in InterfaceCopy.objects.all():
        changed = []
        for lang, tail in OLD_TAILS.items():
            for name in (f'cookie_body_{lang}', 'cookie_body' if lang == 'uk' else None):
                if not name:
                    continue
                current = getattr(obj, name, None)
                if current and current.rstrip().endswith(tail):
                    setattr(obj, name, current.rstrip()[: -len(tail)].rstrip())
                    changed.append(name)
        if changed:
            obj.save(update_fields=sorted(set(changed)))


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0015_cookie_consent_v2'),
    ]

    operations = [
        migrations.RunPython(strip_tail, migrations.RunPython.noop),
    ]
