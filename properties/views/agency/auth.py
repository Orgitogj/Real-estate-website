from django.contrib.auth import authenticate, login, logout
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from ...forms import LoginForm
from ...http import client_ip
from ...permissions import dashboard_url_for, get_user_agency
from ...ratelimit import login_rate_limit, reset

SCOPE = 'login:agency'


@login_rate_limit(SCOPE)
def agency_login(request):
    if request.user.is_authenticated and get_user_agency(request.user):
        return redirect('agency:dashboard')

    form = LoginForm(request.POST or None)
    error = None

    if request.method == 'POST' and form.is_valid():
        user = authenticate(
            request,
            username=form.cleaned_data['username'].strip(),
            password=form.cleaned_data['password'],
        )
        agency = get_user_agency(user) if user else None

        if user is None:
            error = 'Email ose fjalëkalim i pasaktë.'
        elif agency is None:
            error = 'Kjo llogari nuk është e lidhur me asnjë agjenci.'
        elif not agency.is_active:
            error = 'Kjo agjenci është çaktivizuar. Kontaktoni administratorin.'
        else:
            login(request, user)
            reset(SCOPE, client_ip(request))
            return redirect(dashboard_url_for(user))

    return render(request, 'agency/login.html', {'form': form, 'error': error})


@require_POST
def agency_logout(request):
    logout(request)
    return redirect('agency:login')
