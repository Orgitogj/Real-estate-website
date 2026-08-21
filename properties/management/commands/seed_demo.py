import random
from datetime import timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from properties.models import (
    Agency, Agent, Client, Deal, Favorite, Inquiry, Property, VisitRequest,
)

MARKER = 'Demo · '
DEMO_DOMAIN = 'demo.valorestate.al'

AGENCIES = [
    ('Illyria Properties', 'Tiranë'),
    ('Adriatik Estate', 'Durrës'),
    ('Riviera Homes', 'Vlorë'),
    ('Alpin Real Estate', 'Shkodër'),
    ('Metropol Group', 'Tiranë'),
    ('Egnatia Realty', 'Elbasan'),
]

FIRST = ['Ana', 'Endrit', 'Blerta', 'Dritan', 'Elira', 'Gentian', 'Jonida', 'Klodian', 'Mirela', 'Arben']
LAST = ['Hoxha', 'Krasniqi', 'Shehu', 'Berisha', 'Dervishi', 'Leka', 'Prifti', 'Zeneli']

CITIES = [
    ('Tiranë', ['Blloku', 'Ish-Parku', 'Kombinat', 'Astir', 'Liqeni']),
    ('Durrës', ['Plazh', 'Currila', 'Qendër']),
    ('Vlorë', ['Lungomare', 'Skelë', 'Uji i Ftohtë']),
    ('Shkodër', ['Qendër', 'Rus']),
    ('Elbasan', ['Qendër', 'Shirgjan']),
    ('Sarandë', ['Kodra', 'Port']),
]

TYPES = ['apartment', 'apartment', 'apartment', 'house', 'villa', 'land', 'office', 'shop', 'commercial']
STATUSES = ['available', 'available', 'available', 'sold', 'rented', 'reserved']


