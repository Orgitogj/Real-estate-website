from django.contrib.auth.models import User
from django.db import models
from ..validators import validate_image_upload


class UserProfile(models.Model):

    user = models.OneToOneField(
        User, on_delete=models.CASCADE,
        related_name='profile', verbose_name='Përdoruesi',
    )

    phone   = models.CharField(max_length=30, blank=True, verbose_name='Telefon')
    city    = models.CharField(max_length=100, blank=True, verbose_name='Qyteti')
    avatar  = models.ImageField(
        upload_to='users/avatars/', null=True, blank=True,
        validators=[validate_image_upload], verbose_name='Foto',
    )

    newsletter = models.BooleanField(default=False, verbose_name='Newsletter')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name        = 'Profil Përdoruesi'
        verbose_name_plural = 'Profilet e Përdoruesve'

    def __str__(self):
        return self.display_name

    @property
    def display_name(self):
        full = self.user.get_full_name().strip()
        return full or self.user.username
