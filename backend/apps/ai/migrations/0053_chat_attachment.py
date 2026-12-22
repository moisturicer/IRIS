"""Readers' own images for Ask IRIS (IR-1444, ADR-080).

RLS is ENABLEd, not FORCEd, as in 0035 and 0042: Django owns the table and checks the
owner itself; the AI runtime sees only rows of the reader whose grant it has bound.
Its privileges are granted here because `migrate` never runs `provision_research_roles`
(as 0050 to 0052); skipped where the role does not exist yet.
"""

import django.db.models.deletion
import uuid
from django.conf import settings
from django.db import migrations, models

SECURE = """
ALTER TABLE public.ai_chatattachment ENABLE ROW LEVEL SECURITY;
CREATE POLICY iris_attachment_owner ON public.ai_chatattachment
    USING (owner_id = (SELECT iris_authz.current_reader()));
DO $$ BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'iris_ai_runtime') THEN
        GRANT SELECT, DELETE ON public.ai_chatattachment TO iris_ai_runtime;
        GRANT UPDATE (conversation_id) ON public.ai_chatattachment TO iris_ai_runtime;
    END IF;
END $$;
"""


class Migration(migrations.Migration):

    dependencies = [
        ('ai', '0052_verifier_reads_added_by'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='ChatAttachment',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('conversation_id', models.UUIDField(blank=True, null=True)),
                ('data', models.BinaryField()),
                ('media_type', models.CharField(max_length=20)),
                ('width', models.PositiveIntegerField()),
                ('height', models.PositiveIntegerField()),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('owner', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='chat_attachments', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'indexes': [models.Index(fields=['conversation_id'], name='chatattachment_conversation'), models.Index(condition=models.Q(('conversation_id__isnull', True)), fields=['created_at'], name='chatattachment_unsent')],
            },
        ),
        # Dropping the table drops its policy and grants.
        migrations.RunSQL(SECURE, migrations.RunSQL.noop),
    ]
