from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from ...forms import InquiryForm, PropertySearchForm, VisitRequestForm
from ...http import client_ip, page_meta
from ...models import Property
from ...ratelimit import public_form_rate_limit
from ...services import FavoriteService, LeadService, PropertyService, SearchService


def property_list(request):
    filters, queryset = SearchService.search_from_request(request)
    total = queryset.count()
    page = SearchService.paginate(queryset, request.GET.get('page'))

    facets = SearchService.facets()

    return render(request, 'public/property_list.html', {
        'page_obj':      page,
        'properties':    page.object_list,
        'total':         total,
        'filters':       filters,
        'facets':        facets,
        'search_form':   PropertySearchForm(request.GET or None, cities=facets['cities']),
        'querystring':   filters.querystring(),
        'favorite_ids':  FavoriteService.ids_for(request.user),
        'view_mode':     'grid' if request.GET.get('view') != 'list' else 'list',
    })


def property_map(request):
    filters, queryset = SearchService.search_from_request(request)
    facets = SearchService.facets()

    return render(request, 'public/property_map.html', {
        'filters':     filters,
        'facets':      facets,
        'search_form': PropertySearchForm(request.GET or None, cities=facets['cities']),
        'total':       queryset.count(),
        'querystring': filters.querystring(),
    })


def property_map_data(request):
    _filters, queryset = SearchService.search_from_request(request)
    return JsonResponse({'markers': SearchService.map_markers(queryset)})


def property_detail(request, slug):
    prop = get_object_or_404(
        Property.objects.select_related('agent', 'agency').prefetch_related('images'),
        slug=slug,
    )

    if not prop.available and not request.user.is_staff:
        messages.info(request, 'Kjo pronë nuk është më e disponueshme.')

    PropertyService.register_view(prop)

    return render(request, 'public/property_detail.html', {
        'property':      prop,
        'images':        prop.gallery(),
        'features':      prop.active_features(),
        'similar':       PropertyService.similar(prop),
        'inquiry_form':  InquiryForm(),
        'visit_form':    VisitRequestForm(),
        'is_favorite':   prop.pk in FavoriteService.ids_for(request.user),
        'agent_listings': (
            Property.objects.published().filter(agent=prop.agent).exclude(pk=prop.pk)[:3]
            if prop.agent else []
        ),
        **page_meta(
            request,
            title=f'{prop.title} — {prop.city}',
            description=prop.description or f'{prop.get_type_display()} në {prop.city}.',
            image_url=prop.cover_url,
            kind='article',
        ),
    })


@public_form_rate_limit('inquiry')
@require_POST
def property_inquiry(request, slug):
    prop = get_object_or_404(Property, slug=slug)
    form = InquiryForm(request.POST)

    if form.is_valid():
        LeadService.create_inquiry(
            form,
            prop=prop,
            user=request.user,
            source='property_detail',
            ip_address=client_ip(request),
        )
        messages.success(request, 'Kërkesa juaj u dërgua! Agjenti do t\'ju kontaktojë së shpejti.')
        return redirect('property_detail', slug=slug)

    return render(request, 'public/property_detail.html', {
        'property':     prop,
        'images':       prop.gallery(),
        'features':     prop.active_features(),
        'similar':      PropertyService.similar(prop),
        'inquiry_form': form,
        'visit_form':   VisitRequestForm(),
        'is_favorite':  prop.pk in FavoriteService.ids_for(request.user),
        'open_form':    'inquiry',
    }, status=400)


@public_form_rate_limit('visit')
@require_POST
def visit_request(request, slug):
    prop = get_object_or_404(Property, slug=slug)
    form = VisitRequestForm(request.POST)

    if form.is_valid():
        LeadService.create_visit_request(
            form, prop, user=request.user, ip_address=client_ip(request),
        )
        messages.success(request, 'Kërkesa juaj për vizitë u dërgua me sukses!')
    else:
        messages.error(request, 'Ju lutem plotësoni saktë emrin dhe telefonin.')

    return redirect('property_detail', slug=slug)
