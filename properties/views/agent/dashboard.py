from django.http import JsonResponse
from django.shortcuts import render

from ...permissions import agent_required, get_user_agent
from ...services import REVENUE_METRICS, AgentAnalytics, AgentService, Period


@agent_required
def dashboard(request):
    agent = get_user_agent(request.user)
    analytics = AgentAnalytics(agent)
    period = Period.resolve(request)

    return render(request, 'agent/dashboard.html', {
        'section': 'dashboard',
        'agent': agent,
        'agency': agent.agency,
        'period': period,
        'periods': analytics.periods(),
        'kpis': analytics.kpis(period),
        'pending_actions': analytics.pending_actions(),
        'recent_activity': analytics.recent_activity(8),
        'revenue_metrics': REVENUE_METRICS,
        'stats': AgentService.stats(agent),
        'recent_properties': (
            agent.property_set.all().prefetch_related('images').order_by('-created_at')[:6]
        ),
    })


@agent_required
def dashboard_data(request):
    analytics = AgentAnalytics(get_user_agent(request.user))
    payload = analytics.payload(
        Period.resolve(request),
        revenue_metric=request.GET.get('revenue_metric', 'volume'),
    )
    return JsonResponse(payload)
