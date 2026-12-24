# Written for IR-1454 (ADR-082 decision 10): two teams are told that their
# open proposals may help each other.
#
# Reversing removes nothing: the type may already name sent notices, and
# deleting it would cascade to them.
from django.db import migrations


def seed(apps, schema_editor):
    apps.get_model("notifications", "NotificationType").objects.get_or_create(name="Proposal Match")


class Migration(migrations.Migration):
    dependencies = [("notifications", "0014_file_quarantined_type")]

    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
