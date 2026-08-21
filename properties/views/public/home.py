from django.shortcuts import render

from ...filters import PropertyFilters
from ...forms import PropertySearchForm
from ...models import Post, Testimonial
from ...services import AgencyService, AgentService, FavoriteService, PropertyService, SearchService


def home(request):
    facets = SearchService.facets()

    context = {
        'search_form':         PropertySearchForm(cities=facets['cities']),
        'facets':              facets,
        'filters':             PropertyFilters(),
        'favorite_ids':        FavoriteService.ids_for(request.user),
        'featured_properties': PropertyService.featured(6),
        'latest_properties':   PropertyService.latest(8),
        'type_counts':         SearchService.type_counts(),
        'city_counts':         SearchService.city_counts(6),
        'agents':              AgentService.public_directory()[:4],
        'agencies':            AgencyService.public_directory()[:6],
        'stats':               AgencyService.platform_stats(),
        'testimonials': (
            Testimonial.objects
            .filter(status=Testimonial.STATUS_APPROVED)
            .select_related('agent')
            .order_by('order', '-approved_at')[:6]
        ),
        'posts': (
            Post.objects.filter(status='published')
            .select_related('category', 'author')
            .order_by('-created_at')[:3]
        ),
    }
    return render(request, 'public/home.html', context)
