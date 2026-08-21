from django.contrib import messages
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from ...forms import PropertyForm
from ...models import Property
from ...permissions import agent_required, get_user_agent
from ...services import PropertyService, SearchService


@agent_required
def property_list(request):
    agent = get_user_agent(request.user)
    filters, queryset = SearchService.search_from_request(
        request, base_queryset=Property.objects.filter(agent=agent),
    )
    page = Paginator(queryset, 12).get_page(request.GET.get('page'))

    return render(request, 'agent/properties.html', {
        'section': 'properties',
        'agent':      agent,
        'page_obj':   page,
        'properties': page.object_list,
        'total':      queryset.count(),
        'filters':    filters,
        'facets':     SearchService.facets(Property.objects.filter(agent=agent)),
    })


@agent_required
def property_add(request):
    agent = get_user_agent(request.user)
    form = PropertyForm(request.POST or None, request.FILES or None)

    if request.method == 'POST' and form.is_valid():
        prop = PropertyService.save(
            form,
            agent=agent,
            agency=agent.agency,
            gallery_files=request.FILES.getlist('gallery'),
        )
        messages.success(request, f'Prona "{prop.title}" u shtua me sukses!')
        return redirect('agent:properties')

    return render(request, 'agent/property_form.html', {
        'section': 'properties', 'agent': agent, 'form': form, 'action': 'add',
    })


@agent_required
def property_edit(request, pk):
    agent = get_user_agent(request.user)
    prop = get_object_or_404(Property, pk=pk, agent=agent)
    form = PropertyForm(request.POST or None, request.FILES or None, instance=prop)

    if request.method == 'POST' and form.is_valid():
        PropertyService.save(
            form,
            agent=agent,
            agency=agent.agency,
            gallery_files=request.FILES.getlist('gallery'),
            delete_image_ids=form.deleted_image_ids(),
        )
        messages.success(request, 'Ndryshimet u ruajtën me sukses!')
        return redirect('agent:properties')

    return render(request, 'agent/property_form.html', {
        'section': 'properties', 'agent': agent, 'form': form, 'action': 'edit', 'property': prop,
    })


@agent_required
@require_POST
def property_delete(request, pk):
    agent = get_user_agent(request.user)
    prop = get_object_or_404(Property, pk=pk, agent=agent)
    title = prop.title
    prop.delete()
    messages.success(request, f'Prona "{title}" u fshi me sukses.')
    return redirect('agent:properties')
