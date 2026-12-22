"""Apply a changed shaping rule to papers already read (IR-1439, ADR-067).

    python manage.py reshape_manuscripts --dry-run [--record N ...]
    python manage.py reshape_manuscripts --max-cost 1 [--record N ...]

Shapes each stored Unstructured result again; nothing goes back to
Unstructured. A real run re-chunks, and the workers then pay to embed the
changed passages and to rewrite each paper's AI Overview.
"""

from decimal import Decimal, InvalidOperation

from django.core.management.base import BaseCommand, CommandError

from apps.ai import reshaping


class Command(BaseCommand):
    help = "Shape stored Unstructured reads again, showing the re-embedding cost first."

    def add_arguments(self, parser):
        parser.add_argument("--record", type=int, action="append", dest="record_ids")
        parser.add_argument("--dry-run", action="store_true", help="Print the plan and stop.")
        parser.add_argument(
            "--max-cost", default=None,
            help="Refuse when re-embedding is estimated above this many US dollars. Required for a real run.",
        )

    def handle(self, *args, **options):
        plan = reshaping.plan_reshape(options["record_ids"])
        self.stdout.write(self.style.MIGRATE_HEADING("\nStored reads to shape again"))
        for item in plan.items:
            self.stdout.write(f"  record {item.record_id}: {item.captions} caption(s), "
                              f"{item.chunks} passage(s), {item.embed_tokens:,} tokens")
        self.stdout.write(f"  papers changed       {len(plan.items)} ({plan.unchanged} unchanged)")
        self.stdout.write(f"  captions             {sum(i.captions for i in plan.items)}")
        self.stdout.write(f"  Voyage (upper)       ~US${plan.embed_usd:,.4f}  "
                          f"({sum(i.chunks for i in plan.items)} passages, {plan.embed_tokens:,} tokens)")
        if not plan.cost_per_million:
            self.stdout.write(self.style.WARNING(
                "  AI_EMBEDDING_COST_PER_MILLION_TOKENS is unset: the Voyage figure is 0, not free."))
        self.stdout.write(f"  AI Overviews         up to {len(plan.items)} rewritten; not in the figure above")
        if options["dry_run"]:
            self.stdout.write(self.style.WARNING("\nDry run: nothing was stored or sent."))
            return
        ceiling = self._ceiling(options["max_cost"])
        if Decimal(str(plan.embed_usd)) > ceiling:
            raise CommandError(f"Estimated US${plan.embed_usd:,.4f}, over the ceiling of US${ceiling}. "
                               f"Nothing was stored.")
        self.stdout.write(self.style.SUCCESS(f"\nShaped {reshaping.reshape(plan)} paper(s) again and "
                                             f"queued their re-chunking."))

    def _ceiling(self, raw):
        try:
            ceiling = Decimal(raw) if raw is not None else Decimal(0)
        except InvalidOperation:
            raise CommandError(f"--max-cost must be a number, not {raw!r}.") from None
        if not ceiling.is_finite() or ceiling <= 0:
            raise CommandError("A real run needs --max-cost set above 0: spend is approved before it runs.")
        return ceiling
