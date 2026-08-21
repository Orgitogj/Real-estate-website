import django.db.models.deletion
import properties.validators
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('properties', '0024_backfill_slugs_references_agency'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name='visitrequest',
            name='user',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='visit_requests', to=settings.AUTH_USER_MODEL, verbose_name='Përdoruesi'),
        ),
        migrations.AlterField(
            model_name='agency',
            name='cover',
            field=models.ImageField(blank=True, null=True, upload_to='agencies/covers/', validators=[properties.validators.validate_image_upload], verbose_name='Foto ballore'),
        ),
        migrations.AlterField(
            model_name='agency',
            name='logo',
            field=models.ImageField(blank=True, null=True, upload_to='agencies/logos/', validators=[properties.validators.validate_image_upload], verbose_name='Logo'),
        ),
        migrations.AlterField(
            model_name='agent',
            name='photo',
            field=models.ImageField(blank=True, null=True, upload_to='agents/photos/', validators=[properties.validators.validate_image_upload], verbose_name='Foto'),
        ),
        migrations.AlterField(
            model_name='jobapplication',
            name='cv',
            field=models.FileField(upload_to='karriera/cv/', validators=[properties.validators.validate_document_upload], verbose_name='CV'),
        ),
        migrations.AlterField(
            model_name='post',
            name='image',
            field=models.ImageField(blank=True, null=True, upload_to='blog/', validators=[properties.validators.validate_image_upload], verbose_name='Imazhi kryesor'),
        ),
        migrations.AlterField(
            model_name='property',
            name='image',
            field=models.ImageField(blank=True, null=True, upload_to='properties/', validators=[properties.validators.validate_image_upload], verbose_name='Foto Kryesore'),
        ),
        migrations.AlterField(
            model_name='propertyimage',
            name='image',
            field=models.ImageField(upload_to='properties/images/', validators=[properties.validators.validate_image_upload], verbose_name='Foto'),
        ),
        migrations.AlterField(
            model_name='userprofile',
            name='avatar',
            field=models.ImageField(blank=True, null=True, upload_to='users/avatars/', validators=[properties.validators.validate_image_upload], verbose_name='Foto'),
        ),
        migrations.AddIndex(
            model_name='visitrequest',
            index=models.Index(fields=['user', '-created_at'], name='properties__user_id_532188_idx'),
        ),
    ]
