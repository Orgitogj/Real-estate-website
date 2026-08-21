from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from ..models import UserProfile
from . import widgets as w


class RegisterForm(forms.Form):

    first_name = forms.CharField(label='Emri *', widget=w.text('Emri'))
    last_name  = forms.CharField(label='Mbiemri *', widget=w.text('Mbiemri'))
    email      = forms.EmailField(label='Email *', widget=w.email('email@shembull.com'))
    phone      = forms.CharField(label='Telefon', required=False, widget=w.text('+355 6X XXX XXXX'))
    password   = forms.CharField(label='Fjalëkalimi *', widget=w.password('Min. 8 karaktere'))
    password2  = forms.CharField(label='Konfirmo fjalëkalimin *', widget=w.password('Përsërisni'))
    terms      = forms.BooleanField(
        label='Pranoj kushtet e përdorimit dhe politikën e privatësisë',
        error_messages={'required': 'Duhet të pranoni kushtet për të vazhduar.'},
        widget=w.checkbox(),
    )

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(username__iexact=email).exists() or \
           User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('Ky email është regjistruar tashmë.')
        return email

    def clean_password(self):
        password = self.cleaned_data['password']
        try:
            validate_password(password)
        except ValidationError as exc:
            raise forms.ValidationError(exc.messages)
        return password

    def clean(self):
        cleaned = super().clean()
        password = cleaned.get('password')

        if password and password != cleaned.get('password2'):
            self.add_error('password2', 'Fjalëkalimet nuk përputhen.')

        if password and not self.errors.get('password'):
            candidate = User(
                username=cleaned.get('email', ''),
                email=cleaned.get('email', ''),
                first_name=cleaned.get('first_name', ''),
                last_name=cleaned.get('last_name', ''),
            )
            try:
                validate_password(password, user=candidate)
            except ValidationError as exc:
                self.add_error('password', exc.messages)

        return cleaned

    def save(self):
        data = self.cleaned_data
        user = User.objects.create_user(
            username=data['email'],
            email=data['email'],
            password=data['password'],
            first_name=data['first_name'],
            last_name=data['last_name'],
        )
        UserProfile.objects.create(user=user, phone=data.get('phone', ''))
        return user


class UserAccountForm(forms.ModelForm):

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email']
        widgets = {
            'first_name': w.text('Emri'),
            'last_name':  w.text('Mbiemri'),
            'email':      w.email('email@shembull.com'),
        }
        labels = {'first_name': 'Emri', 'last_name': 'Mbiemri', 'email': 'Email'}

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        clash = User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk)
        if clash.exists():
            raise forms.ValidationError('Ky email përdoret nga një llogari tjetër.')
        return email


class UserProfileForm(forms.ModelForm):

    class Meta:
        model = UserProfile
        fields = ['phone', 'city', 'avatar', 'newsletter']
        widgets = {
            'phone':      w.text('+355 6X XXX XXXX'),
            'city':       w.text('Tiranë'),
            'avatar':     w.file(accept='image/*'),
            'newsletter': w.checkbox(),
        }
        labels = {
            'phone': 'Telefon', 'city': 'Qyteti',
            'avatar': 'Fotoja', 'newsletter': 'Dua të marr njoftime për prona të reja',
        }
