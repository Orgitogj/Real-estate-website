from django.core.paginator import Paginator
from django.shortcuts import render

from ...models import Inquiry, VisitRequest
from ...permissions import customer_required


@customer_required
def inquiry_list(request):
    inquiries = (
        Inquiry.objects.filter(user=request.user)
        .select_related('property', 'agent', 'agency')
        .order_by('-created_at')
    )
    status = request.GET.get('status', '')
    if status in dict(Inquiry.STATUS_CHOICES):
        inquiries = inquiries.filter(status=status)

    page = Paginator(inquiries, 10).get_page(request.GET.get('page'))

    return render(request, 'account/inquiries.html', {
        'section': 'inquiries',
        'page_obj':  page,
        'inquiries': page.object_list,
        'total':     inquiries.count(),
        'statuses':  Inquiry.STATUS_CHOICES,
        'active_status': status,
    })


@customer_required
def visit_list(request):
    visits = (
        VisitRequest.objects.filter(user=request.user)
        .select_related('property', 'agent')
        .order_by('-created_at')
    )

    page = Paginator(visits, 10).get_page(request.GET.get('page'))

    return render(request, 'account/visits.html', {
        'section': 'visits',
        'page_obj': page,
        'visits':   page.object_list,
        'total':    visits.count(),
    })
