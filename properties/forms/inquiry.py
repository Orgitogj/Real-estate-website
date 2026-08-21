import re

from django import forms

from ..models import ContactMessage, Inquiry, VisitRequest
from . import widgets as w

PHONE_RE = re.compile(r'^[0-9]{6,15}$')


def normalize_phone(value):
    return re.sub(r'[\s\-\(\)\+\.]', '', value or '')


class HoneypotMixin(forms.Form):
    website = forms.CharField(required=False, widget=forms.HiddenInput())

    def clean_website(self):
        if self.cleaned_data.get('website'):
            raise forms.ValidationError('Spam i zbuluar.')
        return ''


class InquiryForm(HoneypotMixin, forms.ModelForm):

    class Meta:
        model = Inquiry
        fields = ['name', 'email', 'phone', 'message']
        widgets = {
            'name':    w.text('Emri juaj i plotë'),
            'email':   w.email('email@shembull.com'),
            'phone':   w.text('+355 6X XXX XXXX'),
            'message': w.textarea('Jam i interesuar për këtë pronë…', rows=4),
        }
        labels = {
            'name':    'Emri *',
            'email':   'Email *',
            'phone':   'Telefon',
            'message': 'Mesazhi *',
        }

    def clean_name(self):
        name = self.cleaned_data.get('name', '').strip()
        if len(name) < 3:
            raise forms.ValidationError('Emri duhet të ketë të paktën 3 karaktere.')
        return name

    def clean_phone(self):
        phone = self.cleaned_data.get('phone', '').strip()
        if phone and not PHONE_RE.match(normalize_phone(phone)):
            raise forms.ValidationError('Numri i telefonit nuk është valid.')
        return phone

    def clean_message(self):
        message = self.cleaned_data.get('message', '').strip()
        if len(message) < 10:
            raise forms.ValidationError('Mesazhi është shumë i shkurtër (min. 10 karaktere).')
        if len(message) > 5000:
            raise forms.ValidationError('Mesazhi është shumë i gjatë (max. 5000 karaktere).')
        return message


class VisitRequestForm(HoneypotMixin, forms.ModelForm):

    class Meta:
        model = VisitRequest
        fields = ['name', 'phone', 'email', 'visit_date', 'message']
        widgets = {
            'name':       w.text('Emri juaj'),
            'phone':      w.text('+355 6X XXX XXXX'),
            'email':      w.email('email@shembull.com'),
            'visit_date': w.date(),
            'message':    w.textarea('Kur ju përshtatet?', rows=3),
        }
        labels = {
            'name':       'Emri *',
            'phone':      'Telefoni *',
            'email':      'Email',
            'visit_date': 'Data e preferuar',
            'message':    'Shënim',
        }

    def clean_name(self):
        name = self.cleaned_data.get('name', '').strip()
        if len(name) < 3:
            raise forms.ValidationError('Emri duhet të ketë të paktën 3 karaktere.')
        return name

    def clean_phone(self):
        phone = self.cleaned_data.get('phone', '').strip()
        if not PHONE_RE.match(normalize_phone(phone)):
            raise forms.ValidationError('Numri i telefonit nuk është valid.')
        return phone


class ContactForm(HoneypotMixin, forms.ModelForm):

    privacy = forms.BooleanField(
        required=True, label='Pranoj politikën e privatësisë',
        error_messages={'required': 'Duhet të pranoni politikën e privatësisë për të vazhduar.'},
        widget=w.checkbox(),
    )

    class Meta:
        model = ContactMessage
        fields = ['name', 'email', 'phone', 'subject', 'message']
        widgets = {
            'name':    w.text('Emri juaj'),
            'email':   w.email('email@shembull.com'),
            'phone':   w.text('+355 6X XXX XXXX'),
            'subject': w.text('Për çfarë po na shkruani?'),
            'message': w.textarea('Mesazhi juaj…', rows=6),
        }
        labels = {
            'name':    'Emri *',
            'email':   'Email *',
            'phone':   'Telefon',
            'subject': 'Subjekti',
            'message': 'Mesazhi *',
        }

    def clean_name(self):
        name = self.cleaned_data.get('name', '').strip()
        if len(name) < 4:
            raise forms.ValidationError('Emri duhet të ketë të paktën 4 karaktere.')
        if len(name) > 60:
            raise forms.ValidationError('Emri nuk mund të jetë më i gjatë se 60 karaktere.')
        if re.search(r'[<>{}|\\^`]', name):
            raise forms.ValidationError('Emri përmban karaktere të pavlefshme.')
        return name

    def clean_phone(self):
        phone = self.cleaned_data.get('phone', '').strip()
        if not phone:
            return phone
        cleaned = normalize_phone(phone)
        if not cleaned.isdigit():
            raise forms.ValidationError('Numri i telefonit duhet të përmbajë vetëm shifra.')
        if len(cleaned) < 6:
            raise forms.ValidationError('Numri i telefonit është shumë i shkurtër.')
        if len(cleaned) > 15:
            raise forms.ValidationError('Numri i telefonit është shumë i gjatë.')
        return phone

    def clean_message(self):
        message = self.cleaned_data.get('message', '').strip()
        if len(message) < 10:
            raise forms.ValidationError('Mesazhi është shumë i shkurtër (min. 10 karaktere).')
        if len(message) > 5000:
            raise forms.ValidationError(f'Mesazhi është shumë i gjatë ({len(message)}/5000 karaktere).')
        return message


class LeadStatusForm(forms.Form):
    status = forms.ChoiceField(choices=Inquiry.STATUS_CHOICES, widget=w.select())


class LeadReplyForm(forms.Form):
    reply = forms.CharField(
        label='Përgjigja', widget=w.textarea('Shkruani përgjigjen tuaj…', rows=5),
    )
    status = forms.ChoiceField(
        choices=Inquiry.STATUS_CHOICES, initial=Inquiry.STATUS_CONTACTED, widget=w.select(),
    )
