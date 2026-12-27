from nfl_db import crudLogic, depthCharts
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = ('Pulls each team\'s last ESPN depth chart before each game (receivers and backs) from nflverse into '
            'matchDepthChartEntry, e.g. manage.py depthChartCommand, or manage.py depthChartCommand --season 2025 2026 '
            'to backfill (nothing before 2025). Without --season or --now it only pulls when a game from the '
            'past week has no depth chart stored yet, so it can be scheduled daily. Safe to re-run.')

    def add_arguments(self, parser):
        parser.add_argument('--season', type = int, nargs = '+',
                            help = 'yearOfSeason(s) to pull, whatever the day. Defaults to the current season.')
        parser.add_argument('--now', action = 'store_true',
                            help = 'Pull the current season right away, even if no recent game is missing a depth chart')

    def handle(self, *args, **options):
        seasons = options['season']
        if not seasons:
            if not options['now'] and not depthCharts.recentGamesMissingDepthCharts().exists():
                print("No game from the past week is missing depth charts, so nothing was pulled.")
                return
            seasons = [crudLogic.currentSeasonYear()]

        for seasonYear in seasons:
            try:
                depthCharts.printDepthChartSummary(depthCharts.pullDepthCharts(seasonYear))
            except Exception as e:
                raise CommandError("Depth chart pull for " + str(seasonYear) + " failed: " + repr(e))
