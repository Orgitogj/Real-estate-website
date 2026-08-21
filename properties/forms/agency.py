from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from ..models import Agency
from . import widgets as w


class AgencyProfileForm(forms.ModelForm):

    class Meta:
        model = Agency
        fields = [
            'name', 'nipt', 'email', 'phone', 'address', 'city',
            'description', 'logo', 'cover',
            'website', 'facebook', 'instagram', 'linkedin',
        ]
        widgets = {
            'name':        w.text('Emri i agjencisë'),
            'nipt':        w.text('L12345678A'),
            'email':       w.email('info@agjencia.com'),
            'phone':       w.text('+355 6X XXX XXXX'),
            'address':     w.text('Rruga, numri'),
            'city':        w.text('Tiranë'),
            'description': w.textarea('Prezantoni agjencinë tuaj…', rows=6),
            'logo':        w.file(accept='image/*'),
            'cover':       w.file(accept='image/*'),
            'website':     w.text('https://…'),
            'facebook':    w.text('https://facebook.com/…'),
            'instagram':   w.text('https://instagram.com/…'),
            'linkedin':    w.text('https://linkedin.com/…'),
        }

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip().lower()
        clash = Agency.objects.filter(email__iexact=email)
        if self.instance.pk:
            clash = clash.exclude(pk=self.instance.pk)
        if clash.exists():
            raise forms.ValidationError('Ky email përdoret nga një agjenci tjetër.')
        return email


class AgencyCreateForm(forms.Form):

    name        = forms.CharField(label='Emri i agjencisë *', widget=w.text('Agjencia Shembull'))
    nipt        = forms.CharField(label='NIPT *', widget=w.text('L12345678A'))
    email       = forms.EmailField(label='Email *', widget=w.email('info@agjencia.com'))
    phone       = forms.CharField(label='Telefon *', widget=w.text('+355 6X XXX XXXX'))
    city        = forms.CharField(label='Qyteti', required=False, widget=w.text('Tiranë'))
    description = forms.CharField(
        label='Përshkrimi', required=False, widget=w.textarea('Përshkrimi i agjencisë…', rows=4),
    )
    password    = forms.CharField(label='Fjalëkalimi *', widget=w.password('Min. 8 karaktere'))
    password2   = forms.CharField(label='Konfirmo fjalëkalimin *', widget=w.password('Përsërisni'))

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(username__iexact=email).exists():
            raise forms.ValidationError('Ky email është regjistruar tashmë si përdorues.')
        if Agency.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('Ky email ekziston tashmë si agjenci.')
        return email

    def clean_nipt(self):
        nipt = self.cleaned_data['nipt'].strip().upper()
        if Agency.objects.filter(nipt__iexact=nipt).exists():
            raise forms.ValidationError('Ky NIPT ekziston tashmë.')
        return nipt

    def clean_password(self):
        password = self.cleaned_data['password']
        try:
            validate_password(password)
        except ValidationError as exc:
            raise forms.ValidationError(exc.messages)
        return password

    def clean(self):
        cleaned = super().clean()
        if cleaned.get('password') and cleaned.get('password') != cleaned.get('password2'):
            self.add_error('password2', 'Fjalëkalimet nuk përputhen.')
        return cleaned


class PasswordChangeForm(forms.Form):

    current_password = forms.CharField(label='Fjalëkalimi aktual', widget=w.password())
    new_password     = forms.CharField(label='Fjalëkalimi i ri', widget=w.password('Min. 8 karaktere'))
    confirm_password = forms.CharField(label='Konfirmo fjalëkalimin', widget=w.password())

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_current_password(self):
        current = self.cleaned_data['current_password']
        if not self.user.check_password(current):
            raise forms.ValidationError('Fjalëkalimi aktual është i pasaktë.')
        return current

    def clean_new_password(self):
        password = self.cleaned_data['new_password']
        try:
            validate_password(password, user=self.user)
        except ValidationError as exc:
            raise forms.ValidationError(exc.messages)
        return password

    def clean(self):
        cleaned = super().clean()
        if cleaned.get('new_password') and cleaned.get('new_password') != cleaned.get('confirm_password'):
            self.add_error('confirm_password', 'Fjalëkalimet e reja nuk përputhen.')
        return cleaned

    def save(self):
        self.user.set_password(self.cleaned_data['new_password'])
        self.user.save()
        return self.user


class LoginForm(forms.Form):
    username = forms.CharField(label='Email ose përdoruesi', widget=w.text('email@shembull.com'))
    password = forms.CharField(label='Fjalëkalimi', widget=w.password('••••••••'))
