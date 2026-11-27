from pathlib import Path

from django.core.files import File
from django.db import migrations, models

# Дані з src/pages/home_directions_seed.py (_HOME_DIRECTION_FALLBACK).
# Контент з’являється тут з історичних моделей; пізніші міграції / loaddata
# не повинні залежати від поточних моделей з полями перекладу.
_HOME_DIRECTION_FALLBACK = (
    (
        'perevirka-kontrahentiv',
        'Експрес-перевірка контрагентів — VI Analysis',
        'Експрес-перевірка контрагентів, збір інформації — оцінка ризиків — рекомендації для бізнесу',
        'images/services/dir-1.webp',
        '/posluhy/perevirka-kontrahentiv/',
    ),
    (
        'kompleksna-dopomoha-biznesu',
        'Комплексна допомога бізнесу',
        'Рішення для захисту інтересів компанії, виявлення загроз і збереження контролю над важливою інформацією',
        'images/services/dir-2.webp',
        '/posluhy/kompleksna-dopomoha-biznesu/',
    ),
    (
        'konsaltynh',
        'Консалтинг',
        'Експертна підтримка бізнесу в питаннях аналізу ситуацій, оцінки ризиків і підготовки до важливих рішень',
        'images/services/dir-3.webp',
        '/posluhy/konsaltynh/',
    ),
    (
        'zbir-ta-analiz-informatsii',
        'Глибока аналітика',
        'Стратегічна аналітика: перевірені відомості про людей, компанії та ринки — для рішень, де помилка коштує дорого',
        'images/services/dir-4.webp',
        '/posluhy/zbir-ta-analiz-informatsii/',
    ),
)


def _copy_static_image(card, static_rel):
    src = Path(__file__).resolve().parents[2] / 'core' / 'static' / static_rel
    if not src.is_file():
        return
    try:
        with src.open('rb') as fh:
            card.image.save(src.name, File(fh), save=False)
    except Exception:
        card.image = ''


def forwards(apps, schema_editor):
    HomePage = apps.get_model('pages', 'HomePage')
    HomeDirection = apps.get_model('pages', 'HomeDirection')
    if HomeDirection.objects.exists():
        return
    page = HomePage.objects.order_by('pk').first()
    if page is None:
        page = HomePage.objects.create(pk=1)
    for order, (_key, title, text, static_rel, href) in enumerate(_HOME_DIRECTION_FALLBACK):
        card = HomeDirection(
            page=page,
            title=title,
            text=text,
            href=href,
            is_visible=True,
            order=order,
        )
        _copy_static_image(card, static_rel)
        card.save()


class Migration(migrations.Migration):
    dependencies = [
        ('pages', '0010_canon_copy'),
    ]

    operations = [
        migrations.CreateModel(
            name='HomeDirection',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('title', models.CharField(max_length=200, verbose_name='Заголовок')),
                ('text', models.TextField(blank=True, verbose_name='Текст')),
                ('image', models.ImageField(blank=True, upload_to='pages/home/directions/', verbose_name='Зображення')),
                ('href', models.CharField(blank=True, max_length=200, verbose_name='Посилання')),
                ('is_visible', models.BooleanField(default=True, verbose_name='Показувати на головній')),
                ('order', models.PositiveIntegerField(default=0, verbose_name='Порядок')),
                (
                    'page',
                    models.ForeignKey(
                        on_delete=models.CASCADE,
                        related_name='directions',
                        to='pages.homepage',
                    ),
                ),
            ],
            options={
                'verbose_name': 'Напрям на головній',
                'verbose_name_plural': 'Напрями на головній',
                'ordering': ['order', 'id'],
            },
        ),
        migrations.RunPython(forwards, migrations.RunPython.noop),
    ]
