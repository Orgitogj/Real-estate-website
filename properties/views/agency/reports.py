from django.http import Http404
from django.shortcuts import render

from ...models import Property
from ...permissions import agency_required
from ...services import CompanyAccessService, ExportService, ReportService


@agency_required
def report_hub(request):
    service = CompanyAccessService.for_user(request.user)
    return render(request, 'agency/reports.html', service.context(
        section='reports',
        reports=ReportService.REPORTS,
        stats=service.stats(),
    ))


@agency_required
def report_detail(request, key):
    service = CompanyAccessService.for_user(request.user)

    valid = {report_key for report_key, _label in ReportService.REPORTS}
    if key not in valid:
        raise Http404('Raport i panjohur.')

    date_from, date_to = ReportService.parse_range(request)

    return render(request, f'agency/reports/{key}.html', service.context(
        report_key=key,
        reports=ReportService.REPORTS,
        report=ReportService.build(service, key, request),
        date_from=date_from,
        date_to=date_to,
        agents=service.agents(),
        property_types=Property.TYPE_CHOICES,
        selected_agent=request.GET.get('agent', ''),
        selected_type=request.GET.get('type', ''),
    ))


@agency_required
def report_export(request, dataset):
    service = CompanyAccessService.for_user(request.user)
    try:
        return ExportService.export(service, dataset)
    except ValueError:
        raise Http404('Dataset i panjohur.')
