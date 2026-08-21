import re

from django import forms

from ..models import JobApplication
from ..validators import validate_document_upload
from . import widgets as w


class JobApplicationForm(forms.ModelForm):

    website = forms.CharField(required=False, widget=forms.HiddenInput())
    privacy = forms.BooleanField(
        required=True, label='Pranoj kushtet e përdorimit',
        error_messages={'required': 'Duhet të pranoni kushtet e përdorimit.'},
        widget=w.checkbox(),
    )

    class Meta:
        model = JobApplication
        fields = ['first_name', 'last_name', 'email', 'phone', 'position', 'cv']
        widgets = {
            'first_name': w.text('Emri'),
            'last_name':  w.text('Mbiemri'),
            'email':      w.email('email@shembull.com'),
            'phone':      w.text('+355 6X XXX XXXX'),
            'position':   w.select(),
            'cv':         w.file(accept='.pdf,.doc,.docx,.png,.jpg,.jpeg'),
        }
        labels = {
            'first_name': 'Emri *', 'last_name': 'Mbiemri *', 'email': 'Email *',
            'phone': 'Telefoni *', 'position': 'Pozicioni *', 'cv': 'CV *',
        }

    def clean_website(self):
        if self.cleaned_data.get('website'):
            raise forms.ValidationError('Spam i zbuluar.')
        return ''

    def clean_phone(self):
        phone = self.cleaned_data.get('phone', '').strip()
        cleaned = re.sub(r'[\s\-\(\)\+\.]', '', phone)
        if not cleaned.isdigit() or len(cleaned) < 6:
            raise forms.ValidationError('Numri i telefonit nuk është valid.')
        return phone

    def clean_cv(self):
        cv = self.cleaned_data.get('cv')
        if not cv:
            raise forms.ValidationError('Ju lutem ngarkoni CV-në tuaj.')
        return validate_document_upload(cv)
