from django.contrib import messages
from django.core.paginator import Paginator
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from ...forms import AgencyCreateForm
from ...http import safe_next
from ...models import Agency, Inquiry, Property, PropertyValuation, VisitRequest
from ...permissions import readonly, superadmin_required
from ...services import (
    AgencyService,
    CompanyAccessService,
    ExportService,
    LeadService,
    ReportService,
    SearchService,
    ValuationService,
)

SECTIONS = [
    {'key': 'overview',   'label': 'Përmbledhje',  'icon': 'fa-gauge-high',     'url': 'superadmin:agency_overview'},
    {'key': 'properties', 'label': 'Pronat',       'icon': 'fa-building',       'url': 'superadmin:agency_properties'},
    {'key': 'agents',     'label': 'Agjentët',     'icon': 'fa-user-tie',       'url': 'superadmin:agency_agents'},
    {'key': 'leads',      'label': 'Kërkesat',     'icon': 'fa-inbox',          'url': 'superadmin:agency_leads'},
    {'key': 'visits',     'label': 'Vizitat',      'icon': 'fa-calendar-check', 'url': 'superadmin:agency_visits'},
    {'key': 'valuations', 'label': 'Vlerësimet',   'icon': 'fa-scale-balanced', 'url': 'superadmin:agency_valuations'},
    {'key': 'clients',    'label': 'Klientët',     'icon': 'fa-users',          'url': 'superadmin:agency_clients'},
    {'key': 'deals',      'label': 'Marrëveshjet', 'icon': 'fa-file-signature', 'url': 'superadmin:agency_deals'},
    {'key': 'reports',    'label': 'Raportet',     'icon': 'fa-chart-column',   'url': 'superadmin:agency_reports'},
]


def _workspace(request, pk, section, **extra):
    service = CompanyAccessService.for_agency_pk(request.user, pk)
    context = service.context(
        sections=SECTIONS,
        active_section=section,
        stats=service.stats(),
        exports=ExportService.DATASETS,
    )
    context.update(extra)
    return service, context


@superadmin_required
@readonly
def agency_list(request):
    agencies = AgencyService.list_with_stats(
        search=request.GET.get('q', '').strip(),
        status=request.GET.get('status', ''),
    )
    page = Paginator(agencies, 20).get_page(request.GET.get('page'))

    return render(request, 'superadmin/agencies.html', {
        'section': 'agencies',
        'page_obj': page,
        'agencies': page.object_list,
        'total':    agencies.count(),
        'q':        request.GET.get('q', ''),
        'active_status': request.GET.get('status', ''),
    })


@superadmin_required
@readonly
def agency_overview(request, pk):
    service, context = _workspace(request, pk, 'overview')
    context.update({
        'agent_performance': service.agent_performance()[:8],
        'recent_properties': service.properties().order_by('-created_at')[:6],
        'recent_leads':      service.inquiries().order_by('-created_at')[:6],
        'recent_visits':     service.visit_requests().order_by('-created_at')[:6],
    })
    return render(request, 'superadmin/agency/overview.html', context)


@superadmin_required
@readonly
def agency_properties(request, pk):
    service, context = _workspace(request, pk, 'properties')
    filters, queryset = SearchService.search_from_request(request, base_queryset=service.properties())
    page = Paginator(queryset, 15).get_page(request.GET.get('page'))

    context.update({
        'page_obj':   page,
        'properties': page.object_list,
        'total':      queryset.count(),
        'filters':    filters,
        'facets':     SearchService.facets(service.properties()),
    })
    return render(request, 'superadmin/agency/properties.html', context)


@superadmin_required
@readonly
def agency_agents(request, pk):
    service, context = _workspace(request, pk, 'agents')
    agents = service.agent_performance()
    search = request.GET.get('q', '').strip()
    if search:
        agents = agents.filter(full_name__icontains=search)

    page = Paginator(agents, 15).get_page(request.GET.get('page'))
    context.update({
        'page_obj': page, 'agents': page.object_list, 'total': agents.count(), 'q': search,
    })
    return render(request, 'superadmin/agency/agents.html', context)


