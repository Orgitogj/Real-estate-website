from functools import wraps

from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.urls import reverse


class Role:
    SUPERADMIN = 'superadmin'
    AGENCY     = 'agency'
    AGENT      = 'agent'
    USER       = 'user'
    ANONYMOUS  = 'anonymous'


def get_role(user):
    if not user or not user.is_authenticated:
        return Role.ANONYMOUS
    if user.is_superuser:
        return Role.SUPERADMIN
    if get_user_agency(user) is not None:
        return Role.AGENCY
    if get_user_agent(user) is not None:
        return Role.AGENT
    return Role.USER


def get_user_agency(user):
    if not user or not user.is_authenticated:
        return None
    return getattr(user, 'agency', None)


def get_user_agent(user):
    if not user or not user.is_authenticated:
        return None
    return getattr(user, 'agent_profile', None)


def agency_of(user):
    agency = get_user_agency(user)
    if agency:
        return agency
    agent = get_user_agent(user)
    return agent.agency if agent else None


def dashboard_url_for(user):
    return {
        Role.SUPERADMIN: reverse('superadmin:dashboard'),
        Role.AGENCY:     reverse('agency:dashboard'),
        Role.AGENT:      reverse('agent:dashboard'),
        Role.USER:       reverse('account:dashboard'),
    }.get(get_role(user), reverse('home'))


def can_view_agency(user, agency):
    if not agency:
        return False
    if is_superadmin(user):
        return True
    return agency_of(user) == agency


def can_export_agency_data(user, agency):
    return can_view_agency(user, agency)


def can_modify_agency(user, agency):
    if not agency:
        return False
    if is_superadmin(user):
        return False
    return get_user_agency(user) == agency


def can_modify_property(user, prop):
    if prop is None or is_superadmin(user):
        return False
    agency = get_user_agency(user)
    if agency and (prop.agency_id == agency.pk or
                   (prop.agent_id and prop.agent.agency_id == agency.pk)):
        return True
    agent = get_user_agent(user)
    return bool(agent and prop.agent_id == agent.pk)


def is_superadmin(user):
    return get_role(user) == Role.SUPERADMIN


def is_agency(user):
    return get_role(user) == Role.AGENCY


def is_agent(user):
    return get_role(user) == Role.AGENT


def is_customer(user):
    return get_role(user) == Role.USER


class AgencyAccess:

    def __init__(self, user, agency):
        self.user   = user
        self.agency = agency

    @property
    def can_view(self):
        return can_view_agency(self.user, self.agency)

    @property
    def can_export(self):
        return can_export_agency_data(self.user, self.agency)

    @property
    def can_modify(self):
        return can_modify_agency(self.user, self.agency)

    @property
    def is_readonly(self):
        return self.can_view and not self.can_modify

    @property
    def mode(self):
        return 'readonly' if self.is_readonly else 'full'

    def assert_can_view(self):
        if not self.can_view:
            raise PermissionDenied('Nuk keni akses në këtë agjenci.')

    def assert_can_modify(self):
        if not self.can_modify:
            raise PermissionDenied(
                'Modaliteti READ-ONLY: ky veprim nuk lejohet për këtë llogari.'
            )

    def __repr__(self):
        return f'<AgencyAccess user={self.user} agency={self.agency} mode={self.mode}>'


def _role_required(predicate, login_url_name):
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect(f'{reverse(login_url_name)}?next={request.get_full_path()}')
            if not predicate(request.user):
                raise PermissionDenied('Roli juaj nuk ka akses në këtë seksion.')
            return view_func(request, *args, **kwargs)
        return _wrapped
    return decorator


superadmin_required = _role_required(is_superadmin, 'superadmin:login')
customer_required   = _role_required(lambda u: u.is_authenticated, 'account:login')


def agency_required(view_func):
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect(f"{reverse('agency:login')}?next={request.get_full_path()}")
        agency = get_user_agency(request.user)
        if agency is None:
            raise PermissionDenied('Kjo llogari nuk është e lidhur me asnjë agjenci.')
        if not agency.is_active:
            raise PermissionDenied('Kjo agjenci është çaktivizuar.')
        return view_func(request, *args, **kwargs)
    return _wrapped


def agent_required(view_func):
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect(f"{reverse('agent:login')}?next={request.get_full_path()}")
        agent = get_user_agent(request.user)
        if agent is None:
            raise PermissionDenied('Kjo llogari nuk është e lidhur me asnjë agjent.')
        if not agent.is_active:
            raise PermissionDenied('Ky agjent është çaktivizuar.')
        return view_func(request, *args, **kwargs)
    return _wrapped


def readonly(view_func):
    SAFE_METHODS = {'GET', 'HEAD', 'OPTIONS'}

    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if request.method not in SAFE_METHODS:
            raise PermissionDenied(
                f'Modaliteti READ-ONLY: metoda {request.method} nuk lejohet këtu.'
            )
        return view_func(request, *args, **kwargs)
    return _wrapped
