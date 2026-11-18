from django.db import migrations

SLUG = 'kryminalni-provadzhennia'
OLD_DESCRIPTIONS = (
    '',
    'Перевірка фактів, альтернативні версії та оцінка доказів для адвокатів і юридичних фірм.',
)
NEW_DESCRIPTION = (
    'Інформаційна підтримка адвокатів і юрфірм у кримінальних провадженнях: '
    'перевірка фактів, альтернативні версії подій та оцінка доказів. '
    'Конфіденційно, за NDA.'
)


def set_description(apps, schema_editor):
    ServicePage = apps.get_model('pages', 'ServicePage')
    # Лише старий сід або порожнє поле — ручні правки в CMS не перетираємо.
    ServicePage.objects.filter(slug=SLUG, seo_description__in=OLD_DESCRIPTIONS).update(
        seo_description=NEW_DESCRIPTION,
    )


def restore_description(apps, schema_editor):
    ServicePage = apps.get_model('pages', 'ServicePage')
    ServicePage.objects.filter(slug=SLUG, seo_description=NEW_DESCRIPTION).update(
        seo_description=OLD_DESCRIPTIONS[1],
    )


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0008_normalize_page_apostrophes'),
        ('pages', '0008_official_contacts_and_translit'),
    ]

    operations = [
        migrations.RunPython(set_description, restore_description),
    ]
