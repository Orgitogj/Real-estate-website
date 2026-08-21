from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('properties', '0021_alter_agency_description_client_deal_meeting'),
    ]

    operations = [
        migrations.AlterModelOptions(
            name='agent',
            options={'ordering': ['full_name'], 'verbose_name': 'Agjent', 'verbose_name_plural': 'Agjentë'},
        ),
        migrations.RemoveField(
            model_name='agent',
            name='is_featured',
        ),
    ]
