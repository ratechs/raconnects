"""Bulk-import a CSV (e.g. a Suite DJexport):  python manage.py import_csv accounts accounts.csv --user admin"""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from crm import csvio
from crm.registry import MODULES


class Command(BaseCommand):
    help = "Import records for a module from a CSV file."

    def add_arguments(self, parser):
        parser.add_argument("module", choices=[k for k, v in MODULES.items() if v.importable])
        parser.add_argument("path")
        parser.add_argument("--user", default="admin", help="Username recorded as creator / default owner.")

    def handle(self, *args, **opts):
        User = get_user_model()
        user = User.objects.filter(username=opts["user"]).first()
        if user is None:
            raise CommandError(f"User '{opts['user']}' not found.")
        try:
            with open(opts["path"], encoding="utf-8-sig", errors="replace") as fh:
                text = fh.read()
        except OSError as exc:
            raise CommandError(str(exc))
        created, errors = csvio.import_csv(MODULES[opts["module"]], text, user)
        self.stdout.write(self.style.SUCCESS(f"{created} record(s) imported."))
        for line in errors:
            self.stderr.write(line)
