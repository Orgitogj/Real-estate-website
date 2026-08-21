from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from ...forms import ClientForm, DealForm, MeetingForm
from ...permissions import agency_required
from ...services import CompanyAccessService


@agency_required
def client_list(request):
    service = CompanyAccessService.for_user(request.user)
    search = request.GET.get('q', '').strip()

    clients = service.clients()
    if search:
        clients = clients.filter(
            Q(name__icontains=search) | Q(email__icontains=search) |
            Q(phone__icontains=search) | Q(agent__full_name__icontains=search)
        )

    page = Paginator(clients, 15).get_page(request.GET.get('page'))

    return render(request, 'agency/clients.html', service.context(
        section='clients',
        page_obj=page, clients=page.object_list, total=clients.count(), q=search,
    ))


@agency_required
def client_add(request):
    service = CompanyAccessService.for_user(request.user)
    service.access.assert_can_modify()

    form = ClientForm(request.POST or None, agency=service.agency)

    if request.method == 'POST' and form.is_valid():
        client = form.save(commit=False)
        client.agency = service.agency
        client.save()
        messages.success(request, 'Klienti u shtua me sukses!')
        return redirect('agency:clients')

    return render(request, 'agency/client_form.html', service.context(
        section='clients',form=form, action='add'))


@agency_required
def client_edit(request, pk):
    service = CompanyAccessService.for_user(request.user)
    client = get_object_or_404(service.clients(), pk=pk)

    if request.method == 'POST':
        service.access.assert_can_modify()

    form = ClientForm(request.POST or None, instance=client, agency=service.agency)

    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Klienti u përditësua me sukses!')
        return redirect('agency:clients')

    return render(request, 'agency/client_form.html', service.context(
        section='clients',
        form=form, action='edit', client=client,
    ))


@agency_required
@require_POST
def client_delete(request, pk):
    service = CompanyAccessService.for_user(request.user)
    service.access.assert_can_modify()

    client = get_object_or_404(service.clients(), pk=pk)
    name = client.name
    client.delete()
    messages.success(request, f'Klienti "{name}" u fshi.')
    return redirect('agency:clients')


@agency_required
def meeting_list(request):
    service = CompanyAccessService.for_user(request.user)
    view = request.GET.get('view', 'upcoming')
    today = timezone.localdate()

    meetings = service.meetings()
    if view == 'today':
        meetings = meetings.filter(date=today)
    elif view == 'month':
        meetings = meetings.filter(date__year=today.year, date__month=today.month)
    elif view == 'upcoming':
        meetings = meetings.filter(date__gte=today)

    page = Paginator(meetings.order_by('date', 'time'), 15).get_page(request.GET.get('page'))

    return render(request, 'agency/meetings.html', service.context(
        section='meetings',
        page_obj=page,
        meetings=page.object_list,
        total=meetings.count(),
        view=view,
        today_count=service.meetings().filter(date=today).count(),
    ))


@agency_required
def meeting_add(request):
    service = CompanyAccessService.for_user(request.user)
    service.access.assert_can_modify()

    form = MeetingForm(request.POST or None, agency=service.agency)

    if request.method == 'POST' and form.is_valid():
        meeting = form.save(commit=False)
        meeting.agency = service.agency
        meeting.save()
        messages.success(request, 'Takimi u shtua me sukses!')
        return redirect('agency:meetings')

    return render(request, 'agency/meeting_form.html', service.context(
        section='meetings',form=form, action='add'))


@agency_required
def meeting_edit(request, pk):
    service = CompanyAccessService.for_user(request.user)
    meeting = get_object_or_404(service.meetings(), pk=pk)

    if request.method == 'POST':
        service.access.assert_can_modify()

    form = MeetingForm(request.POST or None, instance=meeting, agency=service.agency)

    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Takimi u përditësua!')
        return redirect('agency:meetings')

    return render(request, 'agency/meeting_form.html', service.context(
        section='meetings',
        form=form, action='edit', meeting=meeting,
    ))


@agency_required
@require_POST
def meeting_toggle(request, pk):
    service = CompanyAccessService.for_user(request.user)
    service.access.assert_can_modify()

    meeting = get_object_or_404(service.meetings(), pk=pk)
    meeting.completed = not meeting.completed
    meeting.save(update_fields=['completed'])
    return redirect('agency:meetings')


@agency_required
@require_POST
def meeting_delete(request, pk):
    service = CompanyAccessService.for_user(request.user)
    service.access.assert_can_modify()

    meeting = get_object_or_404(service.meetings(), pk=pk)
    meeting.delete()
    messages.success(request, 'Takimi u fshi.')
    return redirect('agency:meetings')


@agency_required
def deal_list(request):
    service = CompanyAccessService.for_user(request.user)
    deals = service.deals()

    status = request.GET.get('status', '')
    if status:
        deals = deals.filter(status=status)

    page = Paginator(deals, 15).get_page(request.GET.get('page'))

    return render(request, 'agency/deals.html', service.context(
        section='deals',
        page_obj=page, deals=page.object_list, total=deals.count(),
        active_status=status,
    ))


@agency_required
def deal_add(request):
    service = CompanyAccessService.for_user(request.user)
    service.access.assert_can_modify()

    form = DealForm(request.POST or None, agency=service.agency)

    if request.method == 'POST' and form.is_valid():
        deal = form.save(commit=False)
        deal.agency = service.agency
        deal.save()
        messages.success(request, 'Marrëveshja u shtua me sukses!')
        return redirect('agency:deals')

    return render(request, 'agency/deal_form.html', service.context(
        section='deals',form=form, action='add'))


@agency_required
def deal_edit(request, pk):
    service = CompanyAccessService.for_user(request.user)
    deal = get_object_or_404(service.deals(), pk=pk)

    if request.method == 'POST':
        service.access.assert_can_modify()

    form = DealForm(request.POST or None, instance=deal, agency=service.agency)

    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Marrëveshja u përditësua me sukses!')
        return redirect('agency:deals')

    return render(request, 'agency/deal_form.html', service.context(
        section='deals',
        form=form, action='edit', deal=deal,
    ))


@agency_required
@require_POST
def deal_delete(request, pk):
    service = CompanyAccessService.for_user(request.user)
    service.access.assert_can_modify()

    deal = get_object_or_404(service.deals(), pk=pk)
    deal.delete()
    messages.success(request, 'Marrëveshja u fshi.')
    return redirect('agency:deals')
