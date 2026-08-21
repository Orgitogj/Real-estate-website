from django import forms
from django.contrib.auth.models import User

from ..models import Agent
from . import widgets as w


class AgentCreateForm(forms.Form):

    full_name      = forms.CharField(label='Emri i plotë *', widget=w.text('Emri Mbiemri'))
    email          = forms.EmailField(label='Email *', widget=w.email('agjenti@agjencia.com'))
    phone          = forms.CharField(label='Telefon *', widget=w.text('+355 6X XXX XXXX'))
    role           = forms.CharField(
        label='Roli', required=False, initial='Agjent Imobiliar', widget=w.text('Agjent Imobiliar'),
    )
    specialization = forms.ChoiceField(
        label='Specializimi', required=False,
        choices=Agent.SPECIALIZATION_CHOICES, widget=w.select(),
    )
    password       = forms.CharField(label='Fjalëkalimi *', widget=w.password('Min. 8 karaktere'))

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(username__iexact=email).exists():
            raise forms.ValidationError('Ky email është regjistruar tashmë.')
        return email

    def clean_password(self):
        password = self.cleaned_data['password']
        if len(password) < 8:
            raise forms.ValidationError('Fjalëkalimi duhet të ketë të paktën 8 karaktere.')
        return password


class AgentForm(forms.ModelForm):

    class Meta:
        model = Agent
        fields = [
            'full_name', 'email', 'phone', 'role', 'specialization',
            'bio', 'experience_years', 'photo', 'linkedin', 'instagram',
            'is_active', 'show_on_about',
        ]
        widgets = {
            'full_name':        w.text('Emri Mbiemri'),
            'email':            w.email('agjenti@agjencia.com'),
            'phone':            w.text('+355 6X XXX XXXX'),
            'role':             w.text('Agjent Imobiliar'),
            'specialization':   w.select(),
            'bio':              w.textarea('Një prezantim i shkurtër…', rows=5),
            'experience_years': w.number('5', min='0'),
            'photo':            w.file(accept='image/*'),
            'linkedin':         w.text('https://linkedin.com/in/…'),
            'instagram':        w.text('https://instagram.com/…'),
        }


class AgentProfileForm(forms.ModelForm):

    class Meta:
        model = Agent
        fields = [
            'full_name', 'phone', 'role', 'specialization',
            'bio', 'experience_years', 'photo', 'linkedin', 'instagram',
        ]
        widgets = AgentForm.Meta.widgets
