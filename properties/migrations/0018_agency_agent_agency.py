import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('properties', '0017_agent_bio_de_agent_bio_el_agent_bio_en_agent_bio_fr_and_more'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='Agency',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=150, verbose_name='Emri i Agjencisë')),
                ('logo', models.ImageField(blank=True, null=True, upload_to='agencies/logos/', verbose_name='Logo')),
                ('description', models.TextField(blank=True, verbose_name='Përshkrimi')),
                ('email', models.EmailField(max_length=254, verbose_name='Email')),
                ('phone', models.CharField(blank=True, max_length=20, verbose_name='Telefon')),
                ('address', models.CharField(blank=True, max_length=200, verbose_name='Adresa')),
                ('is_active', models.BooleanField(default=True, verbose_name='Aktive')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('owner', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='agency', to=settings.AUTH_USER_MODEL, verbose_name='Pronari')),
            ],
            options={
                'verbose_name': 'Agjenci',
                'verbose_name_plural': 'Agjenci',
            },
        ),
        migrations.AddField(
            model_name='agent',
            name='agency',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='agents', to='properties.agency', verbose_name='Agjencia'),
        ),
    ]
