from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone

from .agency   import Agency
from .agent    import Agent
from .property import Property


class ContactMessage(models.Model):
    STATUS_CHOICES = [
        ('new',     'Mesazh i ri'),
        ('read',    'Lexuar'),
        ('replied', 'Pergjigjur'),
        ('spam',    'Spam'),
    ]

    name       = models.CharField(max_length=100)
    email      = models.EmailField()
    phone      = models.CharField(max_length=20, blank=True)
    subject    = models.CharField(max_length=200, blank=True)
    message    = models.TextField()
    status     = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new')
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering            = ['-created_at']
        verbose_name        = 'Mesazh Kontakti'
        verbose_name_plural = 'Mesazhe Kontakti'

    def __str__(self):
        return f'{self.name} — {self.subject or "Pa subjekt"}'


class Inquiry(models.Model):
    STATUS_NEW       = 'new'
    STATUS_CONTACTED = 'contacted'
    STATUS_QUALIFIED = 'qualified'
    STATUS_CLOSED    = 'closed'
    STATUS_ARCHIVED  = 'archived'
    STATUS_CHOICES = [
        (STATUS_NEW,       'I ri'),
        (STATUS_CONTACTED, 'Kontaktuar'),
        (STATUS_QUALIFIED, 'I kualifikuar'),
        (STATUS_CLOSED,    'Mbyllur'),
        (STATUS_ARCHIVED,  'Arkivuar'),
    ]

    SOURCE_CHOICES = [
        ('property_detail', 'Faqja e pronës'),
        ('agent_page',      'Faqja e agjentit'),
        ('agency_page',     'Faqja e agjencisë'),
        ('contact',         'Forma e kontaktit'),
    ]

    property = models.ForeignKey(
        Property, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='inquiries', verbose_name='Prona',
    )
    agent  = models.ForeignKey(
        Agent, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='inquiries', verbose_name='Agjenti',
    )
    agency = models.ForeignKey(
        Agency, on_delete=models.CASCADE, null=True, blank=True,
        related_name='inquiries', verbose_name='Agjencia',
    )
    user = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='inquiries', verbose_name='Përdoruesi',
    )

    name    = models.CharField(max_length=120, verbose_name='Emri')
    email   = models.EmailField(verbose_name='Email')
    phone   = models.CharField(max_length=30, blank=True, verbose_name='Telefon')
    message = models.TextField(verbose_name='Mesazhi')

    source     = models.CharField(max_length=30, choices=SOURCE_CHOICES, default='property_detail')
    status     = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_NEW)
    reply      = models.TextField(blank=True, verbose_name='Përgjigja')
    replied_at = models.DateTimeField(null=True, blank=True)

    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering            = ['-created_at']
        verbose_name        = 'Kërkesë / Lead'
        verbose_name_plural = 'Kërkesa / Leads'
        indexes = [
            models.Index(fields=['agency', 'status']),
            models.Index(fields=['-created_at']),
        ]

    def __str__(self):
        target = self.property.title if self.property else '—'
        return f'{self.name} → {target}'

    def save(self, *args, **kwargs):
        if self.agency_id is None:
            if self.property_id and self.property.agency_id:
                self.agency_id = self.property.agency_id
            elif self.agent_id and self.agent.agency_id:
                self.agency_id = self.agent.agency_id
        if self.agent_id is None and self.property_id:
            self.agent_id = self.property.agent_id
        super().save(*args, **kwargs)


