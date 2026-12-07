from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("crm", "0003_lead_lead_code"),
    ]

    operations = [
        migrations.AddField(
            model_name="lead",
            name="lead_code",
            field=models.CharField(
                max_length=20,
                null=True,
                blank=True,
            ),
        ),
    ]