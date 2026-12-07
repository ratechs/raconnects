import uuid
from django.db import migrations


def populate_lead_codes(apps, schema_editor):
    Lead = apps.get_model("crm", "Lead")

    used_codes = set()

    for lead in Lead.objects.all().iterator():
        while True:
            code = f"RAC{uuid.uuid4().hex[:12].upper()}"

            if code not in used_codes:
                break

        Lead.objects.filter(pk=lead.pk).update(
            lead_code=code
        )

        used_codes.add(code)


class Migration(migrations.Migration):

    dependencies = [
        ("crm", "0004_alter_lead_lead_code"),
    ]

    operations = [
        migrations.RunPython(
            populate_lead_codes,
            migrations.RunPython.noop,
        ),
    ]