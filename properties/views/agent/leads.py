from django.contrib import messages
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from ...forms import LeadReplyForm
from ...models import Inquiry, VisitRequest
from ...permissions import agent_required, get_user_agent
from ...services import LeadService


@agent_required
def lead_list(request):
    agent = get_user_agent(request.user)
    leads = LeadService.filter_leads(
        Inquiry.objects.filter(agent=agent).select_related('property'),
        search=request.GET.get('q', '').strip(),
        status=request.GET.get('status', ''),
    ).order_by('-created_at')

    page = Paginator(leads, 15).get_page(request.GET.get('page'))

    return render(request, 'agent/leads.html', {
        'section': 'leads',
        'agent':      agent,
        'page_obj':   page,
        'leads':      page.object_list,
        'total':      leads.count(),
        'statuses':   Inquiry.STATUS_CHOICES,
        'q':          request.GET.get('q', ''),
        'active_status': request.GET.get('status', ''),
        'reply_form': LeadReplyForm(),
    })


@agent_required
@require_POST
def lead_reply(request, pk):
    agent = get_user_agent(request.user)
    lead = get_object_or_404(Inquiry, pk=pk, agent=agent)
    form = LeadReplyForm(request.POST)

    if form.is_valid():
        LeadService.reply(lead, form.cleaned_data['reply'], form.cleaned_data['status'])
        messages.success(request, 'Përgjigja u dërgua me sukses.')
    else:
        messages.error(request, 'Përgjigja nuk mund të jetë bosh.')

    return redirect('agent:leads')


@agent_required
@require_POST
def lead_status(request, pk):
    agent = get_user_agent(request.user)
    lead = get_object_or_404(Inquiry, pk=pk, agent=agent)

    if LeadService.set_status(lead, request.POST.get('status', '')):
        messages.success(request, 'Statusi u përditësua.')
    else:
        messages.error(request, 'Status i pavlefshëm.')

    return redirect('agent:leads')


@agent_required
def visit_list(request):
    agent = get_user_agent(request.user)
    visits = VisitRequest.objects.filter(agent=agent).select_related('property')

    status = request.GET.get('status', '')
    if status in dict(VisitRequest.STATUS_CHOICES):
        visits = visits.filter(status=status)

    page = Paginator(visits.order_by('-created_at'), 15).get_page(request.GET.get('page'))

    return render(request, 'agent/visits.html', {
        'section': 'visits',
        'agent':    agent,
        'page_obj': page,
        'visits':   page.object_list,
        'total':    visits.count(),
        'statuses': VisitRequest.STATUS_CHOICES,
        'active_status': status,
    })


@agent_required
@require_POST
def visit_action(request, pk, action):
    agent = get_user_agent(request.user)
    visit = get_object_or_404(VisitRequest, pk=pk, agent=agent)

    if LeadService.answer_visit(visit, action, request.POST.get('reply', '').strip(), agent):
        messages.success(request, 'Përgjigja u dërgua me sukses!')
    else:
        messages.error(request, 'Veprim i pavlefshëm.')

    return redirect('agent:visits')
