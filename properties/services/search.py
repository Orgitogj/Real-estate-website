from django.core.paginator import Paginator
from django.db.models import Count, Q

from ..filters import PropertyFilters
from ..models import Property


class SearchService:

    DEFAULT_PAGE_SIZE = 12

    ORDERING = {
        'newest':     ['-created_at'],
        'oldest':     ['created_at'],
        'price_asc':  ['price', '-created_at'],
        'price_desc': ['-price', '-created_at'],
        'area_asc':   ['area_m2', '-created_at'],
        'area_desc':  ['-area_m2', '-created_at'],
        'featured':   ['-is_featured', '-created_at'],
    }


    @classmethod
    def search(cls, filters, base_queryset=None):
        queryset = base_queryset if base_queryset is not None else Property.objects.published()
        queryset = cls._apply_filters(queryset, filters)
        queryset = cls._apply_sorting(queryset, filters.sort)
        return queryset.with_relations()

    @classmethod
    def search_from_request(cls, request, base_queryset=None):
        filters = PropertyFilters.from_query(request.GET)
        return filters, cls.search(filters, base_queryset)

    @classmethod
    def paginate(cls, queryset, page_number, page_size=None):
        paginator = Paginator(queryset, page_size or cls.DEFAULT_PAGE_SIZE)
        return paginator.get_page(page_number)


    @classmethod
    def _apply_filters(cls, queryset, f):
        if f.transaction:
            queryset = queryset.filter(transaction=f.transaction)
        if f.type:
            queryset = queryset.filter(type=f.type)
        if f.status:
            queryset = queryset.filter(status=f.status)
        if f.city:
            queryset = queryset.filter(city__icontains=f.city)
        if f.neighborhood:
            queryset = queryset.filter(neighborhood__icontains=f.neighborhood)
        if f.furnishing:
            queryset = queryset.filter(furnishing=f.furnishing)

        if f.min_price is not None:
            queryset = queryset.filter(price__gte=f.min_price)
        if f.max_price is not None:
            queryset = queryset.filter(price__lte=f.max_price)
        if f.min_area is not None:
            queryset = queryset.filter(area_m2__gte=f.min_area)
        if f.max_area is not None:
            queryset = queryset.filter(area_m2__lte=f.max_area)

        if f.bedrooms is not None:
            queryset = queryset.filter(bedrooms__gte=f.bedrooms)
        if f.bathrooms is not None:
            queryset = queryset.filter(bathrooms__gte=f.bathrooms)

        if f.agency is not None:
            queryset = queryset.filter(Q(agency_id=f.agency) | Q(agent__agency_id=f.agency))
        if f.agent is not None:
            queryset = queryset.filter(agent_id=f.agent)

        for feature in f.features:
            queryset = queryset.filter(**{feature: True})

        if f.bbox:
            sw_lat, sw_lng, ne_lat, ne_lng = f.bbox
            queryset = queryset.filter(
                latitude__gte=min(sw_lat, ne_lat),
                latitude__lte=max(sw_lat, ne_lat),
                longitude__gte=min(sw_lng, ne_lng),
                longitude__lte=max(sw_lng, ne_lng),
            )

        if f.q:
            queryset = cls._apply_text_search(queryset, f.q)

        return queryset

    @classmethod
    def _apply_text_search(cls, queryset, term):
        lookup = (
            Q(title__icontains=term)        |
            Q(description__icontains=term)  |
            Q(location__icontains=term)     |
            Q(city__icontains=term)         |
            Q(neighborhood__icontains=term) |
            Q(reference__iexact=term)       |
            Q(reference__icontains=term)
        )
        digits = term.strip().lstrip('#').replace('VE-', '').replace('ve-', '')
        if digits.isdigit():
            lookup |= Q(pk=int(digits))
        return queryset.filter(lookup)


    @classmethod
    def _apply_sorting(cls, queryset, sort):
        return queryset.order_by(*cls.ORDERING.get(sort, cls.ORDERING['newest']))


    @classmethod
    def facets(cls, base_queryset=None):
        queryset = base_queryset if base_queryset is not None else Property.objects.published()
        return {
            'cities': list(
                queryset.exclude(city='')
                .values_list('city', flat=True)
                .distinct().order_by('city')
            ),
            'neighborhoods': list(
                queryset.exclude(neighborhood='')
                .values_list('neighborhood', flat=True)
                .distinct().order_by('neighborhood')
            ),
            'types':        Property.TYPE_CHOICES,
            'transactions': Property.TRANSACTION_CHOICES,
            'statuses':     Property.STATUS_CHOICES,
            'furnishings':  Property.FURNISHING_CHOICES,
            'features':     Property.FEATURE_FIELDS,
            'sorts':        PropertyFilters.SORT_OPTIONS,
        }

    @classmethod
    def city_counts(cls, limit=8):
        return list(
            Property.objects.published()
            .exclude(city='')
            .values('city')
            .annotate(total=Count('id'))
            .order_by('-total')[:limit]
        )

    @classmethod
    def type_counts(cls):
        raw = {
            row['type']: row['total']
            for row in Property.objects.published().values('type').annotate(total=Count('id'))
        }
        return [
            {'key': key, 'label': label, 'total': raw.get(key, 0)}
            for key, label in Property.TYPE_CHOICES
        ]

    @classmethod
    def map_markers(cls, queryset, limit=300):
        rows = queryset.geolocated()[:limit]
        markers = []
        for prop in rows:
            markers.append({
                'id':        prop.pk,
                'title':     prop.title,
                'slug':      prop.slug,
                'url':       prop.get_absolute_url(),
                'reference': prop.listing_id,
                'price':     float(prop.price),
                'currency':  prop.currency_symbol,
                'city':      prop.city,
                'address':   prop.location,
                'type':      prop.get_type_display(),
                'transaction': prop.get_transaction_display(),
                'bedrooms':  prop.bedrooms,
                'bathrooms': prop.bathrooms,
                'area':      prop.area_m2,
                'lat':       float(prop.latitude),
                'lng':       float(prop.longitude),
                'image':     prop.cover_url,
            })
        return markers
