import re

from django import forms

from .models import LEAD_MESSAGE_MAX_LENGTH, Lead


def _modal_value(name: str, fallback: str) -> str:
    try:
        from .models import LeadModal
        return getattr(LeadModal.load(), name) or fallback
    except Exception:
        return fallback


NAME_RE = re.compile(
    r"^[A-Za-zА-Яа-яЁёІіЇїЄєҐґ'ʼ’\-\s]{2,120}$",
)
EMAIL_RE = re.compile(r'^[^\s@]+@[^\s@]+\.[^\s@]{2,}$')
FORM_VARIANTS = frozenset({'footer', 'modal', 'service', 'analysis'})
_SOURCE_RE = re.compile(r'^/[\w\-./]{0,199}$')
_FORM_ID_RE = re.compile(r'^[a-z0-9-]{1,40}$')


def clean_form_variant(raw: str) -> str:
    value = (raw or '').strip()
    if value in FORM_VARIANTS:
        return value
    return 'footer'


def clean_form_id(raw: str) -> str:
    value = (raw or '').strip()
    if _FORM_ID_RE.match(value):
        return value
    return 'lead-form'


def clean_source_page(raw: str) -> str:
    """Лише внутрішній шлях. POST іде на /leads/submit/, тож шлях береться з прихованого поля."""
    value = (raw or '').strip()
    if (
        len(value) > 200
        or not _SOURCE_RE.match(value)
        or value.startswith('//')
        or '//' in value
        or '..' in value
    ):
        return ''
    return value


# --- Атрибуція реклами, згоди, аналітика (приховані поля) ---------------------

