from django.contrib import messages
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from ...forms import LeadReplyForm, ValuationStatusForm
from ...models import Inquiry, PropertyValuation, VisitRequest
from ...permissions import agency_required
from ...services import CompanyAccessService, LeadService, ValuationService


@agency_required
def lead_list(request):
    service = CompanyAccessService.for_user(request.user)
    leads = LeadService.filter_leads(
        service.inquiries(),
        search=request.GET.get('q', '').strip(),
        status=request.GET.get('status', ''),
    ).order_by('-created_at')

    page = Paginator(leads, 15).get_page(request.GET.get('page'))

    return render(request, 'agency/leads.html', service.context(
        section='leads',
        page_obj=page,
        leads=page.object_list,
        total=leads.count(),
        statuses=Inquiry.STATUS_CHOICES,
        q=request.GET.get('q', ''),
        active_status=request.GET.get('status', ''),
        reply_form=LeadReplyForm(),
    ))


@agency_required
@require_POST
def lead_reply(request, pk):
    service = CompanyAccessService.for_user(request.user)
    service.access.assert_can_modify()

    lead = get_object_or_404(service.inquiries(), pk=pk)
    form = LeadReplyForm(request.POST)

    if form.is_valid():
        LeadService.reply(lead, form.cleaned_data['reply'], form.cleaned_data['status'])
        messages.success(request, 'Përgjigja u dërgua me sukses.')
    else:
        messages.error(request, 'Përgjigja nuk mund të jetë bosh.')

    return redirect('agency:leads')


@agency_required
@require_POST
def lead_status(request, pk):
    service = CompanyAccessService.for_user(request.user)
    service.access.assert_can_modify()

    lead = get_object_or_404(service.inquiries(), pk=pk)
    if LeadService.set_status(lead, request.POST.get('status', '')):
        messages.success(request, 'Statusi u përditësua.')
    else:
        messages.error(request, 'Status i pavlefshëm.')

    return redirect('agency:leads')


@agency_required
@require_POST
def lead_delete(request, pk):
    service = CompanyAccessService.for_user(request.user)
    service.access.assert_can_modify()

    lead = get_object_or_404(service.inquiries(), pk=pk)
    lead.delete()
    messages.success(request, 'Kërkesa u fshi.')
    return redirect('agency:leads')


@agency_required
def visit_list(request):
    service = CompanyAccessService.for_user(request.user)
    visits = service.visit_requests()

    status = request.GET.get('status', '')
    if status in dict(VisitRequest.STATUS_CHOICES):
        visits = visits.filter(status=status)

    page = Paginator(visits.order_by('-created_at'), 15).get_page(request.GET.get('page'))

    return render(request, 'agency/visits.html', service.context(
        section='visits',
        page_obj=page,
        visits=page.object_list,
        total=visits.count(),
        statuses=VisitRequest.STATUS_CHOICES,
        active_status=status,
    ))


@agency_required
def valuation_list(request):
    service = CompanyAccessService.for_user(request.user)
    valuations = ValuationService.filter_requests(
        service.valuations(),
        search=request.GET.get('q', '').strip(),
        status=request.GET.get('status', ''),
    ).order_by('-created_at')

    page = Paginator(valuations, 15).get_page(request.GET.get('page'))

    return render(request, 'agency/valuations.html', service.context(
        section='valuations',
        page_obj=page,
        valuations=page.object_list,
        total=valuations.count(),
        statuses=PropertyValuation.STATUS_CHOICES,
        q=request.GET.get('q', ''),
        active_status=request.GET.get('status', ''),
        status_form=ValuationStatusForm(),
    ))


@agency_required
@require_POST
def valuation_status(request, pk):
    service = CompanyAccessService.for_user(request.user)
    service.access.assert_can_modify()

    valuation = get_object_or_404(service.valuations(), pk=pk)
    if ValuationService.set_status(valuation, request.POST.get('status', '')):
        messages.success(request, 'Statusi u përditësua.')
    else:
        messages.error(request, 'Status i pavlefshëm.')

    return redirect('agency:valuations')
