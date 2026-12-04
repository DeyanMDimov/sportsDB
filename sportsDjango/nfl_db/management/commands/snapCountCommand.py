from nfl_db import crudLogic, snapCounts
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = ('Pulls player snap counts from the nflverse snap_counts release into playerMatchUsage, e.g. '
            'manage.py snapCountCommand, or manage.py snapCountCommand --season 2024 2025 to backfill. '
            'Without --season or --now it only pulls when a game from the past week has no snap counts '
            'stored yet, so it can be scheduled daily. Safe to re-run: stored rows are only updated '
            'when the figures changed.')

    def add_arguments(self, parser):
        parser.add_argument('--season', type = int, nargs = '+',
                            help = 'yearOfSeason(s) to pull, whatever the day. Defaults to the current season.')
        parser.add_argument('--now', action = 'store_true',
                            help = 'Pull the current season right away, even if no recent game is missing snap counts')

    def handle(self, *args, **options):
        seasons = options['season']
        if not seasons:
            if not options['now'] and not snapCounts.recentGamesMissingSnapCounts().exists():
                print("No game from the past week is missing snap counts, so nothing was pulled.")
                return
            seasons = [crudLogic.currentSeasonYear()]

        for seasonYear in seasons:
            try:
                snapCounts.printSnapCountSummary(snapCounts.pullSnapCounts(seasonYear))
            except Exception as e:
                raise CommandError("Snap count pull for " + str(seasonYear) + " failed: " + repr(e))