class Favorite(models.Model):
    user = models.ForeignKey(
        User, on_delete=models.CASCADE,
        related_name='favorites', verbose_name='Përdoruesi',
    )
    property = models.ForeignKey(
        Property, on_delete=models.CASCADE,
        related_name='favorited_by', verbose_name='Prona',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering            = ['-created_at']
        verbose_name        = 'E preferuar'
        verbose_name_plural = 'Të preferuarat'
        constraints = [
            models.UniqueConstraint(fields=['user', 'property'], name='unique_user_property_favorite'),
        ]

    def __str__(self):
        return f'{self.user} ♥ {self.property}'


class VisitRequest(models.Model):
    STATUS_CHOICES = [
        ('pending',   'Ne pritje'),
        ('confirmed', 'Konfirmuar'),
        ('rejected',  'Refuzuar'),
        ('completed', 'Perfunduar'),
    ]

    property = models.ForeignKey(
        Property, on_delete=models.CASCADE,
        related_name='visit_requests', verbose_name='Prona'
    )
    agent = models.ForeignKey(
        Agent, on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='visit_requests', verbose_name='Agjenti'
    )
    user = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='visit_requests', verbose_name='Përdoruesi',
    )

    name       = models.CharField(max_length=100,        verbose_name='Emri')
    phone      = models.CharField(max_length=20,         verbose_name='Telefoni')
    email      = models.EmailField(blank=True,           verbose_name='Email')
    visit_date = models.DateField(null=True, blank=True, verbose_name='Data e vizitës')
    message    = models.TextField(blank=True,            verbose_name='Mesazhi')

    status     = models.CharField(
        max_length=20, choices=STATUS_CHOICES,
        default='pending', verbose_name='Statusi'
    )
    reply      = models.TextField(blank=True, verbose_name='Përgjigja e agjentit')
    replied_at = models.DateTimeField(null=True, blank=True, verbose_name='Koha e përgjigjes')

    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Krijuar')

    class Meta:
        ordering            = ['-created_at']
        verbose_name        = 'Kërkesë Vizite'
        verbose_name_plural = 'Kërkesat e Vizitave'
        indexes = [
            models.Index(fields=['user', '-created_at']),
        ]

    def __str__(self):
        return f'{self.name} → {self.property.title} ({self.get_status_display()})'


class Testimonial(models.Model):

    STATUS_PENDING  = 'pending'
    STATUS_APPROVED = 'approved'
    STATUS_REJECTED = 'rejected'

    RATING_CHOICES = [(i, '★' * i) for i in range(1, 6)]
    STATUS_CHOICES = [
        (STATUS_PENDING,  'Ne pritje'),
        (STATUS_APPROVED, 'Aprovuar'),
        (STATUS_REJECTED, 'Refuzuar'),
    ]

    client_name  = models.CharField('Emri', max_length=120)
    client_city  = models.CharField('Qyteti', max_length=80, blank=True)
    client_email = models.EmailField('Email', blank=True, help_text='Nuk shfaqet publikisht')
    client_phone = models.CharField(
        'Telefon', max_length=30, blank=True, help_text='Nuk shfaqet publikisht'
    )

    agent = models.ForeignKey(
        Agent, on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='testimonials', verbose_name='Agjenti',
    )
    agent_label = models.CharField(
        'Emri Agjentit (manual)', max_length=120, blank=True,
        help_text='Plotësohet nga klienti nëse agjenti nuk është në listë',
    )

    message = models.TextField('Mesazhi')
    message_short = models.TextField(
        'Preview (opsional)', blank=True,
        help_text='Nëse lihet bosh, merren 220 karakteret e para',
    )

    rating = models.PositiveSmallIntegerField('Vlerësimi', choices=RATING_CHOICES, default=5)
    status = models.CharField(
        'Statusi', max_length=10, choices=STATUS_CHOICES, default=STATUS_PENDING,
    )
    is_featured = models.BooleanField('I Zgjedhur', default=False)
    order       = models.PositiveSmallIntegerField('Rendi', default=0)
    created_at  = models.DateTimeField('Derguar', default=timezone.now)
    approved_at = models.DateTimeField('Aprovuar', null=True, blank=True)

    ip_address  = models.GenericIPAddressField(null=True, blank=True, editable=False)

    class Meta:
        verbose_name        = 'Testimonial'
        verbose_name_plural = 'Testimoniale'
        ordering            = ['order', '-approved_at', '-created_at']

    def __str__(self):
        return f'{self.client_name} → {self.agent_display} [{self.get_status_display()}]'


    @property
    def agent_display(self):
        if self.agent:
            return self.agent.full_name
        return self.agent_label or '—'

    @property
    def is_approved(self):
        return self.status == self.STATUS_APPROVED

    @property
    def preview(self):
        if self.message_short:
            return self.message_short
        return self.message[:220] + ('…' if len(self.message) > 220 else '')

    @property
    def has_more(self):
        if self.message_short:
            return len(self.message) > len(self.message_short)
        return len(self.message) > 220

    @property
    def remainder(self):
        if self.message_short:
            return self.message[len(self.message_short):]
        return self.message[220:]

    def stars_range(self):
        return range(self.rating)

    def empty_stars_range(self):
        return range(5 - self.rating)


    def approve(self):
        self.status      = self.STATUS_APPROVED
        self.approved_at = timezone.now()
        self.save(update_fields=['status', 'approved_at'])

    def reject(self):
        self.status = self.STATUS_REJECTED
        self.save(update_fields=['status'])


