
"""Keep the CRM database empty.

Usage:
    python manage.py seed_demo
    python manage.py seed_demo --reset
"""

from django.core.management.base import BaseCommand
from crm import models as m


class Command(BaseCommand):
    help = "Keep CRM business data empty."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Delete all existing CRM business records."
        )

    def handle(self, *args, **options):

        if options["reset"]:
            models = [
                m.QuoteLine,
                m.Quote,
                m.Note,
                m.Meeting,
                m.Call,
                m.Task,
                m.Document,
                m.Opportunity,
                m.Case,
                m.Lead,
                m.Contact,
                m.Account,
                m.Campaign,
                m.Product,
            ]

            for model in models:
                deleted, _ = model.objects.all().delete()
                self.stdout.write(
                    f"{model.__name__}: {deleted} records deleted"
                )

        self.stdout.write(
            self.style.SUCCESS(
                "CRM is ready. No demo business data was created."
            )
        )
