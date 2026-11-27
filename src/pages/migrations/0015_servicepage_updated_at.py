from django.db import migrations, models


class Migration(migrations.Migration):
    """ServicePage.updated_at без дати деплою для вже наявних записів.

    AddField з auto_now=True Django заповнює для старих рядків поточним часом
    (навіть при null=True) — це і є «дата деплою» в sitemap. Тому два кроки:
    1) додаємо звичайне nullable-поле — старі рядки отримують NULL;
    2) вмикаємо auto_now (на рівні БД нічого не змінюється).
    NULL -> sitemap не виводить lastmod, доки послугу не збережуть уперше.
    """

    dependencies = [
        ('pages', '0014_kryminalni_seo_description'),
    ]

    operations = [
        migrations.AddField(
            model_name='servicepage',
            name='updated_at',
            field=models.DateTimeField(null=True, verbose_name='Оновлено'),
        ),
        migrations.AlterField(
            model_name='servicepage',
            name='updated_at',
            field=models.DateTimeField(auto_now=True, null=True, verbose_name='Оновлено'),
        ),
    ]
