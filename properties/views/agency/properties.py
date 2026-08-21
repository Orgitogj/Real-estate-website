from django.contrib import messages
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from ...forms import PropertyForm
from ...models import Agent, Property
from ...permissions import agency_required
from ...services import CompanyAccessService, PropertyService, SearchService


@agency_required
def property_list(request):
    service = CompanyAccessService.for_user(request.user)
    filters, queryset = SearchService.search_from_request(request, base_queryset=service.properties())
    page = Paginator(queryset, 12).get_page(request.GET.get('page'))

    return render(request, 'agency/properties.html', service.context(
        section='properties',
        page_obj=page,
        properties=page.object_list,
        total=queryset.count(),
        filters=filters,
        facets=SearchService.facets(service.properties()),
        agents=service.agents(),
    ))


def _agent_choice(service, agent_id):
    if not agent_id:
        return None
    return Agent.objects.filter(pk=agent_id, agency=service.agency).first()


@agency_required
def property_add(request):
    service = CompanyAccessService.for_user(request.user)
    service.access.assert_can_modify()

    form = PropertyForm(request.POST or None, request.FILES or None)

    if request.method == 'POST' and form.is_valid():
        agent = _agent_choice(service, request.POST.get('agent'))
        prop = PropertyService.save(
            form,
            agent=agent,
            agency=service.agency,
            gallery_files=request.FILES.getlist('gallery'),
        )
        messages.success(request, f'Prona "{prop.title}" u shtua me sukses!')
        return redirect('agency:properties')

    return render(request, 'agency/property_form.html', service.context(
        section='properties',
        form=form, action='add', agents=service.agents(),
    ))


@agency_required
def property_edit(request, pk):
    service = CompanyAccessService.for_user(request.user)
    prop = get_object_or_404(service.properties(), pk=pk)

    if request.method == 'POST':
        service.access.assert_can_modify()

    form = PropertyForm(request.POST or None, request.FILES or None, instance=prop)

    if request.method == 'POST' and form.is_valid():
        agent = _agent_choice(service, request.POST.get('agent')) or prop.agent
        PropertyService.save(
            form,
            agent=agent,
            agency=service.agency,
            gallery_files=request.FILES.getlist('gallery'),
            delete_image_ids=form.deleted_image_ids(),
        )
        messages.success(request, 'Ndryshimet u ruajtën me sukses!')
        return redirect('agency:properties')

    return render(request, 'agency/property_form.html', service.context(
        section='properties',
        form=form, action='edit', property=prop, agents=service.agents(),
    ))


@agency_required
@require_POST
def property_delete(request, pk):
    service = CompanyAccessService.for_user(request.user)
    service.access.assert_can_modify()

    prop = get_object_or_404(service.properties(), pk=pk)
    title = prop.title
    prop.delete()
    messages.success(request, f'Prona "{title}" u fshi me sukses.')
    return redirect('agency:properties')


@agency_required
@require_POST
def property_toggle_featured(request, pk):
    service = CompanyAccessService.for_user(request.user)
    service.access.assert_can_modify()

    prop = get_object_or_404(service.properties(), pk=pk)
    Property.objects.filter(pk=prop.pk).update(is_featured=not prop.is_featured)
    messages.success(request, 'Statusi "Featured" u përditësua.')
    return redirect('agency:properties')
