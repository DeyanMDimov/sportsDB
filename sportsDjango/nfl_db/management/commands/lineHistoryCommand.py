from nfl_db import crudLogic, propLines
from nfl_db.models import nflMatch
from django.core.management.base import BaseCommand
from concurrent.futures import ThreadPoolExecutor


class Command(BaseCommand):
    help = ('Fills in the opening and closing spread and total (nflMatchLineSnapshot) for the games of the '
            'given seasons from ESPN, for the line history on the Weekly Summary page. Games that haven\'t '
            'kicked off also get their current line recorded, as a game pull does. '
            'manage.py lineHistoryCommand backfills 2024 to now (ESPN has no opening and closing lines before '
            '2024); manage.py lineHistoryCommand --season 2026 does one season. Safe to re-run.')

    def add_arguments(self, parser):
        parser.add_argument('--season', type = int, nargs = '+',
                            help = 'yearOfSeason(s) to fill in. Defaults to 2024 through the current season.')

    def handle(self, *args, **options):
        seasons = options['season'] or list(range(2024, crudLogic.currentSeasonYear() + 1))
        for seasonYear in seasons:
            matches = list(nflMatch.objects.filter(yearOfSeason = seasonYear).order_by('datePlayed'))
            print(str(seasonYear) + ": fetching odds for " + str(len(matches)) + " games")

            def fetchOdds(match):
                try:
                    return propLines.fetchJson(propLines.espnLeagueUrl + "/events/" + str(match.espnId) + "/competitions/"
                                               + str(match.espnId) + "/odds?lang=en&region=us")
                except Exception as e:
                    print("Couldn't fetch odds for match " + str(match.espnId) + ": " + repr(e))
                    return None

            with ThreadPoolExecutor(max_workers = propLines.fetchWorkers) as pool:
                allOdds = list(pool.map(fetchOdds, matches))

            withHistory = 0
            for match, oddsData in zip(matches, allOdds):
                crudLogic.recordLineSnapshots(match, oddsData, match.datePlayed.isoformat())
                if match.lineSnapshots.exclude(kind = 'pull').exists():
                    withHistory += 1
            print(str(seasonYear) + ": " + str(withHistory) + " of " + str(len(matches)) + " games have an opening or closing line")
