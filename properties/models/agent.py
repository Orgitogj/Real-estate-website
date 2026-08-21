from django.contrib.auth.models import User
from django.db import models
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from .agency import Agency
from ..validators import validate_image_upload


class Agent(models.Model):

    SPECIALIZATION_CHOICES = [
        ('buying and selling',  _('Shitje dhe blerje pronash')),
        ('rent management',     _('Menaxhim i pronave me qera')),
        ('property valuation',  _('Vlerësim prone')),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='agent_profile',
        null=True, blank=True,
    )

    agency = models.ForeignKey(
        Agency,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='agents',
        verbose_name="Agjencia"
    )

    full_name        = models.CharField(max_length=100, verbose_name="Emri i Plotë")
    email            = models.EmailField(               verbose_name="Email")
    phone            = models.CharField(max_length=20,  verbose_name="Telefon")
    photo            = models.ImageField(
        upload_to='agents/photos/', null=True, blank=True,
        validators=[validate_image_upload], verbose_name="Foto"
    )

    specialization   = models.CharField(
        max_length=50, choices=SPECIALIZATION_CHOICES,
        default='residential', verbose_name="Specializimi"
    )
    bio              = models.TextField(blank=True,           verbose_name="Bio")
    experience_years = models.PositiveIntegerField(default=0, verbose_name="Vitet e eksperiences")
    rating           = models.DecimalField(
        max_digits=3, decimal_places=1, default=5.0,          verbose_name="Rating"
    )
    sold_count       = models.PositiveIntegerField(default=0, verbose_name="Prona të Shitura")
    linkedin         = models.URLField(blank=True,            verbose_name="LinkedIn")
    instagram        = models.URLField(blank=True,            verbose_name="Instagram")
    role             = models.CharField(
        max_length=100, default='Agjent Imobiliar',           verbose_name="Roli"
    )

    is_active     = models.BooleanField(default=True, verbose_name="Aktiv")
    show_on_about = models.BooleanField(default=True, verbose_name="Shfaq në about")

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name        = "Agjent"
        verbose_name_plural = "Agjentë"
        ordering            = ['full_name']

    def __str__(self):
        return self.full_name

    def get_absolute_url(self):
        return reverse('agent_detail', kwargs={'pk': self.pk})

    def get_active_listings(self):
        return self.property_set.filter(available=True).count()

    @property
    def rating_display(self):
        value = float(self.rating)
        return f'{value:.1f}' if value != int(value) else str(int(value))
