"""UniLink's tables (IR-1453, ADR-081 and ADR-082, both Proposed). Creates tables only.

Two rules a CHECK can't express are triggers: a private submission's items never
get a vector, and neither a profile's subject nor an item's profile changes
afterwards, so the first rule can't be stepped around.
"""

import django.db.models.deletion
import django.utils.timezone
import pgvector.django.indexes
import pgvector.django.vector
import uuid
from django.conf import settings
from django.db import migrations, models

FORWARD = """
CREATE FUNCTION unilink_no_private_vectors() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM ai_profileitem i JOIN ai_workprofile p ON p.id = i.profile_id
         WHERE i.id = NEW.item_id AND p.submission_id IS NOT NULL
    ) THEN
        RAISE EXCEPTION 'a private UniLink submission is never stored as a vector (IR-1453)'
            USING ERRCODE = 'check_violation';
    END IF;
    RETURN NEW;
END;
$$;
CREATE TRIGGER unilink_no_private_vectors
BEFORE INSERT OR UPDATE ON ai_profileitemembedding
FOR EACH ROW EXECUTE FUNCTION unilink_no_private_vectors();

CREATE FUNCTION unilink_subject_is_fixed() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION '%: what a row belongs to never changes (IR-1453)', TG_TABLE_NAME
        USING ERRCODE = 'check_violation';
END;
$$;
CREATE TRIGGER unilink_profile_subject_is_fixed
BEFORE UPDATE ON ai_workprofile FOR EACH ROW
WHEN ((OLD.submission_id, OLD.proposal_id, OLD.paper_id)
      IS DISTINCT FROM (NEW.submission_id, NEW.proposal_id, NEW.paper_id))
EXECUTE FUNCTION unilink_subject_is_fixed();
CREATE TRIGGER unilink_item_profile_is_fixed
BEFORE UPDATE ON ai_profileitem FOR EACH ROW
WHEN (OLD.profile_id IS DISTINCT FROM NEW.profile_id)
EXECUTE FUNCTION unilink_subject_is_fixed();
"""

REVERSE = """
DROP TRIGGER unilink_item_profile_is_fixed ON ai_profileitem;
DROP TRIGGER unilink_profile_subject_is_fixed ON ai_workprofile;
DROP TRIGGER unilink_no_private_vectors ON ai_profileitemembedding;
DROP FUNCTION unilink_subject_is_fixed();
DROP FUNCTION unilink_no_private_vectors();
"""


