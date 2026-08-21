from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone

from ...permissions import agency_required
from ...services import (
    AGENCY_AGENT_METRICS,
    REVENUE_METRICS,
    AgencyAnalytics,
    CompanyAccessService,
    Period,
)


@agency_required
def dashboard(request):
    service = CompanyAccessService.for_user(request.user)
    analytics = AgencyAnalytics(service.agency)
    period = Period.resolve(request)
    today = timezone.localdate()

    meetings_today = service.meetings().filter(date=today)

    return render(request, 'agency/dashboard.html', service.context(
        section='dashboard',
        period=period,
        periods=analytics.periods(),
        kpis=analytics.kpis(period),
        pending_actions=analytics.pending_actions(),
        recent_activity=analytics.recent_activity(8),
        agent_metrics=AGENCY_AGENT_METRICS,
        revenue_metrics=REVENUE_METRICS,
        stats=service.stats(),
        meetings_today=meetings_today,
        meetings_today_total=meetings_today.count(),
        meetings_today_completed=meetings_today.filter(completed=True).count(),
    ))


@agency_required
def dashboard_data(request):
    service = CompanyAccessService.for_user(request.user)
    analytics = AgencyAnalytics(service.agency)
    payload = analytics.payload(
        Period.resolve(request),
        agent_metric=request.GET.get('agent_metric', 'properties'),
        revenue_metric=request.GET.get('revenue_metric', 'volume'),
    )
    return JsonResponse(payload)
