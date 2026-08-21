import atexit
import logging
from concurrent.futures import ThreadPoolExecutor

from django.conf import settings
from django.core.mail import send_mail
from django.db import connections

logger = logging.getLogger(__name__)

_EXECUTOR = ThreadPoolExecutor(max_workers=4, thread_name_prefix='mail')
atexit.register(_EXECUTOR.shutdown, wait=True)


def _async_enabled():
    if not getattr(settings, 'EMAIL_ASYNC', True):
        return False
    return 'locmem' not in getattr(settings, 'EMAIL_BACKEND', '')


class NotificationService:

    @staticmethod
    def _from_email():
        return getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@valorestate.com')

    @staticmethod
    def _admin_email():
        return getattr(settings, 'CONTACT_EMAIL', 'info@valorestate.com')

    @classmethod
    def _deliver(cls, subject, body, recipients):
        try:
            send_mail(
                subject=subject,
                message=body,
                from_email=cls._from_email(),
                recipient_list=recipients,
                fail_silently=False,
            )
            return True
        except Exception as exc:
            logger.warning('Email failed (%s): %s', subject, exc)
            return False

    @classmethod
    def _deliver_in_worker(cls, subject, body, recipients):
        """Executor entry point.

        Only the worker path closes connections: doing it on the request thread
        would tear down the connection the view is still using.
        """
        try:
            return cls._deliver(subject, body, recipients)
        finally:
            connections.close_all()

    @classmethod
    def send(cls, subject, body, recipients):
        recipients = [r for r in recipients if r]
        if not recipients:
            return False

        if _async_enabled():
            _EXECUTOR.submit(cls._deliver_in_worker, subject, body, recipients)
            return True

        return cls._deliver(subject, body, recipients)

    @classmethod
    def notify_admin(cls, subject, body):
        return cls.send(subject, body, [cls._admin_email()])

    @classmethod
    def new_inquiry(cls, inquiry):
        target = inquiry.property.title if inquiry.property else 'Kërkesë e përgjithshme'
        body = (
            f'Kërkesë e re #{inquiry.pk}\n\n'
            f'Prona: {target}\n'
            f'ID: {inquiry.property.listing_id if inquiry.property else "—"}\n'
            f'Klienti: {inquiry.name}\n'
            f'Email: {inquiry.email}\n'
            f'Telefon: {inquiry.phone or "—"}\n\n'
            f'Mesazhi:\n{inquiry.message}\n'
        )
        recipients = []
        if inquiry.agent and inquiry.agent.email:
            recipients.append(inquiry.agent.email)
        elif inquiry.agency and inquiry.agency.email:
            recipients.append(inquiry.agency.email)
        else:
            recipients.append(cls._admin_email())

        cls.send(f'[ValorEstate] Kërkesë e re — {target}', body, recipients)

        if inquiry.email:
            cls.send(
                'ValorEstate — Kërkesa juaj u pranua',
                (
                    f'Përshëndetje {inquiry.name},\n\n'
                    f'Faleminderit për interesin tuaj. Kërkesa juaj u regjistrua '
                    f'dhe agjenti ynë do t\'ju kontaktojë së shpejti.\n\n'
                    f'Me respekt,\nEkipi ValorEstate'
                ),
                [inquiry.email],
            )

    @classmethod
    def new_valuation(cls, valuation):
        body = (
            f'Kërkesë vlerësimi #{valuation.pk}\n\n'
            f'Klienti: {valuation.full_name}\n'
            f'Email: {valuation.email}\n'
            f'Telefon: {valuation.phone}\n\n'
            f'Lloji: {valuation.get_prop_type_display()}\n'
            f'Sipërfaqja: {valuation.area} m²\n'
            f'Dhoma: {valuation.rooms or "—"}\n'
            f'Adresa: {valuation.address}\n'
        )
        cls.notify_admin(f'[ValorEstate] Vlerësim i ri — {valuation.full_name}', body)

    @classmethod
    def new_visit_request(cls, visit):
        body = (
            f'Kërkesë vizite #{visit.pk}\n\n'
            f'Prona: {visit.property.title}\n'
            f'Klienti: {visit.name}\n'
            f'Telefon: {visit.phone}\n'
            f'Email: {visit.email or "—"}\n'
            f'Data: {visit.visit_date or "—"}\n'
            f'Mesazhi: {visit.message or "—"}\n'
        )
        recipient = visit.agent.email if visit.agent else cls._admin_email()
        cls.send(f'[ValorEstate] Kërkesë vizite — {visit.property.title}', body, [recipient])

        if visit.email:
            cls.send(
                'ValorEstate — Kërkesa juaj për vizitë u pranua',
                (
                    f'Përshëndetje {visit.name},\n\n'
                    f'Kërkesa juaj për pronën "{visit.property.title}" u pranua.\n'
                    f'Agjenti ynë do t\'ju kontaktojë së shpejti.\n\n'
                    f'Me respekt,\nEkipi ValorEstate'
                ),
                [visit.email],
            )