class PropertyValuation(models.Model):

    PROP_TYPE_CHOICES = [
        ('vila',       'Vila Luksoze'),
        ('apartment',  'Apartament'),
        ('land',       'Tokë'),
        ('commercial', 'Dyqan/Komerciale'),
    ]
    PERIOD_CHOICES = [
        ('para_1970',  'Para vitit 1970'),
        ('1971_1990',  'Midis 1971 dhe 1990'),
        ('1991_2010',  'Midis 1991 dhe 2010'),
        ('pas_2010',   'Pas vitit 2010'),
    ]
    CONDITION_CHOICES = [
        ('rinovim',  'Për të rinovuar'),
        ('mesatare', 'Gjendje mesatare'),
        ('mire',     'Gjendje e mirë'),
        ('perfekte', 'Në gjendje perfekte'),
    ]
    PARKING_CHOICES = [
        ('Nuk ka parkim', 'Nuk ka parkim'),
        ('garazh',        'Garazh'),
        ('Parkim publik', 'Parkim publik'),
    ]
    STATUS_CHOICES = [
        ('new',       'E re'),
        ('reviewing', 'Duke u shqyrtuar'),
        ('sent',      'Vlerësim i dërguar'),
        ('closed',    'Mbyllur'),
    ]

    prop_type = models.CharField(max_length=20, choices=PROP_TYPE_CHOICES, verbose_name='Lloji')
    rooms     = models.CharField(max_length=5, blank=True, verbose_name='Dhoma')
    area      = models.CharField(max_length=20, verbose_name='Sipërfaqja (m²)')
    period    = models.CharField(max_length=20, choices=PERIOD_CHOICES, blank=True, verbose_name='Periudha')
    condition = models.CharField(max_length=20, choices=CONDITION_CHOICES, blank=True, verbose_name='Gjendja')
    parking   = models.CharField(max_length=20, choices=PARKING_CHOICES, blank=True, verbose_name='Parkimi')
    address   = models.CharField(max_length=250, verbose_name='Adresa')

    first_name = models.CharField(max_length=100, verbose_name='Emri')
    last_name  = models.CharField(max_length=100, verbose_name='Mbiemri')
    email      = models.EmailField(verbose_name='Email')
    phone      = models.CharField(max_length=30, verbose_name='Telefon')

    agency = models.ForeignKey(
        Agency, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='valuations', verbose_name='Agjencia',
    )
    agent = models.ForeignKey(
        Agent, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='valuations', verbose_name='Agjenti',
    )
    expected_price = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True, verbose_name='Çmimi i pritur',
    )

    status     = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new', verbose_name='Statusi')
    notes      = models.TextField(blank=True, verbose_name='Shënime (Admin)')
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering            = ['-created_at']
        verbose_name        = 'Kërkesë Vlerësimi'
        verbose_name_plural = 'Kërkesat e Vlerësimit'

    def __str__(self):
        return f'{self.first_name} {self.last_name} — {self.get_prop_type_display()} ({self.address[:40]})'

    @property
    def full_name(self):
        return f'{self.first_name} {self.last_name}'
