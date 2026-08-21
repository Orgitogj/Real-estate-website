from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.shortcuts import redirect, render

from ...forms import AgentProfileForm, PasswordChangeForm
from ...permissions import agent_required, get_user_agent


@agent_required
def profile(request):
    agent = get_user_agent(request.user)

    profile_form = AgentProfileForm(instance=agent)
    password_form = PasswordChangeForm(request.user)

    if request.method == 'POST':
        form_type = request.POST.get('form_type')

        if form_type == 'profile':
            profile_form = AgentProfileForm(request.POST, request.FILES, instance=agent)
            if profile_form.is_valid():
                profile_form.save()
                messages.success(request, 'Profili u përditësua me sukses!')
                return redirect('agent:profile')

        elif form_type == 'password':
            password_form = PasswordChangeForm(request.user, request.POST)
            if password_form.is_valid():
                password_form.save()
                update_session_auth_hash(request, request.user)
                messages.success(request, 'Fjalëkalimi u ndryshua me sukses.')
                return redirect('agent:profile')

    return render(request, 'agent/profile.html', {
        'section': 'profile',
        'agent':         agent,
        'profile_form':  profile_form,
        'password_form': password_form,
    })
