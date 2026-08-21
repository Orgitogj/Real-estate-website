from django.db import models
from ..validators import validate_document_upload


class JobApplication(models.Model):
    POSITION_CHOICES = [
        ('Office manager',          'Office Manager'),
        ('Office asistant',         'Office Assistant'),
        ('Real Estate consultant',  'Real Estate Consultant'),
        ('Graphic Designer',        'Graphic Designer'),
        ('Marketing Specialist',    'Marketing Specialist'),
        ('Social media specialist', 'Social Media Specialist'),
    ]
    STATUS_CHOICES = [
        ('new',       'I Ri'),
        ('reviewing', 'Duke Shqyrtuar'),
        ('interview', 'Intervistë'),
        ('accepted',  'Pranuar'),
        ('rejected',  'Refuzuar'),
    ]

    first_name = models.CharField(max_length=100, verbose_name='Emri')
    last_name  = models.CharField(max_length=100, verbose_name='Mbiemri')
    email      = models.EmailField(               verbose_name='Email')
    phone      = models.CharField(max_length=20,  verbose_name='Telefoni')
    position   = models.CharField(
        max_length=50, choices=POSITION_CHOICES, verbose_name='Pozicioni'
    )
    cv         = models.FileField(upload_to='karriera/cv/', validators=[validate_document_upload],
                                 verbose_name='CV')
    status     = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default='new', verbose_name='Statusi'
    )

    notes      = models.TextField(blank=True, verbose_name='Shenime (Admin)')
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering            = ['-created_at']
        verbose_name        = 'Aplikim karriere'
        verbose_name_plural = 'Aplikimet e karrierës'

    def __str__(self):
        return f'{self.first_name} {self.last_name} — {self.position}'

    @property
    def full_name(self):
        return f'{self.first_name} {self.last_name}'
