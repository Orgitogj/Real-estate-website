from django import forms

from ..models import PropertyValuation
from . import widgets as w


class PropertyValuationForm(forms.ModelForm):

    website = forms.CharField(required=False, widget=forms.HiddenInput())

    class Meta:
        model = PropertyValuation
        fields = [
            'prop_type', 'rooms', 'area', 'period', 'condition', 'parking',
            'address', 'expected_price',
            'first_name', 'last_name', 'email', 'phone',
        ]
        widgets = {
            'prop_type':      w.select(),
            'rooms':          w.text('2+1'),
            'area':           w.text('95'),
            'period':         w.select(),
            'condition':      w.select(),
            'parking':        w.select(),
            'address':        w.text('Rruga, zona, qyteti'),
            'expected_price': w.number('120000', min='0', step='0.01'),
            'first_name':     w.text('Emri'),
            'last_name':      w.text('Mbiemri'),
            'email':          w.email('email@shembull.com'),
            'phone':          w.text('+355 6X XXX XXXX'),
        }
        labels = {
            'prop_type':      'Lloji i pronës *',
            'rooms':          'Dhoma',
            'area':           'Sipërfaqja (m²) *',
            'period':         'Periudha e ndërtimit',
            'condition':      'Gjendja',
            'parking':        'Parkimi',
            'address':        'Adresa *',
            'expected_price': 'Çmimi që prisni (€)',
            'first_name':     'Emri *',
            'last_name':      'Mbiemri *',
            'email':          'Email *',
            'phone':          'Telefon *',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ('period', 'condition', 'parking', 'rooms', 'expected_price'):
            self.fields[name].required = False

    def clean_website(self):
        if self.cleaned_data.get('website'):
            raise forms.ValidationError('Spam i zbuluar.')
        return ''

    def clean_area(self):
        area = str(self.cleaned_data.get('area', '')).strip()
        digits = area.replace('m2', '').replace('m²', '').strip()
        if not digits.replace('.', '', 1).isdigit():
            raise forms.ValidationError('Sipërfaqja duhet të jetë numër.')
        return digits


class ValuationStatusForm(forms.Form):
    status = forms.ChoiceField(choices=PropertyValuation.STATUS_CHOICES, widget=w.select())
