from django.db import models
from django.urls import reverse
from django.utils.text import slugify
from django.utils.translation import gettext_lazy as _

from .agent import Agent
from .base  import unique_slug
from ..validators import validate_image_upload


class PostCategory(models.Model):
    name       = models.CharField(max_length=100, verbose_name='Emri')
    slug       = models.SlugField(unique=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name        = 'Kategori Blogu'
        verbose_name_plural = 'Kategori Blogu'
        ordering            = ['name']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class Post(models.Model):
    STATUS_CHOICES = [
        ('draft',     _('Draft')),
        ('published', _('Publiko')),
    ]

    title    = models.CharField(max_length=200, verbose_name='Titulli')
    slug     = models.SlugField(unique=True, blank=True, max_length=220)
    category = models.ForeignKey(
        PostCategory, on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='posts', verbose_name='Kategoria'
    )
    author = models.ForeignKey(
        Agent, on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='posts', verbose_name='Autori'
    )
    image        = models.ImageField(
        upload_to='blog/', blank=True, null=True,
        validators=[validate_image_upload], verbose_name='Imazhi kryesor'
    )
    body         = models.TextField(verbose_name='Teksti')
    excerpt      = models.TextField(max_length=300, blank=True, verbose_name='Pershkrim i shkurter')
    status       = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default='draft', verbose_name='Statusi'
    )
    views        = models.PositiveIntegerField(default=0, editable=False)
    published_at = models.DateTimeField(null=True, blank=True)
    created_at   = models.DateTimeField(auto_now_add=True)
    updated_at   = models.DateTimeField(auto_now=True)

    class Meta:
        ordering            = ['-created_at']
        verbose_name        = 'Artikull'
        verbose_name_plural = 'Artikuj'

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(Post, self.title, self)
        if not self.excerpt and self.body:
            self.excerpt = self.body[:250] + ('...' if len(self.body) > 250 else '')
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('blog_detail', kwargs={'slug': self.slug})


class Comment(models.Model):
    post       = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='comments')
    name       = models.CharField(max_length=100,  verbose_name='Emri')
    email      = models.EmailField(                verbose_name='Email')
    body       = models.TextField(max_length=1000, verbose_name='Komenti')
    approved   = models.BooleanField(default=False, verbose_name='Aprovuar')
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering            = ['created_at']
        verbose_name        = 'Koment'
        verbose_name_plural = 'Komente'

    def __str__(self):
        return f'{self.name} — {self.post.title[:40]}'
