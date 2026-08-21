from django.db import models

from .agency   import Agency
from .agent    import Agent
from .property import Property


class Client(models.Model):
    STATUS_POTENTIAL = 'potential'
    STATUS_ACTIVE    = 'active'
    STATUS_LOST      = 'lost'
    STATUS_CHOICES = [
        (STATUS_POTENTIAL, 'Potencial'),
        (STATUS_ACTIVE,    'Aktiv'),
        (STATUS_LOST,      'Humbur'),
    ]

    SOURCE_CHOICES = [
        ('website',  'Website'),
        ('manual',   'Manual'),
        ('referral', 'Referim'),
        ('social',   'Social Media'),
    ]

    agency = models.ForeignKey(Agency, on_delete=models.CASCADE, related_name='clients')
    agent  = models.ForeignKey(Agent, on_delete=models.SET_NULL, null=True, blank=True, related_name='clients')
    related_property = models.ForeignKey(
        Property, on_delete=models.SET_NULL, null=True, blank=True, related_name='interested_clients'
    )

    name  = models.CharField(max_length=150, verbose_name="Emri")
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=30, blank=True)

    source = models.CharField(max_length=20, choices=SOURCE_CHOICES, default='manual')
    notes  = models.CharField(max_length=255, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_POTENTIAL)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name_plural = 'Clients'

    def __str__(self):
        return self.name


class Meeting(models.Model):
    TYPE_CHOICES = [
        ('viewing', 'Vizitë Prone'),
        ('call',    'Telefonatë'),
        ('signing', 'Nënshkrim Kontrate'),
        ('other',   'Tjetër'),
    ]

    agency = models.ForeignKey(Agency, on_delete=models.CASCADE, related_name='meetings')
    agent  = models.ForeignKey(Agent, on_delete=models.SET_NULL, null=True, blank=True, related_name='meetings')
    client = models.ForeignKey(Client, on_delete=models.SET_NULL, null=True, blank=True, related_name='meetings')
    related_property = models.ForeignKey(
        Property, on_delete=models.SET_NULL, null=True, blank=True, related_name='meetings'
    )

    title     = models.CharField(max_length=150)
    type      = models.CharField(max_length=20, choices=TYPE_CHOICES, default='viewing')
    date      = models.DateField()
    time      = models.TimeField()
    completed = models.BooleanField(default=False)
    notes     = models.CharField(max_length=255, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['date', 'time']

    def __str__(self):
        return f'{self.title} — {self.date}'


class Deal(models.Model):
    TYPE_SALE = 'sale'
    TYPE_RENT = 'rent'
    TYPE_CHOICES = [(TYPE_SALE, 'Shitje'), (TYPE_RENT, 'Qira')]

    PAYMENT_PAID    = 'paid'
    PAYMENT_PARTIAL = 'partial'
    PAYMENT_OVERDUE = 'overdue'
    PAYMENT_PENDING = 'pending'
    PAYMENT_CHOICES = [
        (PAYMENT_PAID,    'I Paguar Plotesisht'),
        (PAYMENT_PARTIAL, 'Pjeserisht i Paguar'),
        (PAYMENT_OVERDUE, 'Vonuar'),
        (PAYMENT_PENDING, 'Në Pritje'),
    ]

    STATUS_ACTIVE    = 'active'
    STATUS_CLOSED    = 'closed'
    STATUS_CANCELLED = 'cancelled'
    STATUS_CHOICES = [
        (STATUS_ACTIVE,    'Aktiv'),
        (STATUS_CLOSED,    'Mbyllur'),
        (STATUS_CANCELLED, 'Anulluar'),
    ]

    agency = models.ForeignKey(Agency, on_delete=models.CASCADE, related_name='deals')
    agent  = models.ForeignKey(Agent, on_delete=models.SET_NULL, null=True, blank=True, related_name='deals')
    client = models.ForeignKey(Client, on_delete=models.SET_NULL, null=True, blank=True, related_name='deals')
    related_property = models.ForeignKey(
        Property, on_delete=models.SET_NULL, null=True, blank=True, related_name='deals'
    )

    type  = models.CharField(max_length=10, choices=TYPE_CHOICES, default=TYPE_SALE)
    price = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    paid  = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    payment_status    = models.CharField(max_length=20, choices=PAYMENT_CHOICES, default=PAYMENT_PENDING)
    next_payment_date = models.DateField(null=True, blank=True)
    status            = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_ACTIVE)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.client} — {self.related_property} (€{self.price})'

    @property
    def remaining(self):
        return self.price - self.paid
