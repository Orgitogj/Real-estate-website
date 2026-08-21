from django.http import JsonResponse
from django.shortcuts import render

from ...models import Agency, Property
from ...permissions import readonly, superadmin_required
from ...services import AgencyService, AnalyticsService, Period

AGENCY_METRICS = [
    ('properties', 'Prona të listuara'),
    ('sold', 'Të shitura'),
    ('rented', 'Me qira'),
    ('transactions', 'Transaksione'),
    ('volume', 'Vlera'),
]

REVENUE_METRICS = [
    ('volume', 'Vlera'),
    ('transactions', 'Transaksione'),
    ('sales', 'Shitje'),
    ('rentals', 'Qira'),
]


@superadmin_required
@readonly
def dashboard(request):
    period = Period.resolve(request)

    return render(request, 'superadmin/dashboard.html', {
        'section': 'dashboard',
        'period': period,
        'periods': AnalyticsService.periods(),
        'kpis': AnalyticsService.kpis(period),
        'stats': AgencyService.platform_stats(),
        'pending_actions': AnalyticsService.pending_actions(),
        'recent_activity': AnalyticsService.recent_activity(8),
        'agency_metrics': AGENCY_METRICS,
        'revenue_metrics': REVENUE_METRICS,
        'has_properties': Property.objects.exists(),
        'has_agencies': Agency.objects.exists(),
    })


@superadmin_required
@readonly
def dashboard_data(request):
    period = Period.resolve(request)
    payload = AnalyticsService.payload(
        period,
        agency_metric=request.GET.get('agency_metric', 'properties'),
        revenue_metric=request.GET.get('revenue_metric', 'volume'),
    )
    return JsonResponse(payload)