class Migration(migrations.Migration):

    dependencies = [
        ('ai', '0053_chat_attachment'),
        ('records', '0051_external_publication_with_submission'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='MatchRun',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('settings', models.JSONField(blank=True, default=dict)),
                ('state', models.CharField(choices=[('queued', 'Queued'), ('running', 'Running'), ('done', 'Done'), ('failed', 'Failed')], default='queued', max_length=10)),
                ('reason', models.CharField(blank=True, max_length=60)),
                ('input_tokens', models.PositiveIntegerField(default=0)),
                ('output_tokens', models.PositiveIntegerField(default=0)),
                ('cost_usd', models.DecimalField(decimal_places=6, default=0, max_digits=10)),
                ('step_ms', models.JSONField(blank=True, default=dict)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
        ),
        migrations.CreateModel(
            name='ProfileItem',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('kind', models.CharField(choices=[('offer', 'Offer'), ('need', 'Need'), ('open_end', 'Open end')], max_length=10)),
                ('type', models.CharField(blank=True, choices=[('data', 'Data'), ('equipment', 'Equipment'), ('method', 'Method'), ('expertise', 'Expertise'), ('access', 'Access'), ('software', 'Software'), ('channel', 'Channel')], max_length=12)),
                ('text', models.TextField()),
                ('quote', models.TextField(blank=True)),
                ('plain', models.TextField(blank=True, help_text='The same thing without jargon')),
                ('question', models.TextField(blank=True, help_text='A need asked as one question to the author')),
                ('ideal_offer', models.TextField(blank=True)),
                ('importance', models.CharField(blank=True, choices=[('critical', 'Critical'), ('helpful', 'Helpful')], max_length=10)),
                ('found_by', models.CharField(choices=[('stated', 'The text says so'), ('implied', 'The plan requires it'), ('likely', "A likely offer the text doesn't state"), ('similar', 'Similar projects usually need it'), ('general', 'Most projects need it')], max_length=10)),
                ('section', models.CharField(choices=[('main', 'Main results'), ('more', 'More to consider')], max_length=5)),
                ('seen_in', models.JSONField(blank=True, default=list)),
                ('position', models.PositiveSmallIntegerField(default=0)),
            ],
            options={
                'ordering': ['position', 'id'],
            },
        ),
        migrations.CreateModel(
            name='Match',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('rank', models.PositiveSmallIntegerField()),
                ('other_field', models.BooleanField(default=False, help_text='It comes from another field')),
                ('proposal', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='unilink_matches', to='records.record')),
                ('run', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='matches', to='ai.matchrun')),
            ],
            options={
                'ordering': ['rank'],
            },
        ),
        migrations.CreateModel(
            name='PairNotice',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('told_at', models.DateTimeField(default=django.utils.timezone.now)),
                ('first', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='pair_notices_as_first', to='records.record')),
                ('second', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='pair_notices_as_second', to='records.record')),
            ],
        ),
        migrations.CreateModel(
            name='MatchPair',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('direction', models.CharField(choices=[('they_offer', 'The matched Proposal offers what this one needs'), ('they_need', 'The matched Proposal needs what this one offers')], max_length=10)),
                ('verdict', models.CharField(choices=[('full', 'Full'), ('partial', 'Partial')], max_length=7)),
                ('judgements', models.JSONField(blank=True, default=list)),
                ('need_quote', models.TextField()),
                ('offer_quote', models.TextField()),
                ('reason', models.TextField(blank=True)),
                ('concern', models.TextField(blank=True)),
                ('match', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='pairs', to='ai.match')),
                ('need', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='pairs_as_need', to='ai.profileitem')),
                ('offer', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='pairs_as_offer', to='ai.profileitem')),
            ],
        ),
        migrations.CreateModel(
            name='ProfileItemEmbedding',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('embedding', pgvector.django.vector.VectorField(dimensions=1024)),
                ('source_hash', models.CharField(max_length=64)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('item', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='embeddings', to='ai.profileitem')),
                ('space', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='profile_item_embeddings', to='ai.embeddingspace')),
            ],
        ),
        migrations.CreateModel(
            name='UniLinkSubmission',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('kind', models.CharField(choices=[('text', 'Typed text'), ('proposal', "The owner's own Proposal")], max_length=10)),
                ('title', models.CharField(blank=True, max_length=500)),
                ('text', models.TextField(blank=True)),
                ('state', models.CharField(choices=[('queued', 'Queued'), ('extracting', 'Reading and finding gaps'), ('matching', 'Finding matches'), ('done', 'Done'), ('failed', 'Failed')], default='queued', max_length=10)),
                ('reason', models.CharField(blank=True, max_length=60)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('owner', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='unilink_submissions', to=settings.AUTH_USER_MODEL)),
                ('proposal', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='unilink_submissions', to='records.record')),
            ],
        ),
        migrations.CreateModel(
            name='PaperLink',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('label', models.CharField(choices=[('builds_on', 'Could build on'), ('related', 'Related')], max_length=10)),
                ('project_quote', models.TextField(blank=True)),
                ('paper_quote', models.TextField(blank=True)),
                ('reason', models.TextField(blank=True)),
                ('position', models.PositiveSmallIntegerField(default=0)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('paper', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='linked_from', to='records.record')),
                ('proposal', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='paper_links', to='records.record')),
                ('submission', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='paper_links', to='ai.unilinksubmission')),
            ],
            options={
                'ordering': ['position', 'id'],
            },
        ),
        migrations.AddField(
            model_name='matchrun',
            name='submission',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='runs', to='ai.unilinksubmission'),
        ),
        migrations.CreateModel(
            name='WorkProfile',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('text_hash', models.CharField(max_length=64)),
                ('problem', models.TextField(blank=True, help_text="The problem without the field's jargon")),
                ('model_name', models.CharField(blank=True, max_length=100)),
                ('prompt_version', models.CharField(blank=True, max_length=40)),
                ('state', models.CharField(choices=[('queued', 'Queued'), ('running', 'Running'), ('done', 'Done'), ('failed', 'Failed')], default='queued', max_length=10)),
                ('reason', models.CharField(blank=True, max_length=60)),
                ('usage', models.JSONField(blank=True, default=dict)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('paper', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='paper_profiles', to='records.record')),
                ('proposal', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='proposal_profiles', to='records.record')),
                ('submission', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='profiles', to='ai.unilinksubmission')),
            ],
        ),
        migrations.AddField(
            model_name='profileitem',
            name='profile',
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='items', to='ai.workprofile'),
        ),
        migrations.AddField(
            model_name='matchrun',
            name='profile',
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='runs', to='ai.workprofile'),
        ),
        migrations.AddConstraint(
            model_name='match',
            constraint=models.UniqueConstraint(fields=('run', 'rank'), name='unique_match_rank_per_run'),
        ),
        migrations.AddConstraint(
            model_name='match',
            constraint=models.UniqueConstraint(fields=('run', 'proposal'), name='unique_match_proposal_per_run'),
        ),
        migrations.AddConstraint(
            model_name='match',
            constraint=models.CheckConstraint(condition=models.Q(('rank__gte', 1)), name='match_rank_from_one'),
        ),
        migrations.AddConstraint(
            model_name='pairnotice',
            constraint=models.UniqueConstraint(fields=('first', 'second'), name='unique_pair_notice'),
        ),
        migrations.AddConstraint(
            model_name='pairnotice',
            constraint=models.CheckConstraint(condition=models.Q(('first__lt', models.F('second'))), name='pairnotice_lower_id_first'),
        ),
        migrations.AddConstraint(
            model_name='matchpair',
            constraint=models.UniqueConstraint(fields=('match', 'need', 'offer'), name='unique_pair_per_match'),
        ),
        migrations.AddConstraint(
            model_name='matchpair',
            constraint=models.CheckConstraint(condition=models.Q(models.Q(('need_quote', ''), _negated=True), models.Q(('offer_quote', ''), _negated=True)), name='matchpair_has_both_quotes'),
        ),
        migrations.AddIndex(
            model_name='profileitemembedding',
            index=pgvector.django.indexes.HnswIndex(ef_construction=64, fields=['embedding'], m=16, name='profileitem_embedding_hnsw_idx', opclasses=['vector_cosine_ops']),
        ),
        migrations.AddConstraint(
            model_name='profileitemembedding',
            constraint=models.UniqueConstraint(fields=('item', 'space'), name='unique_profileitem_embedding_per_space'),
        ),
        migrations.AddIndex(
            model_name='unilinksubmission',
            index=models.Index(fields=['owner', '-created_at'], name='unilink_submission_owner'),
        ),
        migrations.AddIndex(
            model_name='unilinksubmission',
            index=models.Index(condition=models.Q(('state__in', ['queued', 'extracting', 'matching'])), fields=['updated_at'], name='unilink_submission_open'),
        ),
        migrations.AddConstraint(
            model_name='unilinksubmission',
            constraint=models.CheckConstraint(condition=models.Q(models.Q(('kind', 'text'), ('proposal__isnull', True), models.Q(('text', ''), _negated=True)), models.Q(('kind', 'proposal'), ('proposal__isnull', False), ('text', ''), ('title', '')), _connector='OR'), name='unilink_submission_text_or_proposal'),
        ),
        migrations.AddConstraint(
            model_name='unilinksubmission',
            constraint=models.CheckConstraint(condition=models.Q(models.Q(('state', 'failed'), _negated=True), models.Q(('reason', ''), _negated=True), _connector='OR'), name='unilink_submission_failed_has_reason'),
        ),
        migrations.AddConstraint(
            model_name='paperlink',
            constraint=models.CheckConstraint(condition=models.Q(models.Q(('proposal__isnull', True), ('submission__isnull', False)), models.Q(('proposal__isnull', False), ('submission__isnull', True)), _connector='OR'), name='paperlink_one_subject'),
        ),
        migrations.AddConstraint(
            model_name='paperlink',
            constraint=models.UniqueConstraint(condition=models.Q(('submission__isnull', False)), fields=('submission', 'paper'), name='paperlink_unique_submission_paper'),
        ),
        migrations.AddConstraint(
            model_name='paperlink',
            constraint=models.UniqueConstraint(condition=models.Q(('proposal__isnull', False)), fields=('proposal', 'paper'), name='paperlink_unique_proposal_paper'),
        ),
        migrations.AddConstraint(
            model_name='paperlink',
            constraint=models.CheckConstraint(condition=models.Q(('label', 'related'), models.Q(('label', 'builds_on'), models.Q(('project_quote', ''), _negated=True), models.Q(('paper_quote', ''), _negated=True)), _connector='OR'), name='paperlink_builds_on_has_both_quotes'),
        ),
        migrations.AddConstraint(
            model_name='workprofile',
            constraint=models.CheckConstraint(condition=models.Q(models.Q(('paper__isnull', True), ('proposal__isnull', True), ('submission__isnull', False)), models.Q(('paper__isnull', True), ('proposal__isnull', False), ('submission__isnull', True)), models.Q(('paper__isnull', False), ('proposal__isnull', True), ('submission__isnull', True)), _connector='OR'), name='workprofile_one_subject'),
        ),
        migrations.AddConstraint(
            model_name='workprofile',
            constraint=models.UniqueConstraint(condition=models.Q(('submission__isnull', False)), fields=('submission', 'text_hash'), name='workprofile_unique_submission_text'),
        ),
        migrations.AddConstraint(
            model_name='workprofile',
            constraint=models.UniqueConstraint(condition=models.Q(('proposal__isnull', False)), fields=('proposal', 'text_hash'), name='workprofile_unique_proposal_text'),
        ),
        migrations.AddConstraint(
            model_name='workprofile',
            constraint=models.UniqueConstraint(condition=models.Q(('paper__isnull', False)), fields=('paper', 'text_hash'), name='workprofile_unique_paper_text'),
        ),
        migrations.AddConstraint(
            model_name='workprofile',
            constraint=models.CheckConstraint(condition=models.Q(models.Q(('state', 'failed'), _negated=True), models.Q(('reason', ''), _negated=True), _connector='OR'), name='workprofile_failed_has_reason'),
        ),
        migrations.AddIndex(
            model_name='profileitem',
            index=models.Index(fields=['profile', 'kind'], name='profileitem_profile_kind'),
        ),
        migrations.AddConstraint(
            model_name='profileitem',
            constraint=models.CheckConstraint(condition=models.Q(models.Q(('section', 'main'), _negated=True), models.Q(('quote', ''), _negated=True), _connector='OR'), name='profileitem_main_has_quote'),
        ),
        migrations.AddConstraint(
            model_name='profileitem',
            constraint=models.CheckConstraint(condition=models.Q(models.Q(('section', 'main'), _negated=True), ('found_by__in', ['stated', 'implied']), _connector='OR'), name='profileitem_main_is_not_a_guess'),
        ),
        migrations.AddConstraint(
            model_name='profileitem',
            constraint=models.CheckConstraint(condition=models.Q(('type__in', ['data', 'equipment', 'method', 'expertise', 'access', 'software', 'channel']), models.Q(('found_by', 'general'), ('type', '')), _connector='OR'), name='profileitem_type_in_closed_list'),
        ),
        migrations.AddConstraint(
            model_name='matchrun',
            constraint=models.CheckConstraint(condition=models.Q(models.Q(('state', 'failed'), _negated=True), models.Q(('reason', ''), _negated=True), _connector='OR'), name='matchrun_failed_has_reason'),
        ),
        migrations.RunSQL(FORWARD, REVERSE),
    ]
