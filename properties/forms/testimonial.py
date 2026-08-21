from django import forms

from ..models import Agent, Testimonial
from . import widgets as w


class TestimonialForm(forms.ModelForm):

    agent = forms.ModelChoiceField(
        queryset=Agent.objects.none(),
        required=False,
        empty_label='— Zgjidhni agjentin —',
        label='Agjenti',
        widget=w.select(),
    )
    agent_label = forms.CharField(
        required=False,
        label='Ose shkruani emrin e agjentit',
        widget=w.text('P.sh. Ilirjana Shordja'),
    )
    honeypot = forms.CharField(required=False, widget=forms.HiddenInput())

    class Meta:
        model = Testimonial
        fields = [
            'client_name', 'client_city', 'client_email', 'client_phone',
            'agent', 'agent_label', 'message', 'rating', 'honeypot',
        ]
        widgets = {
            'client_name':  w.text('Emri juaj i plotë'),
            'client_city':  w.text('P.sh. Tiranë'),
            'client_email': w.email('email@juaj.com'),
            'client_phone': w.text('+355 6X XXX XXXX'),
            'message':      w.textarea('Ndani përvojën tuaj me ne…', rows=5),
            'rating':       forms.RadioSelect(attrs={'class': 'rating-radio'}),
        }
        labels = {
            'client_name':  'Emri juaj *',
            'client_city':  'Qyteti',
            'client_email': 'Email (nuk shfaqet)',
            'client_phone': 'Telefon (nuk shfaqet)',
            'message':      'Mesazhi juaj *',
            'rating':       'Vlerësimi *',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['agent'].queryset = Agent.objects.filter(is_active=True).order_by('full_name')

    def clean_honeypot(self):
        if self.cleaned_data.get('honeypot', ''):
            raise forms.ValidationError('Spam i zbuluar.')
        return ''

    def clean(self):
        cleaned = super().clean()
        if not cleaned.get('agent') and not (cleaned.get('agent_label') or '').strip():
            self.add_error('agent_label', 'Ju lutem zgjidhni ose shkruani emrin e agjentit.')
        return cleaned
