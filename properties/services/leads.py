from django.utils import timezone

from ..models import Inquiry, VisitRequest
from .notifications import NotificationService


class LeadService:

    @staticmethod
    def create_inquiry(form, *, prop=None, agent=None, agency=None,
                       user=None, source='property_detail', ip_address=None):
        inquiry = form.save(commit=False)
        inquiry.property = prop
        inquiry.agent = agent or (prop.agent if prop else None)
        inquiry.agency = agency or (prop.agency if prop else None)
        inquiry.user = user if (user and user.is_authenticated) else None
        inquiry.source = source
        inquiry.ip_address = ip_address
        inquiry.save()

        NotificationService.new_inquiry(inquiry)
        return inquiry

    @staticmethod
    def create_visit_request(form, prop, user=None, ip_address=None):
        visit = form.save(commit=False)
        visit.property = prop
        visit.agent = prop.agent
        visit.user = user if (user and user.is_authenticated) else None
        visit.ip_address = ip_address
        visit.save()

        NotificationService.new_visit_request(visit)
        return visit

    @staticmethod
    def reply(inquiry, message, new_status=Inquiry.STATUS_CONTACTED):
        inquiry.reply = message
        inquiry.replied_at = timezone.now()
        inquiry.status = new_status
        inquiry.save(update_fields=['reply', 'replied_at', 'status'])

        if inquiry.email:
            NotificationService.send(
                'ValorEstate — Përgjigje për kërkesën tuaj',
                message,
                [inquiry.email],
            )
        return inquiry

    @staticmethod
    def set_status(inquiry, status):
        valid = {key for key, _ in Inquiry.STATUS_CHOICES}
        if status not in valid:
            return False
        inquiry.status = status
        inquiry.save(update_fields=['status'])
        return True

    @staticmethod
    def answer_visit(visit, action, reply, agent):
        if action not in ('confirm', 'reject'):
            return False

        visit.status = 'confirmed' if action == 'confirm' else 'rejected'

        if not reply:
            if action == 'confirm':
                reply = (
                    f'Përshëndetje {visit.name},\n\n'
                    f'Vizita juaj për pronën "{visit.property.title}" u konfirmua.\n'
                    f'Data: {visit.visit_date or "Do ju njoftojmë"}\n\n'
                    f'Me respekt,\n{agent.full_name}'
                )
            else:
                reply = (
                    f'Përshëndetje {visit.name},\n\n'
                    f'Fatkeqësisht nuk mund ta konfirmojmë vizitën në datën e kërkuar.\n'
                    f'Ju lutem na kontaktoni për një datë tjetër.\n\n'
                    f'Me respekt,\n{agent.full_name}'
                )

        visit.reply = reply
        visit.replied_at = timezone.now()
        visit.save(update_fields=['status', 'reply', 'replied_at'])

        if visit.email:
            NotificationService.send(
                f'ValorEstate — Përgjigje për vizitën: {visit.property.title}',
                reply,
                [visit.email],
            )
        return True

    @staticmethod
    def filter_leads(queryset, *, search='', status=''):
        if search:
            from django.db.models import Q
            queryset = queryset.filter(
                Q(name__icontains=search) |
                Q(email__icontains=search) |
                Q(phone__icontains=search) |
                Q(property__title__icontains=search)
            )
        if status:
            queryset = queryset.filter(status=status)
        return queryset
