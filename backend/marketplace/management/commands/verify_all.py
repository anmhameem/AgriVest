"""Run the complete AgriVest regression suite against the configured database."""
from django.core.management import call_command
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Verify schema, authentication and all nine features using seeded demo records.'

    def handle(self, *args, **options):
        for command in ('check','verify_models','verify_auth','verify_projects','verify_communication','verify_farm','verify_market'):
            self.stdout.write(self.style.MIGRATE_HEADING('\n=== '+command+' ==='))
            call_command(command, stdout=self.stdout, stderr=self.stderr)
        self.stdout.write(self.style.SUCCESS('\nALL AGRIVEST REGRESSION CHECKS PASSED.'))
