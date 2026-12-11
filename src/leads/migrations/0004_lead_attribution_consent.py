import uuid

from django.db import migrations, models

CONSENT_CHOICES = [('granted', 'Надано'), ('denied', 'Відхилено'), ('none', 'Не вказано')]


def _attr(label):
    return models.CharField(blank=True, default='', max_length=255, verbose_name=label)


def fill_lead_ids(apps, schema_editor):
    """Унікальний lead_id для всіх наявних заявок (uuid4 hex)."""
    Lead = apps.get_model('leads', 'Lead')
    for pk in Lead.objects.filter(models.Q(lead_id__isnull=True) | models.Q(lead_id='')).values_list('pk', flat=True):
        Lead.objects.filter(pk=pk).update(lead_id=uuid.uuid4().hex)


class Migration(migrations.Migration):
    """Адитивна міграція: атрибуція реклами, згоди, lead_id, нові статуси, status_changed_at."""

    dependencies = [
        ('leads', '0003_en_locale'),
    ]

    operations = [
        # Крок 1: lead_id спершу nullable без unique.
        migrations.AddField(
            model_name='lead',
            name='lead_id',
            field=models.CharField(blank=True, max_length=64, null=True, verbose_name='ID заявки'),
        ),
        migrations.AddField(model_name='lead', name='gclid', field=_attr('Google Click ID (gclid)')),
        migrations.AddField(model_name='lead', name='gbraid', field=_attr('Google gbraid')),
        migrations.AddField(model_name='lead', name='wbraid', field=_attr('Google wbraid')),
        migrations.AddField(model_name='lead', name='utm_source', field=_attr('UTM source')),
        migrations.AddField(model_name='lead', name='utm_medium', field=_attr('UTM medium')),
        migrations.AddField(model_name='lead', name='utm_campaign', field=_attr('UTM campaign')),
        migrations.AddField(model_name='lead', name='utm_term', field=_attr('UTM term')),
        migrations.AddField(model_name='lead', name='utm_content', field=_attr('UTM content')),
        migrations.AddField(
            model_name='lead',
            name='consent_marketing',
            field=models.CharField(choices=CONSENT_CHOICES, default='none', max_length=10, verbose_name='Згода: маркетинг'),
        ),
        migrations.AddField(
            model_name='lead',
            name='consent_analytics',
            field=models.CharField(choices=CONSENT_CHOICES, default='none', max_length=10, verbose_name='Згода: аналітика'),
        ),
        migrations.AddField(
            model_name='lead',
            name='client_id',
            field=models.CharField(blank=True, default='', max_length=128, verbose_name='Google Analytics client_id'),
        ),
        migrations.AddField(
            model_name='lead',
            name='form_id',
            field=models.CharField(blank=True, default='', max_length=64, verbose_name='Форма (id)'),
        ),
        migrations.AddField(
            model_name='lead',
            name='status_changed_at',
            field=models.DateTimeField(blank=True, null=True, verbose_name='Статус змінено'),
        ),
        migrations.AlterField(
            model_name='lead',
            name='status',
            field=models.CharField(
                choices=[
                    ('new', 'Новий лід'),
                    ('in_progress', 'В роботі'),
                    ('done', 'Оброблено'),
                    ('spam', 'Спам'),
                    ('test', 'Тест'),
                    ('qualified', 'Цільовий лід'),
                    ('rejected', 'Відхилено'),
                ],
                default='new',
                max_length=20,
                verbose_name='Статус',
            ),
        ),
        # Крок 2: заповнити існуючі рядки.
        migrations.RunPython(fill_lead_ids, migrations.RunPython.noop),
        # Крок 3: unique, NOT NULL.
        migrations.AlterField(
            model_name='lead',
            name='lead_id',
            field=models.CharField(
                blank=True,
                db_index=True,
                help_text='Генерується автоматично; зв’язує заявку з аналітикою й офлайн-імпортом конверсій.',
                max_length=64,
                unique=True,
                verbose_name='ID заявки',
            ),
        ),
    ]
