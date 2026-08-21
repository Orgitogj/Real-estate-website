import csv

from django.http import HttpResponse
from django.utils import timezone

FORMULA_TRIGGERS = ('=', '+', '-', '@', '\t', '\r')


def _safe_cell(value):
    """Neutralise spreadsheet formula injection without altering the reading."""
    if value is None:
        return ''
    if not isinstance(value, str):
        return value
    return f"'{value}" if value.startswith(FORMULA_TRIGGERS) else value


class SafeWriter:
    """csv.writer wrapper that escapes every string cell on the way out."""

    def __init__(self, target, **kwargs):
        self._writer = csv.writer(target, **kwargs)

    def writerow(self, row):
        return self._writer.writerow([_safe_cell(cell) for cell in row])

    def writerows(self, rows):
        for row in rows:
            self.writerow(row)


class ExportService:

    DATASETS = ['properties', 'agents', 'leads', 'valuations', 'deals', 'clients']

    @staticmethod
    def _response(filename):
        stamp = timezone.now().strftime('%Y%m%d-%H%M')
        response = HttpResponse(content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = f'attachment; filename="{filename}-{stamp}.csv"'
        response.write('﻿')
        return response

    @classmethod
    def export(cls, access_service, dataset):
        if dataset not in cls.DATASETS:
            raise ValueError(f'Dataset i panjohur: {dataset}')

        access_service.access.assert_can_view()

        slug = access_service.agency.slug or access_service.agency.pk
        handler = getattr(cls, f'_export_{dataset}')
        return handler(access_service, cls._response(f'{slug}-{dataset}'))

    @staticmethod
    def _export_properties(service, response):
        writer = SafeWriter(response, delimiter=';')
        writer.writerow([
            'ID', 'Titulli', 'Tipi', 'Lloji', 'Statusi', 'Çmimi', 'Monedha',
            'Sipërfaqe m2', 'Dhoma', 'Banjo', 'Qyteti', 'Zona', 'Adresa',
            'Agjenti', 'E disponueshme', 'Vizita', 'Krijuar',
        ])
        for prop in service.properties().order_by('-created_at'):
            writer.writerow([
                prop.listing_id, prop.title, prop.get_transaction_display(),
                prop.get_type_display(), prop.get_status_display(), prop.price,
                prop.currency, prop.area_m2, prop.bedrooms or '', prop.bathrooms or '',
                prop.city, prop.neighborhood, prop.location,
                prop.agent.full_name if prop.agent else '',
                'Po' if prop.available else 'Jo', prop.views_count,
                prop.created_at.strftime('%d/%m/%Y'),
            ])
        return response

    @staticmethod
    def _export_agents(service, response):
        writer = SafeWriter(response, delimiter=';')
        writer.writerow([
            'ID', 'Emri', 'Email', 'Telefon', 'Roli', 'Specializimi',
            'Eksperienca', 'Aktiv', 'Prona aktive', 'Krijuar',
        ])
        for agent in service.agent_performance():
            writer.writerow([
                agent.pk, agent.full_name, agent.email, agent.phone, agent.role,
                agent.get_specialization_display(), agent.experience_years,
                'Po' if agent.is_active else 'Jo', agent.active_props,
                agent.created_at.strftime('%d/%m/%Y'),
            ])
        return response

    @staticmethod
    def _export_leads(service, response):
        writer = SafeWriter(response, delimiter=';')
        writer.writerow([
            'ID', 'Emri', 'Email', 'Telefon', 'Prona', 'Agjenti',
            'Burimi', 'Statusi', 'Mesazhi', 'Krijuar',
        ])
        for lead in service.inquiries().order_by('-created_at'):
            writer.writerow([
                lead.pk, lead.name, lead.email, lead.phone,
                lead.property.title if lead.property else '',
                lead.agent.full_name if lead.agent else '',
                lead.get_source_display(), lead.get_status_display(),
                (lead.message or '').replace('\n', ' ')[:300],
                lead.created_at.strftime('%d/%m/%Y %H:%M'),
            ])
        return response

    @staticmethod
    def _export_valuations(service, response):
        writer = SafeWriter(response, delimiter=';')
        writer.writerow([
            'ID', 'Emri', 'Email', 'Telefon', 'Lloji', 'Sipërfaqe',
            'Dhoma', 'Adresa', 'Statusi', 'Krijuar',
        ])
        for item in service.valuations().order_by('-created_at'):
            writer.writerow([
                item.pk, item.full_name, item.email, item.phone,
                item.get_prop_type_display(), item.area, item.rooms,
                item.address, item.get_status_display(),
                item.created_at.strftime('%d/%m/%Y %H:%M'),
            ])
        return response

    @staticmethod
    def _export_deals(service, response):
        writer = SafeWriter(response, delimiter=';')
        writer.writerow([
            'ID', 'Klienti', 'Prona', 'Agjenti', 'Tipi', 'Çmimi',
            'Paguar', 'Mbetur', 'Pagesa', 'Statusi', 'Krijuar',
        ])
        for deal in service.deals().order_by('-created_at'):
            writer.writerow([
                deal.pk,
                deal.client.name if deal.client else '',
                deal.related_property.title if deal.related_property else '',
                deal.agent.full_name if deal.agent else '',
                deal.get_type_display(), deal.price, deal.paid, deal.remaining,
                deal.get_payment_status_display(), deal.get_status_display(),
                deal.created_at.strftime('%d/%m/%Y'),
            ])
        return response

    @staticmethod
    def _export_clients(service, response):
        writer = SafeWriter(response, delimiter=';')
        writer.writerow([
            'ID', 'Emri', 'Email', 'Telefon', 'Agjenti', 'Prona',
            'Burimi', 'Statusi', 'Shënime', 'Krijuar',
        ])
        for client in service.clients().order_by('-created_at'):
            writer.writerow([
                client.pk, client.name, client.email, client.phone,
                client.agent.full_name if client.agent else '',
                client.related_property.title if client.related_property else '',
                client.get_source_display(), client.get_status_display(),
                client.notes, client.created_at.strftime('%d/%m/%Y'),
            ])
        return response
