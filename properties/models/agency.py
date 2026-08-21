from django.contrib.auth.models import User
from django.db import models
from django.urls import reverse

from .base import unique_slug
from ..validators import validate_image_upload


class Agency(models.Model):

    name        = models.CharField(max_length=150, verbose_name="Emri i Agjencisë")
    slug        = models.SlugField(max_length=170, unique=True, blank=True)
    nipt        = models.CharField(max_length=20, blank=True, verbose_name="NIPT")
    logo        = models.ImageField(upload_to='agencies/logos/', blank=True, null=True,
                                    validators=[validate_image_upload], verbose_name="Logo")
    cover       = models.ImageField(upload_to='agencies/covers/', blank=True, null=True,
                                    validators=[validate_image_upload], verbose_name="Foto ballore")
    description = models.TextField(blank=True, verbose_name="Përshkrimi")
    email       = models.EmailField(verbose_name="Email")
    phone       = models.CharField(max_length=20, blank=True, verbose_name="Telefon")
    address     = models.CharField(max_length=200, blank=True, verbose_name="Adresa")
    city        = models.CharField(max_length=100, blank=True, verbose_name="Qyteti")

    website     = models.URLField(blank=True, verbose_name="Website")
    facebook    = models.URLField(blank=True, verbose_name="Facebook")
    instagram   = models.URLField(blank=True, verbose_name="Instagram")
    linkedin    = models.URLField(blank=True, verbose_name="LinkedIn")

    owner = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='agency',
        verbose_name="Pronari"
    )

    is_active  = models.BooleanField(default=True, verbose_name="Aktive")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name        = "Agjenci"
        verbose_name_plural = "Agjenci"
        ordering            = ['name']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(Agency, self.name, self, max_length=170)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('agency_detail', kwargs={'slug': self.slug})


    def agents_count(self):
        return self.agents.filter(is_active=True).count()

    def properties_count(self):
        from .property import Property
        return Property.objects.filter(agency=self).count()

    def active_properties_count(self):
        from .property import Property
        return Property.objects.filter(agency=self, available=True).count()
