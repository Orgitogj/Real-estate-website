import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('properties', '0022_alter_agent_options_remove_agent_is_featured'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='Favorite',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={
                'verbose_name': 'E preferuar',
                'verbose_name_plural': 'Të preferuarat',
                'ordering': ['-created_at'],
            },
        ),
        migrations.CreateModel(
            name='Inquiry',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=120, verbose_name='Emri')),
                ('email', models.EmailField(max_length=254, verbose_name='Email')),
                ('phone', models.CharField(blank=True, max_length=30, verbose_name='Telefon')),
                ('message', models.TextField(verbose_name='Mesazhi')),
                ('source', models.CharField(choices=[('property_detail', 'Faqja e pronës'), ('agent_page', 'Faqja e agjentit'), ('agency_page', 'Faqja e agjencisë'), ('contact', 'Forma e kontaktit')], default='property_detail', max_length=30)),
                ('status', models.CharField(choices=[('new', 'I ri'), ('contacted', 'Kontaktuar'), ('qualified', 'I kualifikuar'), ('closed', 'Mbyllur'), ('archived', 'Arkivuar')], default='new', max_length=20)),
                ('reply', models.TextField(blank=True, verbose_name='Përgjigja')),
                ('replied_at', models.DateTimeField(blank=True, null=True)),
                ('ip_address', models.GenericIPAddressField(blank=True, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={
                'verbose_name': 'Kërkesë / Lead',
                'verbose_name_plural': 'Kërkesa / Leads',
                'ordering': ['-created_at'],
            },
        ),
        migrations.CreateModel(
            name='UserProfile',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('phone', models.CharField(blank=True, max_length=30, verbose_name='Telefon')),
                ('city', models.CharField(blank=True, max_length=100, verbose_name='Qyteti')),
                ('avatar', models.ImageField(blank=True, null=True, upload_to='users/avatars/', verbose_name='Foto')),
                ('newsletter', models.BooleanField(default=False, verbose_name='Newsletter')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'verbose_name': 'Profil Përdoruesi',
                'verbose_name_plural': 'Profilet e Përdoruesve',
            },
        ),
        migrations.AlterModelOptions(
            name='agency',
            options={'ordering': ['name'], 'verbose_name': 'Agjenci', 'verbose_name_plural': 'Agjenci'},
        ),
        migrations.AlterModelOptions(
            name='propertyimage',
            options={'ordering': ['-is_main', 'order'], 'verbose_name': 'Foto Prone', 'verbose_name_plural': 'Foto Pronash'},
        ),
        migrations.AddField(
            model_name='agency',
            name='city',
            field=models.CharField(blank=True, max_length=100, verbose_name='Qyteti'),
        ),
        migrations.AddField(
            model_name='agency',
            name='cover',
            field=models.ImageField(blank=True, null=True, upload_to='agencies/covers/', verbose_name='Foto ballore'),
        ),
        migrations.AddField(
            model_name='agency',
            name='facebook',
            field=models.URLField(blank=True, verbose_name='Facebook'),
        ),
        migrations.AddField(
            model_name='agency',
            name='instagram',
            field=models.URLField(blank=True, verbose_name='Instagram'),
        ),
        migrations.AddField(
            model_name='agency',
            name='linkedin',
            field=models.URLField(blank=True, verbose_name='LinkedIn'),
        ),
        migrations.AddField(
            model_name='agency',
            name='slug',
            field=models.SlugField(blank=True, default='', max_length=170),
        ),
        migrations.AddField(
            model_name='agency',
            name='website',
            field=models.URLField(blank=True, verbose_name='Website'),
        ),
        migrations.AddField(
            model_name='property',
            name='agency',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='properties', to='properties.agency', verbose_name='Agjencia'),
        ),
        migrations.AddField(
            model_name='property',
            name='currency',
            field=models.CharField(choices=[('EUR', '€ EUR'), ('ALL', 'L  ALL'), ('USD', '$ USD')], default='EUR', max_length=3, verbose_name='Monedha'),
        ),
        migrations.AddField(
            model_name='property',
            name='reference',
            field=models.CharField(blank=True, db_index=True, max_length=20, null=True, unique=True, verbose_name='ID e Listimit'),
        ),
        migrations.AddField(
            model_name='property',
            name='video_url',
            field=models.URLField(blank=True, verbose_name='Video (YouTube/Vimeo)'),
        ),
        migrations.AddField(
            model_name='propertyvaluation',
            name='agency',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='valuations', to='properties.agency', verbose_name='Agjencia'),
        ),
        migrations.AddField(
            model_name='propertyvaluation',
            name='agent',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='valuations', to='properties.agent', verbose_name='Agjenti'),
        ),
        migrations.AddField(
            model_name='propertyvaluation',
            name='expected_price',
            field=models.DecimalField(blank=True, decimal_places=2, max_digits=12, null=True, verbose_name='Çmimi i pritur'),
        ),
        migrations.AlterField(
            model_name='property',
            name='price',
            field=models.DecimalField(decimal_places=2, max_digits=12, verbose_name='Çmimi'),
        ),
        migrations.AlterField(
            model_name='property',
            name='type',
            field=models.CharField(choices=[('apartment', 'Apartament'), ('house', 'Shtëpi'), ('villa', 'Vilë'), ('land', 'Tokë'), ('office', 'Zyrë'), ('shop', 'Dyqan'), ('commercial', 'Komerciale'), ('garage', 'Garazh')], default='apartment', max_length=20, verbose_name='Lloji i prones'),
        ),
        migrations.AddIndex(
            model_name='property',
            index=models.Index(fields=['transaction', 'type'], name='properties__transac_080031_idx'),
        ),
        migrations.AddIndex(
            model_name='property',
            index=models.Index(fields=['city'], name='properties__city_74fa1a_idx'),
        ),
        migrations.AddIndex(
            model_name='property',
            index=models.Index(fields=['price'], name='properties__price_32e7c2_idx'),
        ),
        migrations.AddIndex(
            model_name='property',
            index=models.Index(fields=['area_m2'], name='properties__area_m2_aaa21c_idx'),
        ),
        migrations.AddIndex(
            model_name='property',
            index=models.Index(fields=['available', '-created_at'], name='properties__availab_e9ce73_idx'),
        ),
        migrations.AddIndex(
            model_name='property',
            index=models.Index(fields=['agency'], name='properties__agency__a3210d_idx'),
        ),
        migrations.AddField(
            model_name='favorite',
            name='property',
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='favorited_by', to='properties.property', verbose_name='Prona'),
        ),
        migrations.AddField(
            model_name='favorite',
            name='user',
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='favorites', to=settings.AUTH_USER_MODEL, verbose_name='Përdoruesi'),
        ),
        migrations.AddField(
            model_name='inquiry',
            name='agency',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='inquiries', to='properties.agency', verbose_name='Agjencia'),
        ),
        migrations.AddField(
            model_name='inquiry',
            name='agent',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='inquiries', to='properties.agent', verbose_name='Agjenti'),
        ),
        migrations.AddField(
            model_name='inquiry',
            name='property',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='inquiries', to='properties.property', verbose_name='Prona'),
        ),
        migrations.AddField(
            model_name='inquiry',
            name='user',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='inquiries', to=settings.AUTH_USER_MODEL, verbose_name='Përdoruesi'),
        ),
        migrations.AddField(
            model_name='userprofile',
            name='user',
            field=models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='profile', to=settings.AUTH_USER_MODEL, verbose_name='Përdoruesi'),
        ),
        migrations.AddConstraint(
            model_name='favorite',
            constraint=models.UniqueConstraint(fields=('user', 'property'), name='unique_user_property_favorite'),
        ),
        migrations.AddIndex(
            model_name='inquiry',
            index=models.Index(fields=['agency', 'status'], name='properties__agency__b1e8f3_idx'),
        ),
        migrations.AddIndex(
            model_name='inquiry',
            index=models.Index(fields=['-created_at'], name='properties__created_126f8a_idx'),
        ),
    ]
