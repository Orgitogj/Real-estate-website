from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.shortcuts import redirect, render

from ...forms import AgencyProfileForm, PasswordChangeForm
from ...permissions import agency_required
from ...services import CompanyAccessService


@agency_required
def account(request):
    service = CompanyAccessService.for_user(request.user)

    profile_form = AgencyProfileForm(instance=service.agency)
    password_form = PasswordChangeForm(request.user)

    if request.method == 'POST':
        service.access.assert_can_modify()
        form_type = request.POST.get('form_type')

        if form_type == 'profile':
            profile_form = AgencyProfileForm(request.POST, request.FILES, instance=service.agency)
            if profile_form.is_valid():
                profile_form.save()
                messages.success(request, 'Profili i agjencisë u përditësua.')
                return redirect('agency:account')

        elif form_type == 'password':
            password_form = PasswordChangeForm(request.user, request.POST)
            if password_form.is_valid():
                password_form.save()
                update_session_auth_hash(request, request.user)
                messages.success(request, 'Fjalëkalimi u ndryshua me sukses.')
                return redirect('agency:account')

    return render(request, 'agency/account.html', service.context(
        section='account',
        profile_form=profile_form,
        password_form=password_form,
        stats=service.stats(),
    ))
