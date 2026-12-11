import json

from django.shortcuts import render
from django.views.decorators.http import require_POST

from .forms import LeadForm, clean_form_id, clean_form_variant, clean_source_page, form_type_for
from .services import notify_lead
from .throttle import lead_submit_limited

LEAD_SUBMITTED_EVENT = 'vartisLeadSubmitted'
_RATE_LIMIT_MESSAGE = 'Забагато спроб. Спробуйте через кілька хвилин.'


@require_POST
def lead_submit(request):
    variant = clean_form_variant(request.POST.get('form_variant', ''))
    form_id = clean_form_id(request.POST.get('form_id', ''))
    is_modal = variant == 'modal'
    template = 'leads/partials/modal_panel.html' if is_modal else 'leads/partials/form.html'
    context = {
        'form_variant': variant,
        'form_id': form_id,
    }

    if lead_submit_limited(request):
        form = LeadForm(request.POST)
        form.add_error(None, _RATE_LIMIT_MESSAGE)
        return render(request, template, {'lead_form': form, **context}, status=429)

    if (request.POST.get('honeypot') or '').strip():
        return render(request, 'leads/partials/thanks.html', {
            'variant': 'modal' if is_modal else variant,
        })

    form = LeadForm(request.POST)
    if form.is_valid():
        lead = form.save(commit=False)
        lead.source_page = clean_source_page(request.POST.get('source_page', ''))
        lead.save()
        notify_lead(lead)
        response = render(request, 'leads/partials/thanks.html', {
            'variant': 'modal' if is_modal else variant,
        })
        # Подія для GTM/dataLayer: ЛИШЕ після фактичного збереження заявки
        # (не на honeypot, не на 422, не на 429).
        response['HX-Trigger'] = json.dumps({
            LEAD_SUBMITTED_EVENT: {
                'lead_id': lead.lead_id,
                'form_id': lead.form_id,
                'form_type': form_type_for(lead.form_id, variant),
            },
        })
        return response

    return render(
        request,
        template,
        {'lead_form': form, **context},
        status=422,
    )
