from django.http import JsonResponse
from django.shortcuts import render

from ...permissions import customer_required
from ...services import AccountAnalytics, FavoriteService, Period


@customer_required
def dashboard(request):
    analytics = AccountAnalytics(request.user)
    period = Period.resolve(request)

    return render(request, 'account/dashboard.html', {
        'section': 'dashboard',
        'period': period,
        'periods': analytics.periods(),
        'kpis': analytics.kpis(period),
        'pending_actions': analytics.pending_actions(),
        'recent_activity': analytics.recent_activity(8),
        'recent_favorites': FavoriteService.list_for(request.user)[:4],
        'favorite_ids': FavoriteService.ids_for(request.user),
    })


@customer_required
def dashboard_data(request):
    analytics = AccountAnalytics(request.user)
    return JsonResponse(analytics.payload(Period.resolve(request)))
