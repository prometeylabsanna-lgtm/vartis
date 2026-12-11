"""Політика конфіденційності: Google Ads, рекламні ідентифікатори, Enhanced Conversions.

Ідемпотентна data-міграція: додає блок «Google Ads…» (id="privacy-google-ads") у наявні тексти
PrivacyPage (UA: body, body_uk; EN: body_en). Ручні правки не перетираються: блок вставляється
перед розділом «Контакти» з перенумерацією 08 → 09. Повторний запуск нічого не дублює.
Зворотна дія прибирає блок і повертає нумерацію та дату редакції.
"""
import re

from django.db import migrations

MARKER = 'id="privacy-google-ads"'

BLOCK_UK = (
    '<div class="privacy-block" id="privacy-google-ads">'
    '<h2><span class="privacy-block__num">08</span> Реклама Google Ads та рекламні ідентифікатори</h2>'
    '<p>Для вимірювання ефективності реклами ми використовуємо Google Ads і Google Tag Manager. '
    'Якщо ви переходите на сайт з оголошення, до адреси сторінки можуть додаватися рекламні ідентифікатори '
    '(gclid, gbraid, wbraid) та UTM-мітки. Разом із заявкою ми зберігаємо ці дані, щоб зрозуміти, '
    'яке оголошення привело до звернення.</p>'
    '<p>Рекламні cookie та вимірювання конверсій працюють лише за вашої згоди на маркетинг у банері cookie. '
    'Якщо ви її не надали, сайт працює без них.</p>'
    '<p>Лише за згоди на маркетинг контактні дані із заявки (телефон, email) можуть передаватися до Google '
    'у хешованому (незворотно перетвореному) вигляді для функції «Розширені конверсії» (Enhanced Conversions) — '
    'щоб точніше вимірювати результативність реклами. Дані з тексту вашого повідомлення '
    'до Google не передаються.</p>'
    '<p>Згоду можна відкликати в будь-який момент у розділі «Налаштування cookie» у підвалі сайту. '
    'Google обробляє ці дані відповідно до власної політики конфіденційності.</p></div>'
)

BLOCK_EN = (
    '<div class="privacy-block" id="privacy-google-ads">'
    '<h2><span class="privacy-block__num">08</span> Google Ads and advertising identifiers</h2>'
    '<p>To measure how well our advertising works, we use Google Ads and Google Tag Manager. '
    'If you reach the site from an advertisement, advertising identifiers (gclid, gbraid, wbraid) and UTM tags '
    'may be added to the page address. We store them together with your request so that we can tell '
    'which advertisement led to it.</p>'
    '<p>Advertising cookies and conversion measurement run only if you give consent to marketing '
    'in the cookie banner. If you do not, the site works without them.</p>'
    '<p>Only with your marketing consent may the contact details from your request (phone number, email) '
    'be sent to Google in hashed (irreversibly converted) form for the Enhanced Conversions feature, '
    'to measure advertising results more accurately. The text of your message is not sent to Google.</p>'
    '<p>You can withdraw consent at any time under “Cookie settings” in the site footer. '
    'Google processes this data under its own privacy policy.</p></div>'
)

# (стара редакція, нова редакція)
REVISION_UK = ('Редакція від 19 листопада 2026', 'Редакція від 11 грудня 2026')
REVISION_EN = ('Version of 19 November 2026', 'Version of 11 December 2026')

_LAST_BLOCK_RE = re.compile(r'<div class="privacy-block">(?!.*<div class="privacy-block">)', re.S)
_NUM_08_RE = re.compile(r'(privacy-block__num">)08(</span>)')
_NUM_09_RE = re.compile(r'(privacy-block__num">)09(</span>)')


def add_block(body, block, revision):
    """Повертає новий текст або None, якщо змін не потрібно (порожнє/вже оновлено)."""
    if not body or not body.strip() or MARKER in body:
        return None
    old_rev, new_rev = revision
    body = body.replace(old_rev, new_rev)
    match = _LAST_BLOCK_RE.search(body)
    if not match:
        # Нестандартна розмітка: додаємо в кінець без втручання в наявний текст.
        return body + block
    head, tail = body[:match.start()], body[match.start():]
    tail = _NUM_08_RE.sub(r'\g<1>09\g<2>', tail, count=1)
    return head + block + tail


def remove_block(body, revision):
    if not body or MARKER not in body:
        return None
    old_rev, new_rev = revision
    start = body.index('<div class="privacy-block" ' + MARKER)
    end = body.index('</div>', start) + len('</div>')
    head, tail = body[:start], body[end:]
    tail = _NUM_09_RE.sub(r'\g<1>08\g<2>', tail, count=1)
    return (head + tail).replace(new_rev, old_rev)


def _apply(apps, func, plan):
    PrivacyPage = apps.get_model('pages', 'PrivacyPage')
    for page in PrivacyPage.objects.all():
        changes = {}
        for field, args in plan:
            new_value = func(getattr(page, field, None), *args)
            if new_value is not None:
                changes[field] = new_value
        if changes:
            PrivacyPage.objects.filter(pk=page.pk).update(**changes)


def forwards(apps, schema_editor):
    _apply(apps, add_block, [
        ('body', (BLOCK_UK, REVISION_UK)),
        ('body_uk', (BLOCK_UK, REVISION_UK)),
        ('body_en', (BLOCK_EN, REVISION_EN)),
    ])


def backwards(apps, schema_editor):
    _apply(apps, remove_block, [
        ('body', (REVISION_UK,)),
        ('body_uk', (REVISION_UK,)),
        ('body_en', (REVISION_EN,)),
    ])


class Migration(migrations.Migration):

    dependencies = [
        ('pages', '0015_servicepage_updated_at'),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]
