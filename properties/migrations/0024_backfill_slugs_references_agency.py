from django.db import migrations, models
from django.utils.text import slugify


def _unique(existing, base, limit):
    base = (base or 'item')[:limit - 6] or 'item'
    candidate = base
    n = 1
    while candidate in existing:
        candidate = f'{base}-{n}'
        n += 1
    existing.add(candidate)
    return candidate


def forwards(apps, schema_editor):
    Agency   = apps.get_model('properties', 'Agency')
    Property = apps.get_model('properties', 'Property')

    taken = set(
        Agency.objects.exclude(slug='').values_list('slug', flat=True)
    )
    for agency in Agency.objects.filter(slug='').order_by('pk'):
        agency.slug = _unique(taken, slugify(agency.name) or f'agency-{agency.pk}', 170)
        agency.save(update_fields=['slug'])

    for prop in Property.objects.select_related('agent').order_by('pk'):
        updates = []
        if not prop.reference:
            prop.reference = f'VE-{prop.pk:05d}'
            updates.append('reference')
        if prop.agency_id is None and prop.agent_id and prop.agent.agency_id:
            prop.agency_id = prop.agent.agency_id
            updates.append('agency')
        if updates:
            prop.save(update_fields=updates)


def backwards(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('properties', '0023_favorite_inquiry_userprofile_alter_agency_options_and_more'),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
        migrations.AlterField(
            model_name='agency',
            name='slug',
            field=models.SlugField(blank=True, max_length=170, unique=True),
        ),
    ]
