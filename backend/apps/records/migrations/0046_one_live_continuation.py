"""
One continuation per Proposal counts only records that are not deleted
(IR-1389, ADR-032 §6 as amended). Before, a deleted, never-submitted draft
held the Proposal's one continuation for good.

Reversing restores the unconditional constraint. It fails, by design, once a
Proposal has a deleted continuation and a live one: deciding which to drop is
a person's call, not a migration's.
"""

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("records", "0045_ip_release_is_itsos"),
    ]

    operations = [
        migrations.RemoveConstraint(model_name="record", name="record_one_continuation"),
        migrations.AddConstraint(
            model_name="record",
            constraint=models.UniqueConstraint(
                condition=models.Q(("is_deleted", False)),
                fields=("derived_from",),
                name="record_one_continuation",
            ),
        ),
    ]
