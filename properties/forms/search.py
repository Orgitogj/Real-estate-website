from django import forms

from ..filters import PropertyFilters
from ..models import Property
from . import widgets as w


BLANK = [('', 'Të gjitha')]


class PropertySearchForm(forms.Form):

    q = forms.CharField(
        required=False, label='Kërko',
        widget=w.text('Qytet, zonë ose ID listimi…'),
    )
    transaction = forms.ChoiceField(
        required=False, label='Shitje / Qira',
        choices=BLANK + list(Property.TRANSACTION_CHOICES), widget=w.select(),
    )
    type = forms.ChoiceField(
        required=False, label='Lloji i pronës',
        choices=BLANK + list(Property.TYPE_CHOICES), widget=w.select(),
    )
    city = forms.ChoiceField(required=False, label='Qyteti', choices=BLANK, widget=w.select())
    neighborhood = forms.CharField(
        required=False, label='Zona', widget=w.text('Lagjja / zona'),
    )
    min_price = forms.DecimalField(
        required=False, label='Çmimi min', widget=w.number('0', min='0'),
    )
    max_price = forms.DecimalField(
        required=False, label='Çmimi max', widget=w.number('500000', min='0'),
    )
    min_area = forms.IntegerField(
        required=False, label='Sipërfaqja min', widget=w.number('0', min='0'),
    )
    max_area = forms.IntegerField(
        required=False, label='Sipërfaqja max', widget=w.number('300', min='0'),
    )
    bedrooms = forms.ChoiceField(
        required=False, label='Dhoma gjumi',
        choices=[('', 'Të gjitha'), ('1', '1+'), ('2', '2+'), ('3', '3+'), ('4', '4+'), ('5', '5+')],
        widget=w.select(),
    )
    bathrooms = forms.ChoiceField(
        required=False, label='Banjo',
        choices=[('', 'Të gjitha'), ('1', '1+'), ('2', '2+'), ('3', '3+')],
        widget=w.select(),
    )
    furnishing = forms.ChoiceField(
        required=False, label='Mobilimi',
        choices=BLANK + list(Property.FURNISHING_CHOICES), widget=w.select(),
    )
    features = forms.MultipleChoiceField(
        required=False, label='Veçoritë',
        choices=[(key, label) for key, label, _icon in Property.FEATURE_FIELDS],
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'checkbox'}),
    )
    sort = forms.ChoiceField(
        required=False, label='Renditja',
        choices=PropertyFilters.SORT_OPTIONS, widget=w.select(),
    )

    def __init__(self, *args, cities=None, **kwargs):
        super().__init__(*args, **kwargs)
        if cities:
            self.fields['city'].choices = BLANK + [(c, c) for c in cities]
