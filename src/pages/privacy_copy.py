"""Затверджений текст політики конфіденційності."""

from __future__ import annotations

from html import escape

from src.core.contact_defaults import resolve_public_contacts
from src.core.models import SiteSettings

PRIVACY_REVISION = '11 грудня 2026'
_STUB_MARKERS = (
    'Тимчасовий текст',
    '[дата]',
    '[Email]',
    '[Телефон]',
    '[Адреса офісу]',
)


PRIVACY_ADS_MARKER = 'id="privacy-google-ads"'
PRIVACY_ADS_BLOCK_UK = (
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


def _contacts(contacts=None) -> dict[str, str]:
    if contacts:
        return contacts
    return resolve_public_contacts(SiteSettings.load())


def privacy_body_is_stub(body: str | None) -> bool:
    text = body or ''
    if not text.strip():
        return True
    return any(marker in text for marker in _STUB_MARKERS)


def fill_privacy_placeholders(body: str | None, contacts=None) -> str:
    text = body or ''
    data = _contacts(contacts)
    replacements = {
        '[Email]': data['email'],
        '[Телефон]': data['phone'],
        '[Адреса офісу]': data['address'],
    }
    for token, value in replacements.items():
        text = text.replace(token, escape(value))
    return text


def approved_privacy_body(contacts=None) -> str:
    data = _contacts(contacts)
    email = escape(data['email'])
    phone = escape(data['phone'])
    address = escape(data['address'])
    return (
        f'<p>Редакція від {PRIVACY_REVISION}.</p>'
        '<div class="privacy-block">'
        '<h2><span class="privacy-block__num">01</span> Загальні положення</h2>'
        '<p>Ця Політика пояснює, як ТОВ «ВАРТІС ІНТЕЛІДЖЕНС» збирає, використовує та '
        'захищає персональні дані відвідувачів сайту. Надсилаючи форму на сайті, ви '
        'погоджуєтеся з умовами цієї Політики.</p></div>'
        '<div class="privacy-block">'
        '<h2><span class="privacy-block__num">02</span> Які дані ми збираємо</h2>'
        '<p>Імʼя, номер телефону, адресу електронної пошти та текст повідомлення, які ви '
        'самостійно вказуєте у формі заявки. Також технічні дані: IP-адреса, тип браузера, '
        'сторінки, які ви переглядали.</p></div>'
        '<div class="privacy-block">'
        '<h2><span class="privacy-block__num">03</span> Мета обробки</h2>'
        '<p>Дані використовуються лише для того, щоб звʼязатися з вами щодо вашого звернення, '
        'підготувати пропозицію та покращувати роботу сайту.</p></div>'
        '<div class="privacy-block">'
        '<h2><span class="privacy-block__num">04</span> Передача третім особам</h2>'
        '<p>Ми не продаємо і не передаємо ваші дані третім особам, крім випадків, передбачених '
        'законодавством України, та сервісів, що забезпечують роботу сайту '
        '(хостинг, CRM, аналітика).</p></div>'
        '<div class="privacy-block">'
        '<h2><span class="privacy-block__num">05</span> Зберігання та захист</h2>'
        '<p>Дані зберігаються не довше, ніж це потрібно для мети обробки. Ми застосовуємо '
        'організаційні та технічні заходи захисту, зокрема захищене зʼєднання (SSL).</p></div>'
        '<div class="privacy-block">'
        '<h2><span class="privacy-block__num">06</span> Ваші права</h2>'
        '<p>Ви маєте право дізнатися, які дані про вас зберігаються, вимагати їх виправлення '
        'або видалення, а також відкликати згоду на обробку, написавши нам.</p></div>'
        '<div class="privacy-block">'
        '<h2><span class="privacy-block__num">07</span> Файли cookie</h2>'
        '<p>Сайт використовує файли cookie для аналітики (Google Analytics 4). Ви можете '
        'прийняти їх у банері на сайті, відкликати згоду в підвалі сайту '
        '(«Налаштування cookie») або вимкнути cookie в налаштуваннях браузера.</p></div>'
        + PRIVACY_ADS_BLOCK_UK +
        '<div class="privacy-block">'
        '<h2><span class="privacy-block__num">09</span> Контакти</h2>'
        f'<p>З питань обробки персональних даних звертайтеся: {email}, {phone}, '
        f'{address}.</p></div>'
    )


def apply_approved_privacy(page, contacts=None) -> bool:
    if not privacy_body_is_stub(page.body):
        return False
    page.body = approved_privacy_body(contacts)
    page.save(update_fields=['body'])
    return True
