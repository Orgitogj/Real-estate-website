from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from ...forms import AgentCreateForm, AgentForm
from ...permissions import agency_required
from ...services import AgentService, CompanyAccessService


@agency_required
def agent_list(request):
    service = CompanyAccessService.for_user(request.user)
    search = request.GET.get('q', '').strip()

    agents = service.agent_performance()
    if search:
        agents = agents.filter(full_name__icontains=search)

    return render(request, 'agency/agents.html', service.context(
        section='agents',
        agents=agents, total=agents.count(), q=search,
    ))


@agency_required
def agent_add(request):
    service = CompanyAccessService.for_user(request.user)
    service.access.assert_can_modify()

    form = AgentCreateForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        data = form.cleaned_data
        agent = AgentService.create_with_user(
            agency=service.agency,
            full_name=data['full_name'],
            email=data['email'],
            phone=data['phone'],
            password=data['password'],
            role=data.get('role') or 'Agjent Imobiliar',
            specialization=data.get('specialization') or 'buying and selling',
        )
        messages.success(request, f'Agjenti "{agent.full_name}" u krijua me sukses.')
        return redirect('agency:agents')

    return render(request, 'agency/agent_form.html', service.context(
        section='agents',form=form, action='add'))


@agency_required
def agent_edit(request, pk):
    service = CompanyAccessService.for_user(request.user)
    agent = get_object_or_404(service.agents(), pk=pk)

    if request.method == 'POST':
        service.access.assert_can_modify()

    form = AgentForm(request.POST or None, request.FILES or None, instance=agent)

    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Agjenti "{agent.full_name}" u përditësua.')
        return redirect('agency:agents')

    return render(request, 'agency/agent_form.html', service.context(
        section='agents',
        form=form, action='edit', agent=agent,
    ))


@agency_required
@require_POST
def agent_toggle(request, pk):
    service = CompanyAccessService.for_user(request.user)
    service.access.assert_can_modify()

    agent = get_object_or_404(service.agents(), pk=pk)
    agent.is_active = not agent.is_active
    agent.save(update_fields=['is_active'])

    state = 'aktivizua' if agent.is_active else 'çaktivizua'
    messages.success(request, f'Agjenti "{agent.full_name}" u {state}.')
    return redirect('agency:agents')


@agency_required
@require_POST
def agent_delete(request, pk):
    service = CompanyAccessService.for_user(request.user)
    service.access.assert_can_modify()

    agent = get_object_or_404(service.agents(), pk=pk)
    name = agent.full_name
    AgentService.delete_with_user(agent)
    messages.success(request, f'Agjenti "{name}" u fshi përfundimisht.')
    return redirect('agency:agents')