@superadmin_required
@readonly
def agency_leads(request, pk):
    service, context = _workspace(request, pk, 'leads')
    leads = LeadService.filter_leads(
        service.inquiries(),
        search=request.GET.get('q', '').strip(),
        status=request.GET.get('status', ''),
    ).order_by('-created_at')

    page = Paginator(leads, 20).get_page(request.GET.get('page'))
    context.update({
        'page_obj': page, 'leads': page.object_list, 'total': leads.count(),
        'statuses': Inquiry.STATUS_CHOICES,
        'q': request.GET.get('q', ''),
        'active_status': request.GET.get('status', ''),
    })
    return render(request, 'superadmin/agency/leads.html', context)


@superadmin_required
@readonly
def agency_visits(request, pk):
    service, context = _workspace(request, pk, 'visits')
    visits = service.visit_requests()

    status = request.GET.get('status', '')
    if status in dict(VisitRequest.STATUS_CHOICES):
        visits = visits.filter(status=status)

    page = Paginator(visits.order_by('-created_at'), 20).get_page(request.GET.get('page'))
    context.update({
        'page_obj': page, 'visits': page.object_list, 'total': visits.count(),
        'statuses': VisitRequest.STATUS_CHOICES, 'active_status': status,
    })
    return render(request, 'superadmin/agency/visits.html', context)


@superadmin_required
@readonly
def agency_valuations(request, pk):
    service, context = _workspace(request, pk, 'valuations')
    valuations = ValuationService.filter_requests(
        service.valuations(),
        search=request.GET.get('q', '').strip(),
        status=request.GET.get('status', ''),
    ).order_by('-created_at')

    page = Paginator(valuations, 20).get_page(request.GET.get('page'))
    context.update({
        'page_obj': page, 'valuations': page.object_list, 'total': valuations.count(),
        'statuses': PropertyValuation.STATUS_CHOICES,
        'q': request.GET.get('q', ''),
        'active_status': request.GET.get('status', ''),
    })
    return render(request, 'superadmin/agency/valuations.html', context)


@superadmin_required
@readonly
def agency_clients(request, pk):
    service, context = _workspace(request, pk, 'clients')
    clients = service.clients().order_by('-created_at')
    page = Paginator(clients, 20).get_page(request.GET.get('page'))
    context.update({'page_obj': page, 'clients': page.object_list, 'total': clients.count()})
    return render(request, 'superadmin/agency/clients.html', context)


@superadmin_required
@readonly
def agency_deals(request, pk):
    service, context = _workspace(request, pk, 'deals')
    deals = service.deals().order_by('-created_at')
    page = Paginator(deals, 20).get_page(request.GET.get('page'))
    context.update({'page_obj': page, 'deals': page.object_list, 'total': deals.count()})
    return render(request, 'superadmin/agency/deals.html', context)


@superadmin_required
@readonly
def agency_reports(request, pk):
    service, context = _workspace(request, pk, 'reports')
    key = request.GET.get('report', 'properties')

    valid = {report_key for report_key, _label in ReportService.REPORTS}
    if key not in valid:
        key = 'properties'

    date_from, date_to = ReportService.parse_range(request)
    context.update({
        'reports':    ReportService.REPORTS,
        'report_key': key,
        'report':     ReportService.build(service, key, request),
        'date_from':  date_from,
        'date_to':    date_to,
        'property_types': Property.TYPE_CHOICES,
    })
    return render(request, 'superadmin/agency/reports.html', context)


@superadmin_required
@readonly
def agency_export(request, pk, dataset):
    service = CompanyAccessService.for_agency_pk(request.user, pk)
    try:
        return ExportService.export(service, dataset)
    except ValueError:
        raise Http404('Dataset i panjohur.')


@superadmin_required
def agency_add(request):
    form = AgencyCreateForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        data = form.cleaned_data
        agency = AgencyService.create_with_owner(
            name=data['name'],
            nipt=data['nipt'],
            email=data['email'],
            phone=data['phone'],
            password=data['password'],
            description=data.get('description', ''),
            city=data.get('city', ''),
        )
        messages.success(
            request,
            f'Agjencia "{agency.name}" u krijua. Pronari hyn me email: {agency.email}',
        )
        return redirect('superadmin:agencies')

    return render(request, 'superadmin/agency_form.html', {
        'section': 'agencies','form': form})


@superadmin_required
@require_POST
def agency_suspend(request, pk):
    agency = get_object_or_404(Agency, pk=pk)
    agency.is_active = not agency.is_active
    agency.save(update_fields=['is_active'])

    state = 'aktivizua' if agency.is_active else 'pezullua'
    messages.success(request, f'Agjencia "{agency.name}" u {state}.')
    return redirect(safe_next(request, reverse('superadmin:agencies')))
