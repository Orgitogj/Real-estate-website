from django.db import models
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from .agency import Agency
from .agent  import Agent
from .base   import unique_slug
from ..validators import validate_image_upload


class PropertyQuerySet(models.QuerySet):

    def published(self):
        return self.filter(available=True)

    def for_agency(self, agency):
        return self.filter(models.Q(agency=agency) | models.Q(agent__agency=agency)).distinct()

    def with_relations(self):
        return self.select_related('agent', 'agency').prefetch_related('images')

    def geolocated(self):
        return self.filter(latitude__isnull=False, longitude__isnull=False)


class Property(models.Model):

    TRANSACTION_CHOICES = [
        ('sale', _('Shitje')),
        ('rent', _('Qira')),
    ]

    TYPE_CHOICES = [
        ('apartment',  _('Apartament')),
        ('house',      _('Shtëpi')),
        ('villa',      _('Vilë')),
        ('land',       _('Tokë')),
        ('office',     _('Zyrë')),
        ('shop',       _('Dyqan')),
        ('commercial', _('Komerciale')),
        ('garage',     _('Garazh')),
    ]

    STATUS_CHOICES = [
        ('available', _('E disponueshme')),
        ('sold',      _('Shitur')),
        ('for_rent',  _('Për Qira')),
        ('rented',    _('Dhënë me qira')),
        ('reserved',  _('Rezervuar')),
    ]

    FURNISHING_CHOICES = [
        ('furnished',   _('E mobiluar')),
        ('unfurnished', _('Pa mobilje')),
        ('partial',     _('Pjesërisht e mobiluar')),
    ]

    CURRENCY_CHOICES = [
        ('EUR', '€ EUR'),
        ('ALL', 'L  ALL'),
        ('USD', '$ USD'),
    ]

    FEATURE_FIELDS = [
        ('parking',          _('Parking'),      'fa-car'),
        ('balcony',          _('Ballkon'),      'fa-door-open'),
        ('elevator',         _('Ashensor'),     'fa-elevator'),
        ('pool',             _('Pishinë'),      'fa-water-ladder'),
        ('garden',           _('Kopsht'),       'fa-tree'),
        ('storage',          _('Depo'),         'fa-boxes-stacked'),
        ('air_conditioning', _('Kondicioner'),  'fa-snowflake'),
        ('heating',          _('Ngrohje'),      'fa-fire'),
        ('sea_view',         _('Pamje deti'),   'fa-umbrella-beach'),
        ('mountain_view',    _('Pamje mali'),   'fa-mountain'),
    ]

    title       = models.CharField(max_length=200, verbose_name="Titulli")
    slug        = models.SlugField(max_length=220, unique=True, blank=True)
    reference   = models.CharField(
        max_length=20, unique=True, blank=True, null=True,
        db_index=True, verbose_name="ID e Listimit",
    )
    description = models.TextField(blank=True, verbose_name="Përshkrimi")
    transaction = models.CharField(
        max_length=10, choices=TRANSACTION_CHOICES,
        default='sale', verbose_name="Tipi"
    )
    type        = models.CharField(
        max_length=20, choices=TYPE_CHOICES,
        default='apartment', verbose_name="Lloji i prones"
    )
    status      = models.CharField(
        max_length=20, choices=STATUS_CHOICES,
        default='available', verbose_name="Statusi"
    )

    price         = models.DecimalField(
        max_digits=12, decimal_places=2, verbose_name="Çmimi"
    )
    currency      = models.CharField(
        max_length=3, choices=CURRENCY_CHOICES, default='EUR', verbose_name="Monedha"
    )
    is_negotiable = models.BooleanField(default=False, verbose_name="Çmim i negociueshëm")

    location     = models.CharField(max_length=200, verbose_name="Adresa")
    city         = models.CharField(max_length=100, default='Tiranë', verbose_name="Qyteti")
    neighborhood = models.CharField(max_length=100, blank=True, verbose_name="Lagja/Zona")
    latitude     = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude    = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)

    area_m2      = models.PositiveIntegerField(default=0, verbose_name="Sipërfaqe (m²)")
    bedrooms     = models.PositiveIntegerField(null=True, blank=True, verbose_name="Dhoma gjumi")
    bathrooms    = models.PositiveIntegerField(null=True, blank=True, verbose_name="Banjo")
    floor        = models.IntegerField(null=True, blank=True, verbose_name="Kati")
    total_floors = models.PositiveIntegerField(null=True, blank=True, verbose_name="Katet totale")
    year_built   = models.PositiveIntegerField(null=True, blank=True, verbose_name="Viti i ndërtimit")
    furnishing   = models.CharField(
        max_length=20, choices=FURNISHING_CHOICES,
        blank=True, verbose_name="Mobilimi"
    )

    parking          = models.BooleanField(default=False, verbose_name="Parking")
    balcony          = models.BooleanField(default=False, verbose_name="Ballkon")
    elevator         = models.BooleanField(default=False, verbose_name="Ashensor")
    pool             = models.BooleanField(default=False, verbose_name="Pishinë")
    garden           = models.BooleanField(default=False, verbose_name="Kopsht")
    storage          = models.BooleanField(default=False, verbose_name="Depo")
    air_conditioning = models.BooleanField(default=False, verbose_name="Kondicionim")
    heating          = models.BooleanField(default=False, verbose_name="Ngrohje")
    sea_view         = models.BooleanField(default=False, verbose_name="Pamje deti")
    mountain_view    = models.BooleanField(default=False, verbose_name="Pamje mali")

    image     = models.ImageField(
        upload_to='properties/', blank=True, null=True,
        validators=[validate_image_upload], verbose_name="Foto Kryesore"
    )
    video_url = models.URLField(blank=True, verbose_name="Video (YouTube/Vimeo)")

    agent  = models.ForeignKey(
        Agent, on_delete=models.SET_NULL,
        null=True, blank=True, verbose_name="Agjenti"
    )
    agency = models.ForeignKey(
        Agency, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='properties', verbose_name="Agjencia"
    )

    available   = models.BooleanField(default=True, verbose_name="E Disponueshme")
    is_featured = models.BooleanField(default=False, verbose_name="Featured")
    is_new      = models.BooleanField(default=False, verbose_name="I Ri")
    views_count = models.PositiveIntegerField(default=0, verbose_name="Vizita")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = PropertyQuerySet.as_manager()

    class Meta:
        verbose_name        = "Pronë"
        verbose_name_plural = "Prona"
        ordering            = ['-is_featured', '-created_at']
        indexes = [
            models.Index(fields=['transaction', 'type']),
            models.Index(fields=['city']),
            models.Index(fields=['price']),
            models.Index(fields=['area_m2']),
            models.Index(fields=['available', '-created_at']),
            models.Index(fields=['agency']),
        ]

    def __str__(self):
        return f"{self.title} — {self.city}"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(Property, self.title, self)

        if self.agency_id is None and self.agent_id and self.agent.agency_id:
            self.agency_id = self.agent.agency_id

        super().save(*args, **kwargs)

        if not self.reference:
            Property.objects.filter(pk=self.pk).update(reference=f'VE-{self.pk:05d}')
            self.reference = f'VE-{self.pk:05d}'

    def get_absolute_url(self):
        return reverse('property_detail', kwargs={'slug': self.slug})


    @property
    def address(self):
        return self.location

    @property
    def listing_id(self):
        return self.reference or f'VE-{self.pk:05d}'

    @property
    def currency_symbol(self):
        return {'EUR': '€', 'USD': '$', 'ALL': 'L'}.get(self.currency, '€')

    @property
    def price_per_m2(self):
        if self.area_m2:
            return round(float(self.price) / self.area_m2)
        return None

    @property
    def has_coordinates(self):
        return self.latitude is not None and self.longitude is not None

    @property
    def map_bbox(self):
        if not self.has_coordinates:
            return None
        lat, lng = float(self.latitude), float(self.longitude)
        return f'{lng - 0.006},{lat - 0.004},{lng + 0.006},{lat + 0.004}'

    def get_main_image(self):
        img = self.images.filter(is_main=True).first()
        if not img:
            img = self.images.first()
        return img

    @property
    def cover_url(self):
        img = self.get_main_image()
        if img and img.image:
            return img.image.url
        if self.image:
            return self.image.url
        return None

    def gallery(self):
        return self.images.all()

    def active_features(self):
        return [
            (label, icon)
            for field, label, icon in self.FEATURE_FIELDS
            if getattr(self, field, False)
        ]


class PropertyImage(models.Model):
    property = models.ForeignKey(
        Property, on_delete=models.CASCADE,
        related_name='images'
    )
    image   = models.ImageField(upload_to='properties/images/', validators=[validate_image_upload],
                                verbose_name="Foto")
    caption = models.CharField(max_length=200, blank=True, verbose_name="Titulli")
    is_main = models.BooleanField(default=False, verbose_name="Foto Kryesore")
    order   = models.PositiveSmallIntegerField(default=0, verbose_name="Rendi")

    class Meta:
        verbose_name        = "Foto Prone"
        verbose_name_plural = "Foto Pronash"
        ordering            = ['-is_main', 'order']

    def __str__(self):
        return f"Foto — {self.property.title}"

    def save(self, *args, **kwargs):
        if self.is_main:
            PropertyImage.objects.filter(
                property=self.property, is_main=True
            ).exclude(pk=self.pk).update(is_main=False)
        super().save(*args, **kwargs)
