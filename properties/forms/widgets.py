from django import forms

from ..validators import validate_image_upload


class MultiFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultiImageField(forms.FileField):
    """Multi-upload field that validates every file as a real image.

    Subclasses FileField rather than ImageField because ImageField's own
    to_python assumes a single file, but the per-file validation it would have
    given us is reapplied here via validate_image_upload.
    """

    widget = MultiFileInput

    def __init__(self, *args, **kwargs):
        kwargs.setdefault(
            'widget',
            MultiFileInput(attrs={
                'multiple': True,
                'class': 'input input--file',
                'accept': 'image/jpeg,image/png,image/webp,image/gif',
            }),
        )
        kwargs.setdefault('required', False)
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        single = super().clean
        if isinstance(data, (list, tuple)):
            files = [single(item, initial) for item in data if item]
        elif data in self.empty_values:
            files = []
        else:
            files = [single(data, initial)]

        for upload in files:
            validate_image_upload(upload)
        return files


MultiFileField = MultiImageField


def text(placeholder='', **attrs):
    base = {'class': 'input', 'placeholder': placeholder}
    base.update(attrs)
    return forms.TextInput(attrs=base)


def email(placeholder='', **attrs):
    base = {'class': 'input', 'placeholder': placeholder}
    base.update(attrs)
    return forms.EmailInput(attrs=base)


def number(placeholder='', **attrs):
    base = {'class': 'input', 'placeholder': placeholder}
    base.update(attrs)
    return forms.NumberInput(attrs=base)


def textarea(placeholder='', rows=5, **attrs):
    base = {'class': 'input textarea', 'placeholder': placeholder, 'rows': rows}
    base.update(attrs)
    return forms.Textarea(attrs=base)


def select(**attrs):
    base = {'class': 'input select'}
    base.update(attrs)
    return forms.Select(attrs=base)


def checkbox(**attrs):
    base = {'class': 'checkbox'}
    base.update(attrs)
    return forms.CheckboxInput(attrs=base)


def date(**attrs):
    base = {'class': 'input', 'type': 'date'}
    base.update(attrs)
    return forms.DateInput(attrs=base)


def time(**attrs):
    base = {'class': 'input', 'type': 'time'}
    base.update(attrs)
    return forms.TimeInput(attrs=base)


def file(**attrs):
    base = {'class': 'input input--file'}
    base.update(attrs)
    return forms.ClearableFileInput(attrs=base)


def password(placeholder='', **attrs):
    base = {'class': 'input', 'placeholder': placeholder}
    base.update(attrs)
    return forms.PasswordInput(attrs=base)
