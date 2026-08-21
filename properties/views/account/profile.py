from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.shortcuts import redirect, render

from ...forms import PasswordChangeForm, UserAccountForm, UserProfileForm
from ...models import UserProfile
from ...permissions import customer_required


@customer_required
def profile(request):
    profile_obj, _created = UserProfile.objects.get_or_create(user=request.user)

    account_form = UserAccountForm(instance=request.user)
    profile_form = UserProfileForm(instance=profile_obj)
    password_form = PasswordChangeForm(request.user)

    if request.method == 'POST':
        form_type = request.POST.get('form_type')

        if form_type == 'profile':
            account_form = UserAccountForm(request.POST, instance=request.user)
            profile_form = UserProfileForm(request.POST, request.FILES, instance=profile_obj)
            if account_form.is_valid() and profile_form.is_valid():
                user = account_form.save(commit=False)
                user.username = user.email or user.username
                user.save()
                profile_form.save()
                messages.success(request, 'Profili u përditësua me sukses.')
                return redirect('account:profile')

        elif form_type == 'password':
            password_form = PasswordChangeForm(request.user, request.POST)
            if password_form.is_valid():
                password_form.save()
                update_session_auth_hash(request, request.user)
                messages.success(request, 'Fjalëkalimi u ndryshua me sukses.')
                return redirect('account:profile')

    return render(request, 'account/profile.html', {
        'section': 'profile',
        'profile':       profile_obj,
        'account_form':  account_form,
        'profile_form':  profile_form,
        'password_form': password_form,
    })
