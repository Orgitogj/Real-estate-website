from ..models import PropertyValuation
from .notifications import NotificationService


class ValuationService:

    @staticmethod
    def create(form, *, agency=None, agent=None, ip_address=None):
        valuation = form.save(commit=False)
        valuation.agency = agency
        valuation.agent = agent
        valuation.ip_address = ip_address
        valuation.save()

        NotificationService.new_valuation(valuation)
        return valuation

    @staticmethod
    def set_status(valuation, status):
        valid = {key for key, _ in PropertyValuation.STATUS_CHOICES}
        if status not in valid:
            return False
        valuation.status = status
        valuation.save(update_fields=['status'])
        return True

    @staticmethod
    def filter_requests(queryset, *, search='', status=''):
        if search:
            from django.db.models import Q
            queryset = queryset.filter(
                Q(first_name__icontains=search) |
                Q(last_name__icontains=search) |
                Q(email__icontains=search) |
                Q(address__icontains=search)
            )
        if status:
            queryset = queryset.filter(status=status)
        return queryset