ADS_CLICK_FIELDS = ('gclid', 'gbraid', 'wbraid')
UTM_FIELDS = ('utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'utm_content')
ATTRIBUTION_FIELDS = ADS_CLICK_FIELDS + UTM_FIELDS
CONSENT_FIELDS = ('consent_marketing', 'consent_analytics')
TRACKING_FIELDS = ('lead_id', 'client_id', 'form_id') + CONSENT_FIELDS + ATTRIBUTION_FIELDS

ATTRIBUTION_MAX_LENGTH = 255
CLIENT_ID_MAX_LENGTH = 128
FORM_ID_MAX_LENGTH = 64

_CONTROL_RE = re.compile(r'[\x00-\x1f\x7f]')
_CLICK_ID_RE = re.compile(r'^[A-Za-z0-9_\-]+$')
_LEAD_ID_RE = re.compile(r'^[A-Za-z0-9_\-]{1,64}$')
_TRACKING_FORM_ID_RE = re.compile(r'^[A-Za-z0-9_\-]{1,64}$')

# form_id (без «#») → form_type у події vartisLeadSubmitted
FORM_TYPE_BY_FORM_ID = {
    'lead-form-footer': 'footer',
    'lead-form-modal': 'popup',
    'lead-form-analysis': 'analysis',
    'lead-form-service': 'service',
    'lead-form-deep': 'deep_analytics',
}
# Запасний варіант за form_variant, якщо form_id незнайомий або порожній.
FORM_TYPE_BY_VARIANT = {
    'footer': 'footer',
    'modal': 'popup',
    'analysis': 'analysis',
    'service': 'service',
}
DEFAULT_FORM_TYPE = 'footer'


def _plain(raw, max_length: int) -> str:
    """Без керівних символів, регістр зберігається; зайве обрізається, а не відхиляє заявку."""
    value = _CONTROL_RE.sub('', str(raw or '')).strip()
    return value[:max_length]


def clean_attribution_value(raw) -> str:
    return _plain(raw, ATTRIBUTION_MAX_LENGTH)


def clean_click_id(raw) -> str:
    """gclid/gbraid/wbraid: лише безпечні символи (A-Za-z0-9_-), регістр зберігається."""
    value = clean_attribution_value(raw)
    return value if _CLICK_ID_RE.match(value) else ''


def clean_consent_value(raw) -> str:
    value = str(raw or '').strip().lower()
    if value in {'granted', 'denied', 'none'}:
        return value
    return 'none'


def clean_tracking_form_id(raw) -> str:
    value = str(raw or '').strip().lstrip('#').strip()
    return value if _TRACKING_FORM_ID_RE.match(value) else ''


def form_type_for(form_id: str, variant: str = '') -> str:
    key = str(form_id or '').strip().lstrip('#').strip().lower()
    if key in FORM_TYPE_BY_FORM_ID:
        return FORM_TYPE_BY_FORM_ID[key]
    return FORM_TYPE_BY_VARIANT.get(variant, DEFAULT_FORM_TYPE)


def normalize_ua_phone(raw: str) -> str | None:
    """Повертає +380XXXXXXXXX або None, якщо формат не UA."""
    digits = re.sub(r'\D', '', (raw or '').strip())
    if digits.startswith('380') and len(digits) == 12:
        return f'+{digits}'
    if digits.startswith('0') and len(digits) == 10:
        return f'+380{digits[1:]}'
    return None


class LeadForm(forms.ModelForm):
    honeypot = forms.CharField(required=False, widget=forms.TextInput(attrs={
        'tabindex': '-1',
        'autocomplete': 'off',
        'aria-hidden': 'true',
        'class': 'lead-form__honeypot',
    }))
    # Приховані поля аналітики: усі необовʼязкові й ніколи не блокують заявку.
    lead_id = forms.CharField(required=False, widget=forms.HiddenInput)
    client_id = forms.CharField(required=False, widget=forms.HiddenInput)
    form_id = forms.CharField(required=False, widget=forms.HiddenInput)
    consent_marketing = forms.CharField(required=False, widget=forms.HiddenInput)
    consent_analytics = forms.CharField(required=False, widget=forms.HiddenInput)
    gclid = forms.CharField(required=False, widget=forms.HiddenInput)
    gbraid = forms.CharField(required=False, widget=forms.HiddenInput)
    wbraid = forms.CharField(required=False, widget=forms.HiddenInput)
    utm_source = forms.CharField(required=False, widget=forms.HiddenInput)
    utm_medium = forms.CharField(required=False, widget=forms.HiddenInput)
    utm_campaign = forms.CharField(required=False, widget=forms.HiddenInput)
    utm_term = forms.CharField(required=False, widget=forms.HiddenInput)
    utm_content = forms.CharField(required=False, widget=forms.HiddenInput)

    class Meta:
        model = Lead
        fields = ('name', 'phone', 'email', 'message', 'consent') + TRACKING_FIELDS
        error_messages = {
            'name': {'required': "Поле обовʼязкове для заповнення"},
            'phone': {'required': "Поле обовʼязкове для заповнення"},
            'email': {
                'required': "Поле обовʼязкове для заповнення",
                'invalid': 'Введіть коректну електронну пошту',
            },
            'consent': {'required': 'Потрібна згода на обробку даних'},
        }
        widgets = {
            'name': forms.TextInput(attrs={
                'autocomplete': 'name',
                'class': 'lead-form__input',
                'minlength': '2',
                'maxlength': '120',
                'data-validate': 'name',
            }),
            'phone': forms.TextInput(attrs={
                'type': 'tel',
                'autocomplete': 'tel',
                'inputmode': 'tel',
                'placeholder': '+380 XX XXX XX XX',
                'class': 'lead-form__input',
                'data-validate': 'phone',
                # +380XXXXXXXXX / 0XXXXXXXXX (+ пробіли в масці) — більше не вводити
                'maxlength': '17',
                'data-phone-max-digits': '12',
            }),
            'email': forms.EmailInput(attrs={
                'autocomplete': 'email',
                'inputmode': 'email',
                'placeholder': 'user@domain.com',
                'class': 'lead-form__input',
                'data-validate': 'email',
            }),
            'message': forms.Textarea(attrs={
                'rows': 3,
                'class': 'lead-form__textarea',
                'maxlength': str(LEAD_MESSAGE_MAX_LENGTH),
                'data-validate': 'message',
            }),
            'consent': forms.CheckboxInput(attrs={
                'class': 'lead-form__checkbox',
                'data-validate': 'consent',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['email'].required = True
        self.fields['consent'].required = True
        self.fields['name'].label = _modal_value('name_label', "Імʼя")
        self.fields['phone'].label = _modal_value('phone_label', 'Телефон')
        self.fields['email'].label = _modal_value('email_label', 'Email')
        self.fields['message'].label = _modal_value('message_label', 'Коротко про завдання')
        self.fields['phone'].widget.attrs['placeholder'] = _modal_value(
            'phone_placeholder', '+380 XX XXX XX XX'
        )
        self.fields['email'].widget.attrs['placeholder'] = _modal_value(
            'email_placeholder', 'user@domain.com'
        )
        self.fields['message'].widget.attrs['placeholder'] = _modal_value(
            'message_placeholder', ''
        )
        required = _modal_value('error_required', "Поле обовʼязкове для заповнення")
        self.fields['name'].error_messages['required'] = required
        self.fields['phone'].error_messages['required'] = required
        self.fields['email'].error_messages['required'] = required
        self.fields['email'].error_messages['invalid'] = _modal_value(
            'error_email', 'Введіть коректну електронну пошту',
        )
        self.fields['consent'].error_messages['required'] = _modal_value(
            'error_consent', 'Потрібна згода на обробку даних',
        )
        if self.is_bound:
            for name in self.fields:
                if self.errors.get(name):
                    css = self.fields[name].widget.attrs.get('class', '')
                    if 'is-invalid' not in css.split():
                        self.fields[name].widget.attrs['class'] = f'{css} is-invalid'.strip()
                    self.fields[name].widget.attrs['aria-invalid'] = 'true'

    def clean_name(self):
        name = re.sub(r'\s+', ' ', (self.cleaned_data.get('name') or '').strip())
        if len(name) < 2:
            raise forms.ValidationError(_modal_value('error_required', "Поле обовʼязкове для заповнення"))
        if not NAME_RE.match(name):
            raise forms.ValidationError(
                _modal_value(
                    'error_name',
                    "Імʼя може містити лише літери, пробіл, дефіс або апостроф",
                )
            )
        return name

    def clean_phone(self):
        phone = (self.cleaned_data.get('phone') or '').strip()
        if not phone:
            raise forms.ValidationError(_modal_value('error_required', "Поле обовʼязкове для заповнення"))
        normalized = normalize_ua_phone(phone)
        if not normalized:
            raise forms.ValidationError(
                _modal_value(
                    'error_phone',
                    'Введіть номер у форматі +380XXXXXXXXX або 0XXXXXXXXX',
                )
            )
        return normalized

    def clean_email(self):
        email = (self.cleaned_data.get('email') or '').strip()
        if not email:
            raise forms.ValidationError(_modal_value('error_required', "Поле обовʼязкове для заповнення"))
        if not EMAIL_RE.match(email):
            raise forms.ValidationError(
                _modal_value('error_email', 'Введіть коректну електронну пошту')
            )
        return email.lower()

    def clean_message(self):
        message = (self.cleaned_data.get('message') or '').strip()
        if len(message) > LEAD_MESSAGE_MAX_LENGTH:
            raise forms.ValidationError(
                _modal_value(
                    'error_message',
                    'Повідомлення має містити не більше 2000 символів',
                )
            )
        return message

    def clean_consent(self):
        consent = self.cleaned_data.get('consent')
        if not consent:
            raise forms.ValidationError(
                _modal_value('error_consent', 'Потрібна згода на обробку даних')
            )
        return consent

    def clean_lead_id(self):
        value = str(self.cleaned_data.get('lead_id') or '').strip()
        if not _LEAD_ID_RE.match(value):
            return ''
        # Дублікат (повторне надсилання) не блокує заявку: id згенерується заново.
        if Lead.objects.filter(lead_id=value).exists():
            return ''
        return value

    def clean_client_id(self):
        return _plain(self.cleaned_data.get('client_id'), CLIENT_ID_MAX_LENGTH)

    def clean_form_id(self):
        return clean_tracking_form_id(self.cleaned_data.get('form_id'))

    def clean_consent_marketing(self):
        return clean_consent_value(self.cleaned_data.get('consent_marketing'))

    def clean_consent_analytics(self):
        return clean_consent_value(self.cleaned_data.get('consent_analytics'))

    def clean_gclid(self):
        return clean_click_id(self.cleaned_data.get('gclid'))

    def clean_gbraid(self):
        return clean_click_id(self.cleaned_data.get('gbraid'))

    def clean_wbraid(self):
        return clean_click_id(self.cleaned_data.get('wbraid'))

    def clean_utm_source(self):
        return clean_attribution_value(self.cleaned_data.get('utm_source'))

    def clean_utm_medium(self):
        return clean_attribution_value(self.cleaned_data.get('utm_medium'))

    def clean_utm_campaign(self):
        return clean_attribution_value(self.cleaned_data.get('utm_campaign'))

    def clean_utm_term(self):
        return clean_attribution_value(self.cleaned_data.get('utm_term'))

    def clean_utm_content(self):
        return clean_attribution_value(self.cleaned_data.get('utm_content'))

    def clean_honeypot(self):
        if self.cleaned_data.get('honeypot'):
            raise forms.ValidationError('Spam detected')
        return ''
