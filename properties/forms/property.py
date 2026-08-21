from django import forms

from ..models import Property
from . import widgets as w


class PropertyForm(forms.ModelForm):

    gallery = w.MultiFileField(label='Foto shtesë për galerinë')
    delete_images = forms.CharField(required=False, widget=forms.HiddenInput())

    class Meta:
        model = Property
        fields = [
            'title', 'description', 'transaction', 'type', 'status',
            'price', 'currency', 'is_negotiable',
            'location', 'city', 'neighborhood', 'latitude', 'longitude',
            'area_m2', 'bedrooms', 'bathrooms', 'floor', 'total_floors',
            'year_built', 'furnishing',
            'parking', 'balcony', 'elevator', 'pool', 'garden', 'storage',
            'air_conditioning', 'heating', 'sea_view', 'mountain_view',
            'image', 'video_url',
            'available', 'is_featured', 'is_new',
        ]
        widgets = {
            'title':        w.text('P.sh. Apartament 2+1 me pamje nga deti'),
            'description':  w.textarea('Përshkruani pronën në detaje…', rows=7),
            'transaction':  w.select(),
            'type':         w.select(),
            'status':       w.select(),
            'price':        w.number('120000', step='0.01', min='0'),
            'currency':     w.select(),
            'location':     w.text('Rruga, numri'),
            'city':         w.text('Tiranë'),
            'neighborhood': w.text('Blloku'),
            'latitude':     w.number('41.327500', step='0.000001'),
            'longitude':    w.number('19.818700', step='0.000001'),
            'area_m2':      w.number('95', min='0'),
            'bedrooms':     w.number('2', min='0'),
            'bathrooms':    w.number('1', min='0'),
            'floor':        w.number('4'),
            'total_floors': w.number('8', min='0'),
            'year_built':   w.number('2018', min='1800'),
            'furnishing':   w.select(),
            'image':        w.file(accept='image/*'),
            'video_url':    w.text('https://youtube.com/…'),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs.setdefault('class', 'checkbox')
        self.fields['furnishing'].required = False
        self.fields['description'].required = False

    def clean_price(self):
        price = self.cleaned_data.get('price')
        if price is not None and price <= 0:
            raise forms.ValidationError('Çmimi duhet të jetë më i madh se zero.')
        return price

    def clean_area_m2(self):
        area = self.cleaned_data.get('area_m2')
        if not area:
            raise forms.ValidationError('Sipërfaqja është e detyrueshme.')
        return area

    def clean(self):
        cleaned = super().clean()
        floor = cleaned.get('floor')
        total = cleaned.get('total_floors')
        if floor is not None and total is not None and floor > total:
            self.add_error('floor', 'Kati nuk mund të jetë më i lartë se katet totale.')

        latitude = cleaned.get('latitude')
        longitude = cleaned.get('longitude')
        if (latitude is None) != (longitude is None):
            self.add_error(
                'longitude',
                'Vendosni të dyja koordinatat ose asnjërën.',
            )
        return cleaned

    def deleted_image_ids(self):
        raw = self.cleaned_data.get('delete_images', '')
        return [int(part) for part in raw.split(',') if part.strip().isdigit()]
