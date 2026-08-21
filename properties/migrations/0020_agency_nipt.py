from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('properties', '0019_alter_agency_description'),
    ]

    operations = [
        migrations.AddField(
            model_name='agency',
            name='nipt',
            field=models.CharField(blank=True, max_length=20, verbose_name='NIPT'),
        ),
    ]
