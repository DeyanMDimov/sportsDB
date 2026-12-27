from nfl_db.models import nflTeam, nflMatch, player, matchDepthChartEntry
from nfl_db.snapCounts import teamAbbreviation
from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from contextlib import closing
from datetime import timedelta
import csv, gzip, io, requests


# nflverse saves ESPN's depth charts about once a day, one file per season, each row
# stamped with when it was saved. ESPN itself only has the current chart. Files before
# 2025 are laid out differently: one chart per week, and receivers aren't split into
# WR1 and WR2, so there is nothing to pull from them.
depthChartsUrl = "https://github.com/nflverse/nflverse-data/releases/download/depth_charts/depth_charts_{season}.csv.gz"
firstDepthChartSeason = 2025

depthChartPositions = ['WR', 'TE', 'RB', 'FB']
# A chart older than this at kickoff is left out rather than passed off as current.
maximumChartAge = timedelta(days = 7)


def streamCsvRows(url):
    # Row by row: a season's file is around 90 MB unzipped, too much to hold in memory.
    with closing(requests.get(url, timeout = 60, stream = True)) as response:
        if response.status_code == 404:
            return
        response.raise_for_status()
        yield from csv.DictReader(io.TextIOWrapper(gzip.GzipFile(fileobj = response.raw), encoding = 'utf-8', newline = ''))


def recentGamesMissingDepthCharts(lookbackDays = 7):
    # Games from the past week with no depth chart stored yet, so a daily run only
    # downloads the file after a game day. Games kicked off in the last few hours wait:
    # the file may not have their last chart before kickoff yet.
    now = timezone.now()
    return nflMatch.objects.filter(
        datePlayed__gte = now - timedelta(days = lookbackDays),
        datePlayed__lt = now - timedelta(hours = 6)
    ).exclude(id__in = matchDepthChartEntry.objects.values('nflMatch'))


def lastChartsBeforeKickoff(depthRows, kickoffsByTeam):
    # {(matchId, team abbreviation): (chart time, [rows])}, keeping only the newest
    # chart saved before each kickoff. kickoffsByTeam: {abbreviation: [(kickoff, matchId)]}.
    charts = {}
    chartTimes = {}
    for row in depthRows:
        if row['pos_abb'] not in depthChartPositions:
            continue
        if row['dt'] not in chartTimes:
            chartTimes[row['dt']] = parse_datetime(row['dt'])
        chartTime = chartTimes[row['dt']]
        abbreviation = teamAbbreviation(row['team'])
        for kickoff, matchId in kickoffsByTeam.get(abbreviation, []):
            if not kickoff - maximumChartAge <= chartTime < kickoff:
                continue
            chartKey = (matchId, abbreviation)
            if chartKey not in charts or charts[chartKey][0] < chartTime:
                charts[chartKey] = (chartTime, [])
            if charts[chartKey][0] == chartTime:
                charts[chartKey][1].append(row)
    return charts


def pullDepthCharts(seasonYear):
    summary = {'season': seasonYear, 'games': 0, 'stored': 0, 'unchanged': 0, 'missing': 0, 'unmatchedPlayers': {}}
    if seasonYear < firstDepthChartSeason:
        print("nflverse has no dated depth charts before " + str(firstDepthChartSeason) + ".")
        return summary

    teamsByEspnId = {team.espnId: team for team in nflTeam.objects.all()}
    teamsByAbbreviation = {team.abbreviation: team for team in teamsByEspnId.values()}
    kickoffsByTeam = {}
    playedMatches = nflMatch.objects.filter(yearOfSeason = seasonYear, weekOfSeason__gte = 1, datePlayed__lt = timezone.now())
    for match in playedMatches:
        for teamEspnId in [match.homeTeamEspnId, match.awayTeamEspnId]:
            if teamEspnId in teamsByEspnId:
                kickoffsByTeam.setdefault(teamsByEspnId[teamEspnId].abbreviation, []).append((match.datePlayed, match.id))
                summary['games'] += 1

    charts = lastChartsBeforeKickoff(streamCsvRows(depthChartsUrl.format(season = seasonYear)), kickoffsByTeam)
    summary['missing'] = summary['games'] - len(charts)

    espnIds = {int(row['espn_id']) for chartTime, rows in charts.values() for row in rows if row['espn_id'].isdigit()}
    playersByEspnId = {playerObj.espnId: playerObj for playerObj in player.objects.filter(espnId__in = espnIds)}
    storedCharts = {}
    for entry in matchDepthChartEntry.objects.filter(nflMatch__yearOfSeason = seasonYear):
        storedCharts.setdefault((entry.nflMatch_id, entry.team_id), set()).add((entry.position, entry.rank, entry.player_id, entry.chartTime))

    with transaction.atomic():
        for (matchId, abbreviation), (chartTime, rows) in charts.items():
            team = teamsByAbbreviation[abbreviation]
            entries = {}
            for row in rows:
                playerObj = playersByEspnId.get(int(row['espn_id'])) if row['espn_id'].isdigit() else None
                if playerObj == None:
                    summary['unmatchedPlayers'][row['espn_id']] = row['player_name'] + " (" + row['pos_abb'] + ", " + row['team'] + ")"
                    continue
                entries[(row['pos_abb'], int(row['pos_rank']))] = playerObj
            newChart = {(position, rank, playerObj.id, chartTime) for (position, rank), playerObj in entries.items()}
            if storedCharts.get((matchId, team.id)) == newChart:
                summary['unchanged'] += 1
                continue
            matchDepthChartEntry.objects.filter(nflMatch_id = matchId, team = team).delete()
            matchDepthChartEntry.objects.bulk_create([
                matchDepthChartEntry(nflMatch_id = matchId, team = team, player = playerObj, position = position, rank = rank, chartTime = chartTime)
                for (position, rank), playerObj in entries.items()
            ])
            summary['stored'] += 1
    return summary


def printDepthChartSummary(summary):
    print(str(summary['season']) + ": " + str(summary['stored']) + " depth charts stored, "
          + str(summary['unchanged']) + " already stored and unchanged, "
          + str(summary['missing']) + " not found, of " + str(summary['games']) + " (one per team per game played).")
    if len(summary['unmatchedPlayers']) > 0:
        print("   " + str(len(summary['unmatchedPlayers'])) + " players not in the player table, skipped:")
        for espnId, description in sorted(summary['unmatchedPlayers'].items(), key = lambda item: item[1]):
            print("      " + description + " [" + espnId + "]")
