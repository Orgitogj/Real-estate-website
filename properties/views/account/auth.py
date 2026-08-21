from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from ...forms import LoginForm, RegisterForm
from ...http import client_ip, safe_next
from ...permissions import dashboard_url_for
from ...ratelimit import login_rate_limit, public_form_rate_limit, reset

SCOPE = 'login:account'


@login_rate_limit(SCOPE)
def account_login(request):
    if request.user.is_authenticated:
        return redirect(dashboard_url_for(request.user))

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
        elif not user.is_active:
            error = 'Kjo llogari është çaktivizuar.'
        else:
            login(request, user)
            reset(SCOPE, client_ip(request))
            return redirect(safe_next(request, dashboard_url_for(user)))

    return render(request, 'account/login.html', {
        'form': form,
        'error': error,
        'next': request.GET.get('next', ''),
    })


@public_form_rate_limit('register')
def account_register(request):
    if request.user.is_authenticated:
        return redirect(dashboard_url_for(request.user))

    form = RegisterForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, 'Llogaria juaj u krijua me sukses!')
        return redirect(reverse('account:dashboard'))

    return render(request, 'account/register.html', {'form': form})


@require_POST
def account_logout(request):
    logout(request)
    return redirect('home')
