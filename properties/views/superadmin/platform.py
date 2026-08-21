from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import render

from ...models import Agency, Agent, Inquiry, Property
from ...permissions import get_role, readonly, superadmin_required
from ...services import AgencyService, ReportService, SearchService


@superadmin_required
@readonly
def property_list(request):
    filters, queryset = SearchService.search_from_request(
        request, base_queryset=Property.objects.all(),
    )
    page = Paginator(queryset, 20).get_page(request.GET.get('page'))

    return render(request, 'superadmin/properties.html', {
        'section': 'properties',
        'page_obj':   page,
        'properties': page.object_list,
        'total':      queryset.count(),
        'filters':    filters,
        'facets':     SearchService.facets(Property.objects.all()),
        'agencies':   Agency.objects.order_by('name'),
    })


@superadmin_required
@readonly
def agent_list(request):
    agents = Agent.objects.select_related('agency').annotate(
        listings_total=Count('property', distinct=True),
        leads_total=Count('inquiries', distinct=True),
    )

    search = request.GET.get('q', '').strip()
    agency_id = request.GET.get('agency', '')

    if search:
        agents = agents.filter(
            Q(full_name__icontains=search) | Q(email__icontains=search)
        )
    if agency_id.isdigit():
        agents = agents.filter(agency_id=int(agency_id))

    page = Paginator(agents.order_by('full_name'), 20).get_page(request.GET.get('page'))

    return render(request, 'superadmin/agents.html', {
        'section': 'agents',
        'page_obj': page,
        'agents':   page.object_list,
        'total':    agents.count(),
        'q':        search,
        'agencies': Agency.objects.order_by('name'),
        'active_agency': agency_id,
    })


@superadmin_required
@readonly
def user_list(request):
    users = User.objects.select_related('agency', 'agent_profile').order_by('-date_joined')

    search = request.GET.get('q', '').strip()
    role = request.GET.get('role', '')

    if search:
        users = users.filter(
            Q(username__icontains=search) |
            Q(email__icontains=search) |
            Q(first_name__icontains=search) |
            Q(last_name__icontains=search)
        )

    rows = []
    for user in users:
        user_role = get_role(user)
        if role and user_role != role:
            continue
        rows.append({'user': user, 'role': user_role})

    page = Paginator(rows, 25).get_page(request.GET.get('page'))

    return render(request, 'superadmin/users.html', {
        'section': 'users',
        'page_obj': page,
        'rows':     page.object_list,
        'total':    len(rows),
        'q':        search,
        'active_role': role,
        'roles': [
            ('superadmin', 'SuperAdmin'),
            ('agency', 'Agjenci'),
            ('agent', 'Agjent'),
            ('user', 'Klient'),
        ],
    })


@superadmin_required
@readonly
def lead_list(request):
    leads = Inquiry.objects.select_related('property', 'agent', 'agency')

    status = request.GET.get('status', '')
    agency_id = request.GET.get('agency', '')

    if status in dict(Inquiry.STATUS_CHOICES):
        leads = leads.filter(status=status)
    if agency_id.isdigit():
        leads = leads.filter(agency_id=int(agency_id))

    page = Paginator(leads.order_by('-created_at'), 25).get_page(request.GET.get('page'))

    return render(request, 'superadmin/leads.html', {
        'section': 'leads',
        'page_obj': page,
        'leads':    page.object_list,
        'total':    leads.count(),
        'statuses': Inquiry.STATUS_CHOICES,
        'agencies': Agency.objects.order_by('name'),
        'active_status': status,
        'active_agency': agency_id,
    })


@superadmin_required
@readonly
def reports(request):
    agencies = AgencyService.list_with_stats()

    return render(request, 'superadmin/reports.html', {
        'section': 'reports',
        'stats':    AgencyService.platform_stats(),
        'agencies': agencies,
        'reports':  ReportService.REPORTS,
        'by_city': list(
            Property.objects.values('city')
            .annotate(total=Count('id'))
            .order_by('-total')[:12]
        ),
        'by_type': SearchService.type_counts(),
    })
