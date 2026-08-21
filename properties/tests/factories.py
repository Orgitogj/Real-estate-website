from django.contrib.auth.models import User

from properties.models import Agency, Agent, Client, Deal, Inquiry, Property


def make_superadmin(username='root'):
    return User.objects.create_superuser(username=username, email=f'{username}@t.al', password='pass12345')


def make_customer(username='klient'):
    return User.objects.create_user(username=username, email=f'{username}@t.al', password='pass12345')


def make_agency(name='Agjencia A', **kwargs):
    owner = User.objects.create_user(
        username=kwargs.pop('owner_username', f'{name.lower().replace(" ", "-")}@t.al'),
        email=f'{name.lower().replace(" ", "-")}@t.al',
        password='pass12345',
    )
    return Agency.objects.create(
        owner=owner,
        name=name,
        email=f'{name.lower().replace(" ", "-")}@t.al',
        phone='0690000000',
        nipt=kwargs.pop('nipt', name[:3].upper() + '123'),
        **kwargs,
    )


def make_agent(agency, full_name='Agjenti Test', **kwargs):
    user = User.objects.create_user(
        username=kwargs.pop('username', f'{full_name.lower().replace(" ", ".")}@t.al'),
        email=f'{full_name.lower().replace(" ", ".")}@t.al',
        password='pass12345',
    )
    return Agent.objects.create(
        user=user,
        agency=agency,
        full_name=full_name,
        email=user.email,
        phone='0690000001',
        **kwargs,
    )


def make_property(agency=None, agent=None, **kwargs):
    data = {
        'title': 'Apartament 2+1',
        'transaction': 'sale',
        'type': 'apartment',
        'status': 'available',
        'price': 100000,
        'location': 'Rruga e Kavajes 12',
        'city': 'Tiranë',
        'neighborhood': 'Blloku',
        'area_m2': 90,
        'bedrooms': 2,
        'bathrooms': 1,
        'available': True,
    }
    data.update(kwargs)
    return Property.objects.create(agency=agency, agent=agent, **data)


def make_inquiry(prop=None, agency=None, agent=None, **kwargs):
    data = {
        'name': 'Klient Test',
        'email': 'klient@t.al',
        'phone': '0690000002',
        'message': 'Jam i interesuar për këtë pronë.',
    }
    data.update(kwargs)
    return Inquiry.objects.create(property=prop, agency=agency, agent=agent, **data)


def make_client(agency, name='Klient CRM'):
    return Client.objects.create(agency=agency, name=name, email='crm@t.al')


def make_deal(agency, client=None, price=50000):
    return Deal.objects.create(agency=agency, client=client, price=price, paid=0)
