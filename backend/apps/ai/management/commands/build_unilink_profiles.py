"""Read open Proposals and published papers for UniLink, with the price shown first (IR-1455).

    python manage.py build_unilink_profiles --dry-run
    python manage.py build_unilink_profiles --max-cost 5 [--record N ...]

A proposal's title and abstract become offers and needs; a published paper's
text becomes open ends. The access rule is checked again before every send, and
unchanged text is skipped, so a stopped run can be repeated.

The whole run is one admitted run whose limit is --max-cost, so a call that
could pass it is refused before it is sent, repeated calls included.
"""

import uuid
from collections import Counter
from dataclasses import replace
from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db.models import Sum

from apps.ai.admission import errors, scope
from apps.ai.admission.ledger import ALIAS
from apps.ai.admission.limits import NotConfigured, enforcing, read_limits
from apps.ai.models import ProviderReservation
from apps.ai.unilink.profile_plan import plan_profiles
from apps.ai.unilink.profiles import PAPER, PROPOSAL, Outcome, build


class Command(BaseCommand):
    help = "Read open proposals and published papers for UniLink, showing the price first."

    def add_arguments(self, parser):
        parser.add_argument("--record", type=int, action="append", dest="record_ids")
        parser.add_argument("--dry-run", action="store_true", help="Print the price and stop.")
        parser.add_argument(
            "--max-cost", default=None,
            help="The most this run may spend, in US dollars. Required for a real run.",
        )

    def handle(self, *args, **options):
        try:
            plan = plan_profiles(options["record_ids"])
        except NotConfigured as error:
            raise CommandError(f"The price can't be worked out. Not set: {error}. Nothing was sent.") from None
        self._write_plan(plan)
        if options["dry_run"]:
            self.stdout.write(self.style.WARNING("\nDry run: nothing was sent."))
            return

        ceiling = self._ceiling(options["max_cost"])
        if not settings.AI_UNILINK_ENABLED:
            raise CommandError("AI_UNILINK_ENABLED is off. Nothing was sent.")
        if not enforcing():
            raise CommandError("AI_PROVIDER_ADMISSION is not 'enforce', so spending isn't limited. Nothing was sent.")
        if plan.usd > ceiling:
            raise CommandError(
                f"This could cost US${plan.usd:,.2f}, over the ceiling of US${ceiling:,.2f}. Nothing was sent. "
                f"Narrow the run with --record, or raise the ceiling deliberately."
            )
        self._run(plan, ceiling)

    def _run(self, plan, ceiling):
        limit = replace(read_limits().campaign, cost_micros=int(ceiling * 1_000_000), active_ms=None)
        outcomes, failures = Counter(), []
        with scope.run(scope.new_run(f"unilink-build:{uuid.uuid4().hex}", ceiling=limit)) as run:
            for number, item in enumerate(plan.to_read):
                result = build(item.source.record_id)
                outcomes[result.outcome.value] += 1
                if result.outcome is Outcome.FAILED:
                    failures.append(f"record {item.source.record_id}: {result.reason}")
                if errors.STICKY & set(run.denials):
                    left = len(plan.to_read) - number - 1
                    failures.append(f"stopped at the spending limit with {left} not tried")
                    break
        summary = ", ".join(f"{count} {name}" for name, count in outcomes.items()) or "nothing to read"
        self.stdout.write(f"\nDone: {summary}. Charged US${self._charged(run.key):,.4f}.")
        if failures:
            raise CommandError("; ".join(failures))

    def _charged(self, run_key):
        """From the spending ledger, which also charges calls that failed after they were sent."""
        micros = ProviderReservation.objects.using(ALIAS).filter(run_key=run_key).aggregate(
            total=Sum("charge_cost_micros"))["total"]
        return Decimal(micros or 0) / 1_000_000

    def _ceiling(self, raw):
        try:
            ceiling = Decimal(raw) if raw is not None else Decimal(0)
        except InvalidOperation:
            raise CommandError(f"--max-cost must be a number, not {raw!r}.") from None
        if not ceiling.is_finite() or ceiling <= 0:
            raise CommandError("A real run needs --max-cost set above 0: spend is approved before it runs.")
        return ceiling

    def _write_plan(self, plan):
        self.stdout.write(self.style.MIGRATE_HEADING("\nUniLink profiles"))
        self.stdout.write(f"  open proposals to read     {plan.count(PROPOSAL)}")
        self.stdout.write(f"  published papers to read   {plan.count(PAPER)}")
        self.stdout.write(f"  model calls                {plan.calls}")
        self.stdout.write(f"  price                      up to about US${plan.usd:,.4f}, more if a reply is asked for twice")
        for reason, count in plan.skipped.most_common():
            self.stdout.write(f"  skipped {count:>6}  {reason}")
