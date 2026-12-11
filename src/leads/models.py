import uuid

from django.core.validators import MaxLengthValidator
from django.db import models
from django.utils import timezone

LEAD_MESSAGE_MAX_LENGTH = 2000


class Lead(models.Model):
    class Status(models.TextChoices):
        NEW = 'new', 'Новий лід'
        IN_PROGRESS = 'in_progress', 'В роботі'
        DONE = 'done', 'Оброблено'
        SPAM = 'spam', 'Спам'
        TEST = 'test', 'Тест'
        QUALIFIED = 'qualified', 'Цільовий лід'
        REJECTED = 'rejected', 'Відхилено'

    class Consent(models.TextChoices):
        GRANTED = 'granted', 'Надано'
        DENIED = 'denied', 'Відхилено'
        NONE = 'none', 'Не вказано'

    name = models.CharField("Імʼя", max_length=120)
    phone = models.CharField('Телефон', max_length=40)
    email = models.EmailField('Email')
    message = models.TextField(
        'Повідомлення',
        blank=True,
        validators=[MaxLengthValidator(LEAD_MESSAGE_MAX_LENGTH)],
    )
    consent = models.BooleanField('Згода на обробку даних', default=False)
    source_page = models.CharField('Сторінка-джерело', max_length=200, blank=True)
    status = models.CharField(
        'Статус',
        max_length=20,
        choices=Status.choices,
        default=Status.NEW,
    )
    created_at = models.DateTimeField('Створено', auto_now_add=True)
    status_changed_at = models.DateTimeField('Статус змінено', null=True, blank=True)

    lead_id = models.CharField(
        'ID заявки',
        max_length=64,
        unique=True,
        db_index=True,
        blank=True,
        help_text='Генерується автоматично; зв’язує заявку з аналітикою й офлайн-імпортом конверсій.',
    )
    gclid = models.CharField('Google Click ID (gclid)', max_length=255, blank=True, default='')
    gbraid = models.CharField('Google gbraid', max_length=255, blank=True, default='')
    wbraid = models.CharField('Google wbraid', max_length=255, blank=True, default='')
    utm_source = models.CharField('UTM source', max_length=255, blank=True, default='')
    utm_medium = models.CharField('UTM medium', max_length=255, blank=True, default='')
    utm_campaign = models.CharField('UTM campaign', max_length=255, blank=True, default='')
    utm_term = models.CharField('UTM term', max_length=255, blank=True, default='')
    utm_content = models.CharField('UTM content', max_length=255, blank=True, default='')
    consent_marketing = models.CharField(
        'Згода: маркетинг',
        max_length=10,
        choices=Consent.choices,
        default=Consent.NONE,
    )
    consent_analytics = models.CharField(
        'Згода: аналітика',
        max_length=10,
        choices=Consent.choices,
        default=Consent.NONE,
    )
    client_id = models.CharField('Google Analytics client_id', max_length=128, blank=True, default='')
    form_id = models.CharField('Форма (id)', max_length=64, blank=True, default='')

    class Meta:
        verbose_name = 'Заявка'
        verbose_name_plural = 'Заявки'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.name} — {self.phone}'

    @classmethod
    def from_db(cls, db, field_names, values):
        instance = super().from_db(db, field_names, values)
        # Запамʼятовуємо статус із БД, щоб save() помітив його зміну.
        instance._loaded_status = instance.__dict__.get('status')
        return instance

    def save(self, *args, **kwargs):
        update_fields = kwargs.get('update_fields')
        extra_fields = set()

        if not self.lead_id:
            self.lead_id = uuid.uuid4().hex
            extra_fields.add('lead_id')

        status_saved = update_fields is None or 'status' in update_fields
        loaded_status = getattr(self, '_loaded_status', None)
        if self._state.adding:
            if self.status_changed_at is None:
                self.status_changed_at = timezone.now()
                extra_fields.add('status_changed_at')
        elif status_saved and loaded_status is not None and loaded_status != self.status:
            self.status_changed_at = timezone.now()
            extra_fields.add('status_changed_at')

        if update_fields is not None:
            kwargs['update_fields'] = set(update_fields) | extra_fields
        super().save(*args, **kwargs)
        if status_saved:
            self._loaded_status = self.status


class LeadModal(models.Model):
    title = models.CharField('Заголовок вікна', max_length=120, default='Залишити заявку')
    lead = models.TextField(
        'Лід вікна',
        default=(
            "Опишіть ситуацію — ми звʼяжемося, щоб уточнити завдання. "
            'Факт звернення залишається конфіденційним.'
        ),
    )
    name_label = models.CharField('Підпис імені', max_length=80, default="Імʼя")
    phone_label = models.CharField('Підпис телефону', max_length=80, default='Телефон')
    email_label = models.CharField('Підпис email', max_length=80, default='Email')
    message_label = models.CharField('Підпис повідомлення', max_length=120, default='Коротко про завдання')
    phone_placeholder = models.CharField('Плейсхолдер телефону', max_length=40, blank=True, default='+380 XX XXX XX XX')
    email_placeholder = models.CharField('Плейсхолдер email', max_length=80, blank=True, default='user@domain.com')
    message_placeholder = models.CharField('Плейсхолдер повідомлення', max_length=160, blank=True)
    consent_prefix = models.CharField(
        'Текст згоди',
        max_length=240,
        default='Погоджуюся на обробку персональних даних відповідно до',
    )
    submit_label = models.CharField('Кнопка надсилання', max_length=80, default='Надіслати заявку')
    thanks_title = models.CharField('Заголовок подяки', max_length=120, default='Дякуємо за заявку')
    thanks_text = models.TextField(
        'Текст подяки',
        default=(
            'Ми отримали ваше звернення і звʼяжемося найближчим часом. '
            'Факт звернення залишається конфіденційним.'
        ),
    )
    error_required = models.CharField(
        'Помилка: обовʼязкове поле',
        max_length=160,
        default='Поле обовʼязкове для заповнення',
    )
    error_name = models.CharField(
        'Помилка: імʼя',
        max_length=200,
        default='Імʼя може містити лише літери, пробіл, дефіс або апостроф',
    )
    error_phone = models.CharField(
        'Помилка: телефон',
        max_length=200,
        default='Введіть номер у форматі +380XXXXXXXXX або 0XXXXXXXXX',
    )
    error_email = models.CharField(
        'Помилка: email',
        max_length=160,
        default='Введіть коректну електронну пошту',
    )
    error_message = models.CharField(
        'Помилка: довжина повідомлення',
        max_length=200,
        default='Повідомлення має містити не більше 2000 символів',
    )
    error_consent = models.CharField(
        'Помилка: згода',
        max_length=160,
        default='Потрібна згода на обробку даних',
    )

    class Meta:
        verbose_name = 'Вікно заявки'
        verbose_name_plural = 'Вікно заявки'

    def __str__(self):
        return self.title or 'Вікно заявки'

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        pass

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj
