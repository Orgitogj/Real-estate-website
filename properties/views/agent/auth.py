from django.contrib.auth import authenticate, login, logout
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from ...forms import LoginForm
from ...http import client_ip
from ...permissions import dashboard_url_for, get_user_agent
from ...ratelimit import login_rate_limit, reset

SCOPE = 'login:agent'


@login_rate_limit(SCOPE)
def agent_login(request):
    if request.user.is_authenticated and get_user_agent(request.user):
        return redirect('agent:dashboard')

    form = LoginForm(request.POST or None)
    error = None

    if request.method == 'POST' and form.is_valid():
        user = authenticate(
            request,
            username=form.cleaned_data['username'].strip(),
            password=form.cleaned_data['password'],
        )
        if user is None:
            error = 'Email ose fjalëkalim i pasaktë.'
        elif get_user_agent(user) is None:
            error = 'Kjo llogari nuk është e lidhur me asnjë agjent.'
        elif not user.agent_profile.is_active:
            error = 'Ky agjent është çaktivizuar. Kontaktoni agjencinë tuaj.'
        else:
            login(request, user)
            reset(SCOPE, client_ip(request))
            return redirect(dashboard_url_for(user))

    return render(request, 'agent/login.html', {'form': form, 'error': error})


@require_POST
def agent_logout(request):
    logout(request)
    return redirect('agent:login')
