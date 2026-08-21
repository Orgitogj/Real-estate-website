from django.db.models import Count, Q, Sum
from django.shortcuts import get_object_or_404

from ..models import (
    Agency, Agent, Client, Deal, Inquiry, Meeting,
    Property, PropertyValuation, VisitRequest,
)
from ..permissions import AgencyAccess


class CompanyAccessService:

    def __init__(self, user, agency):
        self.user   = user
        self.agency = agency
        self.access = AgencyAccess(user, agency)


    @classmethod
    def for_agency_pk(cls, user, pk):
        agency = get_object_or_404(Agency, pk=pk)
        service = cls(user, agency)
        service.access.assert_can_view()
        return service

    @classmethod
    def for_user(cls, user):
        from ..permissions import agency_of
        agency = agency_of(user)
        service = cls(user, agency)
        service.access.assert_can_view()
        return service


    def properties(self):
        return Property.objects.for_agency(self.agency).with_relations()

    def agents(self):
        return Agent.objects.filter(agency=self.agency).order_by('full_name')

    def clients(self):
        return Client.objects.filter(agency=self.agency).select_related('agent', 'related_property')

    def inquiries(self):
        return Inquiry.objects.filter(agency=self.agency).select_related('property', 'agent')

    def visit_requests(self):
        return VisitRequest.objects.filter(
            agent__agency=self.agency
        ).select_related('property', 'agent')

    def valuations(self):
        return PropertyValuation.objects.filter(agency=self.agency)

    def meetings(self):
        return Meeting.objects.filter(agency=self.agency).select_related('agent', 'client')

    def deals(self):
        return Deal.objects.filter(agency=self.agency).select_related(
            'agent', 'client', 'related_property'
        )


    def stats(self):
        properties = self.properties()
        deals      = self.deals()
        return {
            'properties_total':    properties.count(),
            'properties_active':   properties.filter(available=True).count(),
            'properties_featured': properties.filter(is_featured=True).count(),
            'agents_total':        self.agents().count(),
            'agents_active':       self.agents().filter(is_active=True).count(),
            'clients_total':       self.clients().count(),
            'leads_total':         self.inquiries().count(),
            'leads_new':           self.inquiries().filter(status=Inquiry.STATUS_NEW).count(),
            'visits_total':        self.visit_requests().count(),
            'visits_pending':      self.visit_requests().filter(status='pending').count(),
            'valuations_total':    self.valuations().count(),
            'deals_total':         deals.count(),
            'deals_value':         deals.aggregate(total=Sum('price'))['total'] or 0,
            'views_total':         properties.aggregate(total=Sum('views_count'))['total'] or 0,
        }

    def agent_performance(self):
        return (
            self.agents()
            .annotate(
                active_props=Count('property', filter=Q(property__available=True), distinct=True),
                total_deals=Count('deals', distinct=True),
                total_leads=Count('inquiries', distinct=True),
            )
            .order_by('-active_props')
        )


    def context(self, **extra):
        data = {
            'agency':      self.agency,
            'access':      self.access,
            'is_readonly': self.access.is_readonly,
        }
        data.update(extra)
        return data