class Command(BaseCommand):
    help = 'Seeds reversible demo data for the SuperAdmin dashboard analytics.'

    def add_arguments(self, parser):
        parser.add_argument('--clear', action='store_true', help='Remove all demo data and exit.')
        parser.add_argument('--properties', type=int, default=140)
        parser.add_argument('--seed', type=int, default=7)

    def handle(self, *args, **options):
        if options['clear']:
            self.clear()
            return
        self.seed(options['properties'], options['seed'])

    def clear(self):
        agencies = Agency.objects.filter(name__startswith=MARKER)
        counts = {
            'properties': Property.objects.filter(agency__in=agencies).count(),
            'deals': Deal.objects.filter(agency__in=agencies).count(),
            'inquiries': Inquiry.objects.filter(agency__in=agencies).count(),
            'clients': Client.objects.filter(agency__in=agencies).count(),
            'agents': Agent.objects.filter(agency__in=agencies).count(),
            'agencies': agencies.count(),
        }

        with transaction.atomic():
            Property.objects.filter(agency__in=agencies).delete()
            for agency in agencies:
                owner = agency.owner
                agency.delete()
                if owner and not owner.is_superuser:
                    owner.delete()
            users = User.objects.filter(email__endswith='@' + DEMO_DOMAIN, is_superuser=False)
            counts['users'] = users.count()
            users.delete()

        self.stdout.write(self.style.SUCCESS('Demo data removed:'))
        for key, value in counts.items():
            self.stdout.write(f'   {key:12} {value}')

    def seed(self, target_properties, seed):
        if Agency.objects.filter(name__startswith=MARKER).exists():
            self.stdout.write(self.style.WARNING(
                'Demo data already present. Run with --clear first.'
            ))
            return

        rng = random.Random(seed)
        today = timezone.localdate()
        start = today - timedelta(days=365)

        created = {'agencies': 0, 'agents': 0, 'properties': 0, 'deals': 0,
                   'inquiries': 0, 'clients': 0, 'users': 0, 'visits': 0,
                   'favorites': 0}

        with transaction.atomic():
            agencies = []
            for index, (name, city) in enumerate(AGENCIES):
                email = f'agjenci{index + 1}@{DEMO_DOMAIN}'
                owner = User.objects.create_user(
                    username=email, email=email, password='demo12345',
                    first_name=name.split()[0], last_name='Owner',
                )
                agency = Agency.objects.create(
                    owner=owner, name=MARKER + name, email=email,
                    nipt=f'DEMO{index + 1:05d}', phone='+355 69 000 00{:02d}'.format(index),
                    city=city, description=f'Agjenci demo me bazë në {city}.',
                )
                joined = self.random_date(rng, start, today - timedelta(days=30))
                self.backdate(Agency, agency.pk, 'created_at', joined)
                self.backdate_user(owner, joined)
                agencies.append(agency)
                created['agencies'] += 1
                created['users'] += 1

            agents = []
            for agency in agencies:
                for _ in range(rng.randint(3, 5)):
                    full_name = f'{rng.choice(FIRST)} {rng.choice(LAST)}'
                    email = f'{full_name.lower().replace(" ", ".")}.{rng.randint(100, 999)}@{DEMO_DOMAIN}'
                    user = User.objects.create_user(
                        username=email, email=email, password='demo12345',
                    )
                    agent = Agent.objects.create(
                        user=user, agency=agency, full_name=full_name, email=email,
                        phone='+355 69 {:03d} {:04d}'.format(rng.randint(100, 999), rng.randint(1000, 9999)),
                        experience_years=rng.randint(1, 15),
                        rating=round(rng.uniform(3.8, 5.0), 1),
                        sold_count=rng.randint(0, 40), is_active=True,
                    )
                    joined = self.random_date(rng, start, today)
                    self.backdate_user(user, joined)
                    agents.append(agent)
                    created['agents'] += 1

            for _ in range(60):
                first, last = rng.choice(FIRST), rng.choice(LAST)
                email = f'{first.lower()}.{last.lower()}.{rng.randint(1000, 9999)}@{DEMO_DOMAIN}'
                user = User.objects.create_user(
                    username=email, email=email, password='demo12345',
                    first_name=first, last_name=last,
                )
                self.backdate_user(user, self.random_date(rng, start, today))
                created['users'] += 1

            properties = []
            for _ in range(target_properties):
                agent = rng.choice(agents)
                city, zones = rng.choice(CITIES)
                kind = rng.choice(TYPES)
                status = rng.choice(STATUSES)
                transaction_type = 'rent' if status == 'rented' else rng.choice(['sale', 'sale', 'rent'])
                area = rng.randint(38, 320)
                price = (
                    rng.randint(250, 1800) if transaction_type == 'rent'
                    else rng.randint(45, 480) * 1000
                )

                prop = Property.objects.create(
                    title=f'{self.type_label(kind)} {rng.randint(1, 5)}+1 në {rng.choice(zones)}',
                    description='Pronë demo e gjeneruar për testimin e analitikës.',
                    transaction=transaction_type, type=kind, status=status,
                    price=price, location=f'Rruga {rng.choice(LAST)}, nr. {rng.randint(1, 90)}',
                    city=city, neighborhood=rng.choice(zones),
                    area_m2=area, bedrooms=rng.randint(1, 5), bathrooms=rng.randint(1, 3),
                    floor=rng.randint(0, 12), total_floors=rng.randint(3, 15),
                    year_built=rng.randint(1998, 2025),
                    agent=agent, agency=agent.agency,
                    available=status in ('available', 'reserved'),
                    is_featured=rng.random() < 0.18,
                    views_count=rng.randint(0, 900),
                    latitude=round(rng.uniform(39.6, 42.1), 6),
                    longitude=round(rng.uniform(19.3, 20.9), 6),
                    parking=rng.random() < 0.5, elevator=rng.random() < 0.5,
                    balcony=rng.random() < 0.7, sea_view=rng.random() < 0.2,
                )
                listed = self.random_date(rng, start, today)
                closed = listed + timedelta(days=rng.randint(5, 90))
                if closed > today:
                    closed = today
                Property.objects.filter(pk=prop.pk).update(
                    created_at=self.aware(listed),
                    updated_at=self.aware(closed if status in ('sold', 'rented') else listed),
                )
                properties.append((prop, listed, closed, status))
                created['properties'] += 1

            for agency in agencies:
                for _ in range(rng.randint(6, 14)):
                    client = Client.objects.create(
                        agency=agency,
                        agent=rng.choice([a for a in agents if a.agency_id == agency.pk]),
                        name=f'{rng.choice(FIRST)} {rng.choice(LAST)}',
                        email=f'klient{rng.randint(1000, 9999)}@{DEMO_DOMAIN}',
                        phone='+355 69 {:03d} {:04d}'.format(rng.randint(100, 999), rng.randint(1000, 9999)),
                        source=rng.choice(['website', 'manual', 'referral', 'social']),
                        status=rng.choice(['potential', 'active', 'active', 'lost']),
                    )
                    self.backdate(Client, client.pk, 'created_at', self.random_date(rng, start, today))
                    created['clients'] += 1

            for prop, listed, closed, status in properties:
                if status not in ('sold', 'rented'):
                    continue
                agency_clients = list(Client.objects.filter(agency=prop.agency)[:10])
                deal = Deal.objects.create(
                    agency=prop.agency, agent=prop.agent,
                    client=rng.choice(agency_clients) if agency_clients else None,
                    related_property=prop,
                    type=Deal.TYPE_RENT if status == 'rented' else Deal.TYPE_SALE,
                    price=prop.price,
                    paid=prop.price if rng.random() < 0.6 else prop.price * rng.uniform(0.2, 0.8),
                    payment_status=rng.choice(['paid', 'partial', 'pending']),
                    status=Deal.STATUS_CLOSED,
                )
                self.backdate(Deal, deal.pk, 'created_at', closed)
                created['deals'] += 1

            for prop, listed, _closed, _status in rng.sample(properties, min(90, len(properties))):
                inquiry = Inquiry.objects.create(
                    property=prop, agent=prop.agent, agency=prop.agency,
                    name=f'{rng.choice(FIRST)} {rng.choice(LAST)}',
                    email=f'lead{rng.randint(1000, 9999)}@{DEMO_DOMAIN}',
                    phone='+355 69 {:03d} {:04d}'.format(rng.randint(100, 999), rng.randint(1000, 9999)),
                    message='Jam i interesuar për këtë pronë, a mund të bëjmë një takim?',
                    status=rng.choice(['new', 'new', 'contacted', 'qualified', 'closed']),
                )
                self.backdate(Inquiry, inquiry.pk, 'created_at', self.random_date(rng, listed, today))
                created['inquiries'] += 1

            for prop, listed, _closed, _status in rng.sample(properties, min(40, len(properties))):
                visit = VisitRequest.objects.create(
                    property=prop, agent=prop.agent,
                    name=f'{rng.choice(FIRST)} {rng.choice(LAST)}',
                    phone='+355 69 {:03d} {:04d}'.format(rng.randint(100, 999), rng.randint(1000, 9999)),
                    email=f'vizite{rng.randint(1000, 9999)}@{DEMO_DOMAIN}',
                    status=rng.choice(['pending', 'pending', 'confirmed', 'completed']),
                )
                self.backdate(VisitRequest, visit.pk, 'created_at', self.random_date(rng, listed, today))
                created['visits'] += 1

            customers = list(
                User.objects.filter(email__endswith='@' + DEMO_DOMAIN,
                                    agency__isnull=True, agent_profile__isnull=True)[:20]
            )
            all_properties = [item[0] for item in properties]
            for customer in customers:
                for prop in rng.sample(all_properties, rng.randint(2, 8)):
                    favorite, made = Favorite.objects.get_or_create(user=customer, property=prop)
                    if made:
                        self.backdate(Favorite, favorite.pk, 'created_at',
                                      self.random_date(rng, start, today))
                        created['favorites'] += 1

                for prop in rng.sample(all_properties, rng.randint(1, 4)):
                    inquiry = Inquiry.objects.create(
                        property=prop, agent=prop.agent, agency=prop.agency, user=customer,
                        name=customer.get_full_name() or customer.username,
                        email=customer.email,
                        phone='+355 69 {:03d} {:04d}'.format(rng.randint(100, 999), rng.randint(1000, 9999)),
                        message='Përshëndetje, dua më shumë informacion për këtë pronë.',
                        status=rng.choice(['new', 'contacted', 'qualified']),
                        reply='Faleminderit, ju kontaktojmë së shpejti.' if rng.random() < 0.4 else '',
                    )
                    self.backdate(Inquiry, inquiry.pk, 'created_at',
                                  self.random_date(rng, start, today))
                    created['inquiries'] += 1

        self.stdout.write(self.style.SUCCESS('Demo data created:'))
        for key, value in created.items():
            self.stdout.write(f'   {key:12} {value}')
        self.stdout.write('')
        self.stdout.write('Remove it any time with:  python manage.py seed_demo --clear')

    @staticmethod
    def type_label(kind):
        return {
            'apartment': 'Apartament', 'house': 'Shtëpi', 'villa': 'Vilë',
            'land': 'Truall', 'office': 'Zyrë', 'shop': 'Dyqan',
            'commercial': 'Ambient komercial',
        }.get(kind, 'Pronë')

    @staticmethod
    def random_date(rng, start, end):
        span = (end - start).days
        return start + timedelta(days=rng.randint(0, max(span, 0)))

    @staticmethod
    def aware(value):
        return timezone.make_aware(
            timezone.datetime.combine(value, timezone.datetime.min.time())
        )

    @classmethod
    def backdate(cls, model, pk, field, value):
        model.objects.filter(pk=pk).update(**{field: cls.aware(value)})

    @classmethod
    def backdate_user(cls, user, value):
        User.objects.filter(pk=user.pk).update(date_joined=cls.aware(value))
