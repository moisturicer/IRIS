"""
A requested document can carry the requester's own Template (IR-1381,
ADR-022 Amendment 11). Two blank columns: every existing item has none and
keeps offering RDCO's Template for its slot, as before.
"""

import apps.documents.models
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("documents", "0031_upload_seen"),
    ]

    operations = [
        migrations.AddField(
            model_name="documentrequestitem",
            name="template",
            field=models.FileField(
                blank=True, default="", upload_to=apps.documents.models.template_path
            ),
        ),
        migrations.AddField(
            model_name="documentrequestitem",
            name="template_name",
            field=models.CharField(blank=True, default="", max_length=255),
        ),
    ]
