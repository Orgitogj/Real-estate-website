from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('properties', '0018_agency_agent_agency'),
    ]

    operations = [
        migrations.AlterField(
            model_name='agency',
            name='description',
            field=models.TextField(blank=True, null=True),
        ),
    ]
