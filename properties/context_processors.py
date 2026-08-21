from django.urls import reverse

from .permissions import Role, agency_of, get_role
from .services import FavoriteService


def navigation(request):
    user = getattr(request, 'user', None)
    role = get_role(user)

    dashboards = {
        Role.SUPERADMIN: ('superadmin:dashboard', 'Paneli SuperAdmin'),
        Role.AGENCY:     ('agency:dashboard', 'Paneli i Agjencisë'),
        Role.AGENT:      ('agent:dashboard', 'Paneli i Agjentit'),
        Role.USER:       ('account:dashboard', 'Llogaria ime'),
    }

    dashboard_url = None
    dashboard_label = None
    if role in dashboards:
        url_name, dashboard_label = dashboards[role]
        dashboard_url = reverse(url_name)

    return {
        'user_role':        role,
        'is_superadmin':    role == Role.SUPERADMIN,
        'is_agency_user':   role == Role.AGENCY,
        'is_agent_user':    role == Role.AGENT,
        'is_customer':      role == Role.USER,
        'current_agency':   agency_of(user),
        'dashboard_url':    dashboard_url,
        'dashboard_label':  dashboard_label,
        'favorites_count':  FavoriteService.count_for(user),
    }
