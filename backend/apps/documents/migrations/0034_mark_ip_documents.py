"""
Mark the seeded IP Requirements with their IP kind (IR-1356, ADR-077).

From here RDCO sets the kind in Setup; this only fills in the five documents
IPAMS seeded (`0003_seed_upload_slots`), by their seeded names. Patent Search
Report and Intellectual Property Application Status are not filings, so they
stay unmarked. A renamed slot is left for RDCO to mark.
"""

from django.db import migrations

KINDS = {
    "Patent Draft": "patent",
    "Utility Model": "utility_model",
    "Industrial Design": "industrial_design",
    "Trademark": "trademark",
    "Copyright": "copyright",
}


def mark(apps, schema_editor):
    UploadSlot = apps.get_model("documents", "UploadSlot")
    for name, kind in KINDS.items():
        UploadSlot.objects.filter(name=name, record__isnull=True).update(ip_kind=kind)


def unmark(apps, schema_editor):
    apps.get_model("documents", "UploadSlot").objects.update(ip_kind="")


class Migration(migrations.Migration):
    dependencies = [("documents", "0033_ip_document_status")]
    operations = [migrations.RunPython(mark, unmark)]
