from django.shortcuts import get_object_or_404, render

from ...forms import InquiryForm
from ...http import page_meta
from ...models import Agency, Agent
from ...services import AgencyService, AgentService, FavoriteService, SearchService


def agent_list(request):
    search = request.GET.get('q', '').strip()
    specialization = request.GET.get('specialization', '')
    agents = AgentService.public_directory(search=search, specialization=specialization)

    return render(request, 'public/agent_list.html', {
        'agents': agents,
        'total': agents.count(),
        'q': search,
        'specialization': specialization,
        'specializations': Agent.SPECIALIZATION_CHOICES,
    })


def agent_detail(request, pk):
    agent = get_object_or_404(
        Agent.objects.select_related('agency'), pk=pk, is_active=True,
    )

    filters, listings = SearchService.search_from_request(
        request, base_queryset=agent.property_set.filter(available=True),
    )
    page = SearchService.paginate(listings, request.GET.get('page'), page_size=9)

    return render(request, 'public/agent_detail.html', {
        'agent':        agent,
        'page_obj':     page,
        'properties':   page.object_list,
        'total':        listings.count(),
        'filters':      filters,
        'facets':       SearchService.facets(agent.property_set.filter(available=True)),
        'querystring':  filters.querystring(),
        'inquiry_form': InquiryForm(),
        'favorite_ids': FavoriteService.ids_for(request.user),
        'stats':        AgentService.stats(agent),
        **page_meta(
            request,
            title=f'{agent.full_name} — {agent.agency.name}' if agent.agency else agent.full_name,
            description=agent.bio or 'Agjent i pasurive të paluajtshme.',
            image_url=agent.photo.url if agent.photo else None,
            kind='profile',
        ),
    })


def agency_list(request):
    search = request.GET.get('q', '').strip()
    agencies = AgencyService.public_directory(search=search)

    return render(request, 'public/agency_list.html', {
        'agencies': agencies,
        'total': agencies.count(),
        'q': search,
    })


def agency_detail(request, slug):
    agency = get_object_or_404(Agency, slug=slug, is_active=True)

    base = agency.properties.filter(available=True)
    filters, listings = SearchService.search_from_request(request, base_queryset=base)
    page = SearchService.paginate(listings, request.GET.get('page'), page_size=9)

    return render(request, 'public/agency_detail.html', {
        'agency':       agency,
        'agents':       agency.agents.filter(is_active=True).order_by('full_name'),
        'page_obj':     page,
        'properties':   page.object_list,
        'total':        listings.count(),
        'filters':      filters,
        'facets':       SearchService.facets(base),
        'querystring':  filters.querystring(),
        'inquiry_form': InquiryForm(),
        'favorite_ids': FavoriteService.ids_for(request.user),
        **page_meta(
            request,
            title=agency.name,
            description=agency.description or (
                f'Agjenci e pasurive të paluajtshme në {agency.city}.'
                if agency.city else 'Agjenci e pasurive të paluajtshme.'
            ),
            image_url=agency.logo.url if agency.logo else None,
        ),
    })
