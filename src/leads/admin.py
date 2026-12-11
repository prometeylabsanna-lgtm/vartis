import csv

from django.contrib import admin
from django.http import HttpResponse
from django.utils import timezone
from unfold.admin import ModelAdmin

from src.core.admin_i18n import BilingualAdminMixin
from src.core.admin_mixins import TopDropdownFiltersMixin

from .models import Lead, LeadModal


OFFLINE_EXPORT_COLUMNS = (
    'lead_id',
    'gclid',
    'gbraid',
    'wbraid',
    'utm_source',
    'utm_medium',
    'utm_campaign',
    'utm_term',
    'utm_content',
    'form_id',
    'status',
    'created_at',
    'status_changed_at',
    'consent_marketing',
    'consent_analytics',
)
_DATETIME_COLUMNS = {'created_at', 'status_changed_at'}
_TEXT_COLUMNS = {'utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'utm_content', 'form_id'}
_FORMULA_PREFIXES = ('=', '+', '-', '@', '\t', '\r')


def _csv_text(value) -> str:
    """Захист від CSV/формул у Excel для вільного тексту (UTM, form_id)."""
    text = str(value or '')
    return f"'{text}" if text.startswith(_FORMULA_PREFIXES) else text


def _csv_cell(lead, column):
    value = getattr(lead, column)
    if column in _DATETIME_COLUMNS:
        return timezone.localtime(value).isoformat() if value else ''
    if column in _TEXT_COLUMNS:
        return _csv_text(value)
    return value or ''


@admin.register(Lead)
class LeadAdmin(TopDropdownFiltersMixin, ModelAdmin):
    list_display = (
        'name',
        'phone',
        'email',
        'lead_id',
        'status',
        'form_id',
        'gclid',
        'consent_marketing',
        'consent_analytics',
        'source_page',
        'created_at',
        'status_changed_at',
    )
    list_filter = ('status', 'consent_marketing', 'consent_analytics', 'created_at')
    search_fields = ('name', 'phone', 'email', 'lead_id', 'gclid')
    readonly_fields = (
        'name',
        'phone',
        'email',
        'message',
        'consent',
        'source_page',
        'created_at',
        'status_changed_at',
        'lead_id',
        'form_id',
        'client_id',
        'consent_marketing',
        'consent_analytics',
        'gclid',
        'gbraid',
        'wbraid',
        'utm_source',
        'utm_medium',
        'utm_campaign',
        'utm_term',
        'utm_content',
    )
    fields = (
        'status',
        'name',
        'phone',
        'email',
        'message',
        'consent',
        'source_page',
        'created_at',
        'status_changed_at',
        'lead_id',
        'form_id',
        'client_id',
        'consent_marketing',
        'consent_analytics',
        'gclid',
        'gbraid',
        'wbraid',
        'utm_source',
        'utm_medium',
        'utm_campaign',
        'utm_term',
        'utm_content',
    )
    actions = ('export_offline_csv',)

    def has_add_permission(self, request):
        return False

    @admin.action(description='Експорт для офлайн-імпорту (CSV без ПДн)')
    def export_offline_csv(self, request, queryset):
        """CSV без імені, телефону, email і повідомлення; заявки зі статусом «Тест» не експортуються."""
        leads = queryset.exclude(status=Lead.Status.TEST).order_by('created_at', 'pk')
        response = HttpResponse(content_type='text/csv; charset=utf-8')
        stamp = timezone.localtime().strftime('%Y%m%d-%H%M%S')
        response['Content-Disposition'] = f'attachment; filename="vartis-leads-offline-{stamp}.csv"'
        writer = csv.writer(response)
        writer.writerow(OFFLINE_EXPORT_COLUMNS)
        for lead in leads.iterator():
            writer.writerow([_csv_cell(lead, column) for column in OFFLINE_EXPORT_COLUMNS])
        return response


@admin.register(LeadModal)
class LeadModalAdmin(BilingualAdminMixin, ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        from django.shortcuts import redirect
        from django.urls import reverse

        LeadModal.load()
        return redirect(reverse("admin:leads_leadmodal_change", args=[1]))
