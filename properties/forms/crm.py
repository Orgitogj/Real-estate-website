from django import forms

from ..models import Agent, Client, Deal, Meeting, Property
from . import widgets as w


class AgencyScopedFormMixin:

    def _scope(self, agency):
        if 'agent' in self.fields:
            self.fields['agent'].queryset = Agent.objects.filter(agency=agency, is_active=True)
            self.fields['agent'].required = False
        if 'related_property' in self.fields:
            self.fields['related_property'].queryset = Property.objects.for_agency(agency)
            self.fields['related_property'].required = False
        if 'client' in self.fields:
            self.fields['client'].queryset = Client.objects.filter(agency=agency)


class ClientForm(AgencyScopedFormMixin, forms.ModelForm):

    class Meta:
        model = Client
        fields = ['name', 'email', 'phone', 'agent', 'related_property', 'source', 'status', 'notes']
        widgets = {
            'name':             w.text('Emri i klientit'),
            'email':            w.email('email@shembull.com'),
            'phone':            w.text('+355 6X XXX XXXX'),
            'agent':            w.select(),
            'related_property': w.select(),
            'source':           w.select(),
            'status':           w.select(),
            'notes':            w.text('Shënime të shkurtra'),
        }
        labels = {
            'name': 'Emri *', 'agent': 'Agjenti', 'related_property': 'Prona me interes',
            'source': 'Burimi', 'status': 'Statusi', 'notes': 'Shënime',
        }

    def __init__(self, *args, agency=None, **kwargs):
        super().__init__(*args, **kwargs)
        if agency is not None:
            self._scope(agency)


class MeetingForm(AgencyScopedFormMixin, forms.ModelForm):

    class Meta:
        model = Meeting
        fields = ['title', 'type', 'date', 'time', 'agent', 'client', 'related_property', 'completed', 'notes']
        widgets = {
            'title':            w.text('P.sh. Vizitë apartamenti'),
            'type':             w.select(),
            'date':             w.date(),
            'time':             w.time(),
            'agent':            w.select(),
            'client':           w.select(),
            'related_property': w.select(),
            'completed':        w.checkbox(),
            'notes':            w.text('Shënime'),
        }
        labels = {
            'title': 'Titulli *', 'type': 'Lloji', 'date': 'Data *', 'time': 'Ora *',
            'agent': 'Agjenti', 'client': 'Klienti', 'related_property': 'Prona',
            'completed': 'Përfunduar', 'notes': 'Shënime',
        }

    def __init__(self, *args, agency=None, **kwargs):
        super().__init__(*args, **kwargs)
        if agency is not None:
            self._scope(agency)
            self.fields['client'].required = False


class DealForm(AgencyScopedFormMixin, forms.ModelForm):

    class Meta:
        model = Deal
        fields = [
            'client', 'related_property', 'agent', 'type', 'price', 'paid',
            'payment_status', 'next_payment_date', 'status',
        ]
        widgets = {
            'client':            w.select(),
            'related_property':  w.select(),
            'agent':             w.select(),
            'type':              w.select(),
            'price':             w.number('0', min='0', step='0.01'),
            'paid':              w.number('0', min='0', step='0.01'),
            'payment_status':    w.select(),
            'next_payment_date': w.date(),
            'status':            w.select(),
        }
        labels = {
            'client': 'Klienti *', 'related_property': 'Prona', 'agent': 'Agjenti',
            'type': 'Lloji', 'price': 'Çmimi *', 'paid': 'Paguar',
            'payment_status': 'Statusi i pagesës', 'next_payment_date': 'Pagesa e ardhshme',
            'status': 'Statusi',
        }

    def __init__(self, *args, agency=None, **kwargs):
        super().__init__(*args, **kwargs)
        if agency is not None:
            self._scope(agency)
            self.fields['client'].required = True
        self.fields['next_payment_date'].required = False

    def clean(self):
        cleaned = super().clean()
        price = cleaned.get('price') or 0
        paid = cleaned.get('paid') or 0
        if paid > price:
            self.add_error('paid', 'Shuma e paguar nuk mund të kalojë çmimin.')
        return cleaned
