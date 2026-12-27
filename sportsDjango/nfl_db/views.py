from django.shortcuts import render, redirect
from django.http import HttpResponse, HttpResponseBadRequest, JsonResponse
from django.utils.http import urlencode
from django.core import serializers
import json
from nfl_db.models import nflTeam, nflMatch, teamMatchPerformance, driveOfPlay, player, playerTeamTenure, playerWeekStatus, playByPlay
from nfl_db.models import passerStatSplit, rusherStatSplit, receiverStatSplit, returnerStatSplit
from django.db import models
from nfl_db import bettingModelV3, businessLogic, crudLogic, players, propBoard, propLines
from nfl_db.models import playerPropLine
import datetime, time, requests, traceback, re
from zoneinfo import ZoneInfo

# Create your views here.

def index(request):
    return render (request, 'nfl/base.html')

def getData(request):

    weeksOnPage = weeksOnPage_Helper()
    yearsOnPage = yearsOnPage_Helper()

    pageDictionary = {}
    pageDictionary['weeks'] = weeksOnPage_Helper()
    pageDictionary['years'] = yearsOnPage_Helper()
    pageDictionary['teams'] = nflTeam.objects.all().order_by('abbreviation')

    if request.method == 'GET':
        if 'dataCleanup' in request.GET:
            # Two steps: the button previews what is wrong, and only a second
            # click with dataCleanup=run actually deletes anything.
            cleanupAction = request.GET['dataCleanup']
            if cleanupAction in ['dates', 'datesRun']:
                pageDictionary['dateReport'] = crudLogic.backfillWeekStatusDates(applyChanges = cleanupAction == 'datesRun')
            else:
                pageDictionary['cleanupReport'] = crudLogic.runPlayerDataCleanup(applyChanges = cleanupAction == 'run')
            return render(request, 'nfl/pullData.html', pageDictionary)

        if 'season' in request.GET and 'week' in request.GET:     
        #     inputReq = request.GET
        #     yearOfSeason = inputReq['season'].strip()
        #     weekOfSeason = inputReq['week'].strip()

        #     pageDictionary['sel_year'] = yearOfSeason
        #     pageDictionary['start_week'] = weekOfSeason
            
        #     url = ('https://sports.core.api.espn.com/v2/sports/football/leagues/nfl/seasons/'+yearOfSeason+'/types/2/weeks/'+weekOfSeason+'/events')
        #     response = requests.get(url)
        #     data = response.json()
        #     gameLinks = data['items']

        #     for link in gameLinks:
                
        #         gameDataResponse = requests.get(link['$ref'])
        #         gameData = gameDataResponse.json()

        #         matchEspnId = gameData['id']
        #         dateOfGameFromApi = gameData['date']
        #         dateOfGame = datetime.datetime.fromisoformat(dateOfGameFromApi.replace("Z", ":00"))

        #         homeTeamEspnId = gameData['competitions'][0]['competitors'][0]['id']
        #         awayTeamEspnId = gameData['competitions'][0]['competitors'][1]['id']
        #         homeTeamAbbr = nflTeam.objects.get(espnId = homeTeamEspnId).abbreviation
        #         awayTeamAbbr = nflTeam.objects.get(espnId = awayTeamEspnId).abbreviation
        #         print()
        #         print("Processing " + homeTeamAbbr + " vs. " + awayTeamAbbr)

        #         gameStatusUrl = gameData['competitions'][0]['status']['$ref']
        #         gameStatusResponse = requests.get(gameStatusUrl)
        #         gameStatus = gameStatusResponse.json()

        #         gameCompleted = (gameStatus['type']['completed'] == True)
        #         gameOvertime = ("OT" in gameStatus['type']['detail']) 

        #         oddsUrl = gameData['competitions'][0]['odds']['$ref']
        #         print(gameData['competitions'][0]['odds'])
        #         oddsResponse = requests.get(oddsUrl)
        #         oddsData = oddsResponse.json()

        #         existingMatch = None
        #         existingHomeTeamPerf = None
        #         existingAwayTeamPerf = None
                
        #         responseMessage = ""

        #         try:
        #             existingMatch = nflMatch.objects.get(espnId = matchEspnId)
        #         except Exception as e:
        #                 print(e)
                
                
        #         if datetime.datetime.now()<dateOfGame or gameCompleted == False:
        #             print("updating scheduled match")
        #             businessLogic.createOrUpdateScheduledNflMatch(existingMatch, gameData, oddsData, weekOfSeason, yearOfSeason)
        #         else:
        #             print("creating or updating matchData")
        #             homeTeamStatsUrl = gameData['competitions'][0]['competitors'][0]['statistics']['$ref']
        #             homeTeamStatsResponse = requests.get(homeTeamStatsUrl)
        #             homeTeamStats = homeTeamStatsResponse.json()

        #             homeTeamScoreUrl = gameData['competitions'][0]['competitors'][0]['score']['$ref']
        #             homeTeamScoreResponse = requests.get(homeTeamScoreUrl)
        #             homeTeamScore = homeTeamScoreResponse.json()

        #             awayTeamStatsUrl = gameData['competitions'][0]['competitors'][1]['statistics']['$ref']
        #             awayTeamStatsResponse = requests.get(awayTeamStatsUrl)
        #             awayTeamStats = awayTeamStatsResponse.json()
                    
        #             awayTeamScoreUrl = gameData['competitions'][0]['competitors'][1]['score']['$ref']
        #             awayTeamScoreResponse = requests.get(awayTeamScoreUrl)
        #             awayTeamScore = awayTeamScoreResponse.json()

        #             drivesDataUrl = gameData['competitions'][0]['drives']['$ref']
        #             drivesDataResponse = requests.get(drivesDataUrl)
        #             drivesData = drivesDataResponse.json()

        #             playsDataUrl = gameData['competitions'][0]['details']['$ref']
                    
        #             playsDataResponse = requests.get(playsDataUrl)
        #             playsData = playsDataResponse.json()

                    
                    
        #             matchData = businessLogic.createOrUpdateNflMatch(existingMatch, gameData, gameCompleted, gameOvertime, homeTeamScore, homeTeamStats, awayTeamScore, awayTeamStats, oddsData, playsData, drivesData, weekOfSeason, yearOfSeason)

        #             try:
        #                 businessLogic.createTeamPerformance(homeTeamScore, homeTeamStats, matchData.espnId, matchData.homeTeamEspnId, matchData.awayTeamEspnId, playsData, drivesData, seasonWeek=weekOfSeason, seasonYear=yearOfSeason)
        #                 businessLogic.createTeamPerformance(awayTeamScore, awayTeamStats, matchData.espnId, matchData.awayTeamEspnId, matchData.homeTeamEspnId, playsData, drivesData, seasonWeek=weekOfSeason, seasonYear=yearOfSeason)

        #                 pageDictionary['responseMessage'] = "Successfully pulled in Week " + str(weekOfSeason) + " for " + str(yearOfSeason)
        #             except Exception as e: 
        #                 businessLogic.updateTeamPerformance(homeTeamScore, homeTeamStats, matchData.espnId, matchData.homeTeamEspnId, matchData.awayTeamEspnId, playsData, drivesData, weekOfSeason, yearOfSeason)
        #                 businessLogic.updateTeamPerformance(awayTeamScore, awayTeamStats, matchData.espnId, matchData.awayTeamEspnId, matchData.homeTeamEspnId, playsData, drivesData, weekOfSeason, yearOfSeason)

        #     return render (request, 'nfl/pullData.html', pageDictionary)
            pass

        if 'espnGameId' in request.GET:
            inputReq = request.GET
            matchEspnId = inputReq['espnGameId'].strip()
            
            try:
                # Fetch the match data from ESPN API
                matchURL = f"http://sports.core.api.espn.com/v2/sports/football/leagues/nfl/events/{matchEspnId}?lang=en&region=us"
                matchResponse = requests.get(matchURL)
                
                if matchResponse.status_code != 200:
                    pageDictionary['specificMatchMessage'] = f"Error: Could not find match with ID {matchEspnId}"
                    return render(request, 'nfl/pullData.html', pageDictionary)
                
                gameData = matchResponse.json()
                
                # Get the week and year from the existing match or game data
                try:
                    existingMatch = nflMatch.objects.get(espnId=matchEspnId)
                    weekOfSeason = existingMatch.weekOfSeason
                    yearOfSeason = existingMatch.yearOfSeason
                except nflMatch.DoesNotExist:
                    # Extract from game data if match doesn't exist
                    seasonUrl = gameData['season']['$ref']
                    seasonResponse = requests.get(seasonUrl)
                    seasonData = seasonResponse.json()
                    yearOfSeason = seasonData['year']
                    
                    weekUrl = gameData['week']['$ref']
                    weekResponse = requests.get(weekUrl)
                    weekData = weekResponse.json()
                    weekOfSeason = weekData['number']
                
                # Process the game
                homeTeamEspnId = gameData['competitions'][0]['competitors'][0]['id']
                awayTeamEspnId = gameData['competitions'][0]['competitors'][1]['id']
                homeTeamAbbr = nflTeam.objects.get(espnId=homeTeamEspnId).abbreviation
                awayTeamAbbr = nflTeam.objects.get(espnId=awayTeamEspnId).abbreviation
                
                print(f"Reprocessing match {matchEspnId}: {homeTeamAbbr} vs {awayTeamAbbr}")
                
                crudLogic.processGameData(gameData, weekOfSeason, yearOfSeason)

                plays_updated, scoring_corrected = crudLogic.reprocessMatchPlays(matchEspnId)
        
                pageDictionary['specificMatchMessage'] = f"Successfully reprocessed match {matchEspnId}: {homeTeamAbbr} vs {awayTeamAbbr} (Week {weekOfSeason}, {yearOfSeason}). Updated {plays_updated} plays, corrected {scoring_corrected} scoring flags."
                
            except Exception as e:
                print(f"Error reprocessing match {matchEspnId}: {e}")
                pageDictionary['specificMatchMessage'] = f"Error reprocessing match {matchEspnId}: {str(e)}"
            
            return render(request, 'nfl/pullData.html', pageDictionary)
        
        elif 'season' in request.GET and 'startWeek' in request.GET and 'endWeek' in request.GET:
            inputReq = request.GET
            
            yearOfSeason = int(inputReq['season'].strip())
            
            startWeek = int(inputReq['startWeek'].strip())
            endWeek = int(inputReq['endWeek'].strip())

            if endWeek < startWeek:
                endWeek = startWeek

            pageDictionary['sel_year'] = yearOfSeason
            pageDictionary['start_week'] = startWeek
            pageDictionary['end_week'] = endWeek

            # The page comes back here with "pulled" once a pull it drove has
            # finished, so reloading the results doesn't start the pull again.
            if 'pulled' in inputReq:
                if startWeek >= endWeek:
                    message = "Games loaded for Week " + str(startWeek) + " of " + str(yearOfSeason) + " season."
                else:
                    message = "Games loaded for Week " + str(startWeek) + " through Week " + str(endWeek) + " of " + str(yearOfSeason) + " season."
                pageDictionary['message'] = message
                pageDictionary['propMessage'] = propPullMessage(inputReq)
                return render (request, 'nfl/pullData.html', pageDictionary)

            # Every game is ten-odd ESPN requests, so even one week can run past
            # the host's web-worker time limit. The page drives the pull instead:
            # it asks gamePullWeek for each week's games, then calls gamePullStep
            # for each game in turn.
            pageDictionary['gamePull'] = {
                'season': yearOfSeason,
                'startWeek': startWeek,
                'endWeek': endWeek,
                'weeks': list(range(startWeek, endWeek + 1)),
                'delaySeconds': crudLogic.GAME_PULL_DELAY_SECONDS,
            }
            return render (request, 'nfl/pullData.html', pageDictionary)

        elif 'season' in request.GET and 'full' in request.GET:
            
            print("Hit full season endpoint")
            inputReq = request.GET
            yearOfSeason = inputReq['season'].strip()
            i = 1
            
            while i <= 18: 
                time.sleep(5)
                weekOfSeason = str(i)
            
                url = ('https://sports.core.api.espn.com/v2/sports/football/leagues/nfl/seasons/'+yearOfSeason+'/types/2/weeks/'+weekOfSeason+'/events')
                if(yearOfSeason >= 2021):
                    if(weekOfSeason >= 19):
                        playoffWeekOfSeason = weekOfSeason - 18
                        url = ('https://sports.core.api.espn.com/v2/sports/football/leagues/nfl/seasons/'+yearOfSeason+'/types/3/weeks/'+playoffWeekOfSeason+'/events')
                
                # elif(yearOfSeason >= 2010):
                #     if(weekOfSeason >= 18):
                #         playoffWeekOfSeason = weekOfSeason - 17
                #         url = ('https://sports.core.api.espn.com/v2/sports/football/leagues/nfl/seasons/'+yearOfSeason+'/types/3/weeks/'+playoffWeekOfSeason+'/events')
                
                
                response = requests.get(url)
                data = response.json()
                gameLinks = data['items']

                for link in gameLinks:
                    gameDataResponse = requests.get(link['$ref'])
                    gameData=gameDataResponse.json()
                    crudLogic.processGameData(gameData, i, yearOfSeason)
                            
                
                print("Week ", str(i), " loaded.")
                i += 1
            
            message = "Full " + str(yearOfSeason) + " season loaded."
            return render (request, 'nfl/pullData.html', {'weeks':weeksOnPage, 'years': yearsOnPage, 'teams': nflTeam.objects.all().order_by('abbreviation'), 'message': message})

        # elif 'reset' in request.GET:
        #     crudLogic.resetAllMatchAssociationsForClearing()
        #     return render (request, 'nfl/pullData.html')

        # elif 'resetPerf' in request.GET:
        #     resetMessage = crudLogic.resetAllPerformanceAssociationsForClearing()
        #     return render(request, 'nfl/pullData.html', {"message": resetMessage})
        
        # elif 'deleteDrives' in request.GET:
        #     deleteDrivesMessage = crudLogic.deleteDriveOfPlay()
        #     return render(request, 'nfl/pullData.html', {"message": deleteDrivesMessage})

        elif 'teamName' in request.GET:
            inputReq = request.GET
            rosterTeamAbbreviation = inputReq['teamName'].strip()

            if rosterTeamAbbreviation == 'ALL':
                teamsToPull = nflTeam.objects.all().order_by('abbreviation')
            else:
                teamsToPull = [nflTeam.objects.get(abbreviation = rosterTeamAbbreviation)]

            rosterPlayers = []
            for rosterTeam in teamsToPull:
                rosterPlayers.extend(crudLogic.pullTeamRosterFromApi(rosterTeam))

            pageDictionary['rosterTeamName'] = rosterTeamAbbreviation
            pageDictionary['rosterPlayers'] = rosterPlayers
            pageDictionary['rosterMessage'] = "Pulled " + str(len(rosterPlayers)) + " players from " + str(len(teamsToPull)) + " roster(s)."

            return render (request, 'nfl/pullData.html', pageDictionary)

        elif 'teams' in request.GET:    
            #return render (request, 'nfl/nflhome.html')
   
            name = request.GET
            url = 'https://site.api.espn.com/apis/site/v2/sports/football/nfl/teams'
            response = requests.get(url)
            data = response.json()
            #print(data, '\n')
            teams = data['sports'][0]['leagues'][0]['teams']
            teamNames = []
            print('                    ')
            #print(teams)
            for rec in teams:
                print(rec['team']['location'])
                print(rec['team']['name'])
                print(rec['team']['displayName'])
                print(rec['team']['abbreviation'])
                print(rec['team']['id'])
                team_data = nflTeam.objects.create(
                    geography= rec['team']['location'],
                    teamName= rec['team']['name'],
                    fullName= rec['team']['displayName'],
                    #division: models.CharField(max_length=10)
                    abbreviation= rec['team']['abbreviation'],
                    startYear= 2002,
                    espnId= rec['team']['id']
                )
                print(team_data)
                teamNames.append(team_data.fullName)
            
            pageDictionary['teamNames'] = teamNames


            return render (request, 'nfl/pullData.html', pageDictionary)
        else:
            return render (request, 'nfl/pullData.html', pageDictionary)
    else: 
        return HttpResponse('unsuccessful')

def performancePlayerOptions(request):
    # Feeds the Performances tab's player dropdown when season/team/position change.
    performanceTeam = nflTeam.objects.filter(abbreviation = request.GET.get('team', '').strip()).first()
    if performanceTeam == None:
        return JsonResponse({'players': []})

    playersForFilters = crudLogic.getPlayersForPerformanceFilters(
        request.GET.get('season', '').strip(),
        performanceTeam,
        request.GET.get('position', '1').strip(),
    )

    return JsonResponse({'players': [{'espnId': playerObj.espnId, 'name': playerObj.name} for playerObj in playersForFilters]})


def playersPageContext():
    """The bits of the Players page every tab needs, whichever tab produced the
    page: the dropdown contents behind each tab's form."""
    rankingStatsByPosition = {}
    for positionValue, statKeys in crudLogic.PLAYER_RANKING_STATS_BY_POSITION.items():
        rankingStatsByPosition[str(positionValue)] = [
            {'field': statKey, 'label': crudLogic.PERFORMANCE_STAT_LABELS[statKey]} for statKey in statKeys
        ]

    weeksOnPage = weeksOnPage_Helper()
    weeksOnPage.insert(0, ["100", "ALL"])

    return {
        'teams': nflTeam.objects.all().order_by('abbreviation'),
        'years': yearsOnPage_Helper(),
        'weeks': weeksOnPage,
        'rankingStatsByPosition': rankingStatsByPosition,
        'rankingPositions': crudLogic.PERFORMANCE_POSITIONS,
        'playerRankingWeekOptions': list(range(1, 19)),
        'injuryWeekOptions': list(range(1, 19)),
        'injuryCurrentWeek': crudLogic.currentInjuryReportWeek(),
    }


def renderPlayersPage(request, context):
    pageContext = playersPageContext()
    pageContext.update(context)
    return render(request, 'nfl/players.html', pageContext)


def getPlayers(request):
    nflTeams = nflTeam.objects.all().order_by('abbreviation')

    yearsOnPage = yearsOnPage_Helper()
   
    weeksOnPage = weeksOnPage_Helper()
    weeksOnPage.insert(0, ["100", "ALL"])

    pageDictionary = {}
    pageDictionary['weeks'] = weeksOnPage
    pageDictionary['years'] = yearsOnPage
    pageDictionary['teams'] = nflTeams

    if(request.method == 'GET'):
        if 'playerRankingStat' in request.GET:
            inputReq = request.GET
            rankingYear = inputReq.get('playerRankingSeason', str(yearsOnPage[0])).strip()
            rankingPosition = inputReq.get('playerRankingPosition', '1').strip()
            if rankingPosition not in [str(positionValue) for positionValue, positionName in crudLogic.PERFORMANCE_POSITIONS]:
                rankingPosition = '1'

            rankingStat = inputReq['playerRankingStat'].strip()
            if rankingStat not in crudLogic.PLAYER_RANKING_STATS_BY_POSITION[int(rankingPosition)]:
                rankingStat = crudLogic.PLAYER_RANKING_STATS_BY_POSITION[int(rankingPosition)][0]

            weekCount = crudLogic.regularSeasonWeekCount(rankingYear)
            rankingWeek = inputReq.get('playerRankingWeek', 'ALL').strip()
            if rankingWeek.upper() != 'ALL':
                rankingWeek = str(clampWeek(rankingWeek, weekCount))
            else:
                rankingWeek = 'ALL'

            rankingWeeks, rankingRows = crudLogic.getPlayerRankings(rankingYear, rankingPosition, rankingStat, rankingWeek)

            pageDictionary.update({
                'playerRankingActive': True, 'playerRankingSeason': rankingYear,
                'playerRankingPosition': rankingPosition, 'playerRankingStat': rankingStat,
                'playerRankingStatLabel': crudLogic.PERFORMANCE_STAT_LABELS[rankingStat],
                'playerRankingPositionName': dict(crudLogic.PERFORMANCE_POSITIONS)[int(rankingPosition)],
                'playerRankingWeek': rankingWeek, 'playerRankingWeekOptions': list(range(1, weekCount + 1)),
                'playerRankingWeeks': rankingWeeks, 'playerRankingRows': rankingRows,
            })
            return renderPlayersPage(request, pageDictionary)

        elif 'byTeamTeam' in request.GET:
            inputReq = request.GET
            byTeamYear = inputReq.get('byTeamSeason', str(yearsOnPage[0])).strip()
            byTeamAbbreviation = inputReq['byTeamTeam'].strip()
            byTeamStat = inputReq.get('byTeamStat', 'rushingYards').strip()
            if byTeamStat not in crudLogic.TEAM_WEEKLY_STATS:
                byTeamStat = 'rushingYards'

            byTeamSelected = nflTeam.objects.filter(abbreviation = byTeamAbbreviation).first()
            byTeamWeeks, byTeamRows, byTeamTotalRow = [], [], None
            if byTeamSelected != None:
                byTeamWeeks, byTeamRows, byTeamTotalRow = crudLogic.getTeamStatByWeek(byTeamSelected, byTeamYear, byTeamStat)

            return renderPlayersPage(request, {"teams": nflTeams, 'years': yearsOnPage, 'weeks': weeksOnPage,
                'byTeamActive': True, 'byTeamYear': byTeamYear, 'byTeamTeam': byTeamAbbreviation,
                'byTeamTeamName': byTeamSelected.teamName if byTeamSelected else byTeamAbbreviation,
                'byTeamStat': byTeamStat, 'byTeamStatLabel': crudLogic.PERFORMANCE_STAT_LABELS[byTeamStat],
                'byTeamWeeks': byTeamWeeks, 'byTeamRows': byTeamRows, 'byTeamTotalRow': byTeamTotalRow,
                'byTeamShowPosition': byTeamStat in ('receivingYards', 'receptions', 'receivingTds')})

        elif 'performancePlayer' in request.GET:
            inputReq = request.GET
            performanceYear = inputReq.get('performanceSeason', str(yearsOnPage[0])).strip()
            performanceTeamAbbreviation = inputReq.get('performanceTeam', '').strip()
            performancePosition = inputReq.get('performancePosition', '1').strip()
            performancePlayerEspnId = inputReq['performancePlayer'].strip()

            performanceTeam = nflTeam.objects.filter(abbreviation = performanceTeamAbbreviation).first()
            performancePlayer = player.objects.filter(espnId = performancePlayerEspnId).first()

            performanceRows = []
            performanceColumns = []
            if performancePlayer != None and performanceTeam != None:
                performanceRows = crudLogic.getPlayerPerformancesForSeason(performancePlayer, performanceTeam, performanceYear)
                for statKey in crudLogic.PERFORMANCE_STATS_BY_POSITION.get(int(performancePosition), []):
                    performanceColumns.append({'key': statKey, 'label': crudLogic.PERFORMANCE_STAT_LABELS[statKey]})

            # Line each row's stats up with the columns so the template just walks them.
            for performanceRow in performanceRows:
                orderedStats = []
                for performanceColumn in performanceColumns:
                    orderedStats.append({
                        'playerValue': performanceRow['playerStats'].get(performanceColumn['key'], 0),
                        'teamValue': performanceRow['teamStats'].get(performanceColumn['key']),
                    })
                performanceRow['orderedStats'] = orderedStats

            return renderPlayersPage(request, {"teams": nflTeams, 'years': yearsOnPage, 'weeks': weeksOnPage,
                'performanceActive': True, 'performanceRows': performanceRows, 'performanceColumns': performanceColumns,
                'performancePlayerName': performancePlayer.name if performancePlayer else "",
                'performancePlayerEspnId': performancePlayerEspnId, 'performanceYear': performanceYear,
                'performanceTeam': performanceTeamAbbreviation, 'performancePosition': performancePosition,
                'performancePositions': crudLogic.PERFORMANCE_POSITIONS,
                'performancePlaysStored': crudLogic.seasonHasStoredPlays(performanceTeam, performanceYear) if performanceTeam else False,
                'performancePlayerOptions': crudLogic.getPlayersForPerformanceFilters(performanceYear, performanceTeam, performancePosition) if performanceTeam else []})

        elif 'viewRosterTeam' in request.GET:
            inputReq = request.GET
            viewRosterTeamAbbreviation = inputReq['viewRosterTeam'].strip()
            viewRosterYear = inputReq.get('viewRosterSeason', str(yearsOnPage[0])).strip()
            viewRosterPullFresh = 'viewRosterPullFresh' in inputReq
            rosterPageDictionary = {"teams": nflTeams, 'years': yearsOnPage, 'weeks': weeksOnPage, 'viewRosterTeam': viewRosterTeamAbbreviation, 'viewRosterYear': viewRosterYear, 'viewRosterPullFresh': viewRosterPullFresh}

            # Every team is 32 ESPN requests, past the host's web-worker time
            # limit, so the page pulls them one at a time through rosterPullStep.
            if viewRosterTeamAbbreviation == 'ALL':
                if not viewRosterPullFresh:
                    rosterPageDictionary['responseMessage'] = "Pick a team, or tick \"Pull Fresh\" to refresh every team's roster from ESPN."
                    return renderPlayersPage(request, rosterPageDictionary)

                rosterPageDictionary['rosterPull'] = {
                    'teams': [team.abbreviation for team in nflTeams],
                    'delaySeconds': crudLogic.AVAILABILITY_REQUEST_DELAY_SECONDS,
                }
                return renderPlayersPage(request, rosterPageDictionary)

            selectedTeam = nflTeam.objects.get(abbreviation = viewRosterTeamAbbreviation)
            rosterPageDictionary['viewRosterTeamName'] = selectedTeam.teamName

            # Pull Fresh fetches the team's current roster from ESPN and moves
            # everyone on it to this team, rather than reading back week 1.
            if viewRosterPullFresh:
                viewRoster, movedPlayers = crudLogic.refreshTeamRosterFromApi(selectedTeam)
                rosterPageDictionary.update({'viewRoster': viewRoster, 'viewRosterSource': "current" if len(viewRoster) > 0 else "none", 'viewRosterMoves': movedPlayers})
                return renderPlayersPage(request, rosterPageDictionary)

            viewRoster, viewRosterSource = crudLogic.getStartOfSeasonRoster(selectedTeam, viewRosterYear)
            rosterPageDictionary.update({'viewRoster': viewRoster, 'viewRosterSource': viewRosterSource})
            return renderPlayersPage(request, rosterPageDictionary)

        elif 'injuryTeam' in request.GET:
            inputReq = request.GET
            injuryYear = inputReq.get('injurySeason', str(yearsOnPage[0])).strip()
            injuryWeek = str(clampWeek(inputReq.get('injuryWeek', '1').strip(), 18))
            injuryTeamAbbreviation = inputReq['injuryTeam'].strip()

            injuryTeam = nflTeam.objects.filter(abbreviation = injuryTeamAbbreviation).first()
            injuryReports = crudLogic.getInjuryReport(injuryTeam, injuryYear, injuryWeek) if injuryTeam else []

            return renderPlayersPage(request, {"teams": nflTeams, 'years': yearsOnPage, 'weeks': weeksOnPage,
                'injuryActive': True, 'injuryYear': injuryYear, 'injuryWeek': injuryWeek, 'injuryTeam': injuryTeamAbbreviation,
                'injuryTeamName': injuryTeam.teamName if injuryTeam else injuryTeamAbbreviation,
                'injuryReports': injuryReports})

        elif 'position' in request.GET:
            inputReq = request.GET
            selectedPosition = inputReq['position'].strip()
            positionYear = inputReq.get('positionSeason', str(yearsOnPage[0])).strip()

            playersLoaded, positionSource = crudLogic.getPlayersByPositionForSeason(selectedPosition, positionYear)
            positionName = dict(player.playerPositions).get(int(selectedPosition), "Players")

            return renderPlayersPage(request, {"teams": nflTeams, 'years': yearsOnPage, 'weeks': weeksOnPage, 'allPlayers': playersLoaded, 'positionSelected': selectedPosition, 'positionName': positionName, 'positionYear': positionYear, 'positionSource': positionSource})

        elif 'week' in request.GET:
            inputReq = request.GET
            yearOfSeason = inputReq['season'].strip()
            weekRaw = inputReq['week'].strip()
            teamParam = inputReq.get('team', '').strip()
            pullFresh = 'pullFresh' in inputReq

            # Unticked "Pull Fresh" means look at nothing but the database. No
            # ESPN request, no background job, whatever the team/week combination.
            if not pullFresh:
                storedAvailability = crudLogic.buildAvailabilityFromDatabase(yearOfSeason, weekRaw, teamParam)
                if len(storedAvailability['rows']) == 0:
                    responseMessage = "Nothing stored for that season, week and team yet. Tick \"Pull Fresh\" to pull it from ESPN."
                    return renderPlayersPage(request, {"teams": nflTeams, 'years': yearsOnPage, 'weeks': weeksOnPage, 'responseMessage': responseMessage, 'sel_Team': teamParam, 'sel_Year': yearOfSeason, 'sel_Week': weekRaw, 'pullFresh': pullFresh})

                return renderPlayersPage(request, {"teams": nflTeams, 'years': yearsOnPage, 'weeks': weeksOnPage, 'jobResult': storedAvailability, 'sel_Team': teamParam, 'sel_Year': yearOfSeason, 'sel_Week': weekRaw, 'pullFresh': pullFresh})

            # Heavy pulls (every team, or the whole season) are one ESPN request
            # per team-week, far past the host's web-worker time limit, and
            # PythonAnywhere won't run a background thread from a web app. So the
            # page drives them: it calls availabilityPullStep for each team-week
            # in turn, then reloads without Pull Fresh to show what was stored.
            # A single team + single week is fast, so it stays inline.
            if teamParam == 'ALL' or weekRaw == '100':
                availabilityPull = {
                    'season': yearOfSeason,
                    'week': weekRaw,
                    'team': teamParam,
                    'steps': crudLogic.availabilityPullSteps(yearOfSeason, weekRaw, teamParam),
                    'delaySeconds': crudLogic.AVAILABILITY_REQUEST_DELAY_SECONDS,
                }
                return renderPlayersPage(request, {"teams": nflTeams, 'years': yearsOnPage, 'weeks': weeksOnPage, 'availabilityPull': availabilityPull, 'sel_Team': teamParam, 'sel_Year': yearOfSeason, 'sel_Week': weekRaw, 'pullFresh': pullFresh})

            weekOfSeason = int(weekRaw)
            if 'team' in inputReq:
                selectedTeam = nflTeam.objects.get(abbreviation = teamParam)
                teamId = selectedTeam.espnId
                selectedMatchQuerySet = nflMatch.objects.filter(weekOfSeason = weekOfSeason, yearOfSeason = yearOfSeason, homeTeamEspnId = teamId)
                if(len(selectedMatchQuerySet) == 0):
                    selectedMatchQuerySet = nflMatch.objects.filter(weekOfSeason = weekOfSeason, yearOfSeason = yearOfSeason, awayTeamEspnId = teamId)
                    if(len(selectedMatchQuerySet) == 0):
                        responseMessage = "Week " + str(weekOfSeason) + " was the Bye week for " + selectedTeam.abbreviation
                        return renderPlayersPage(request, {"teams": nflTeams, 'years': yearsOnPage, 'weeks': weeksOnPage, 'responseMessage': responseMessage, 'sel_Team': teamParam, 'sel_Year': yearOfSeason, 'sel_Week': weekOfSeason, 'pullFresh': pullFresh})

                selectedMatch = selectedMatchQuerySet[0]
                matchId = selectedMatch.espnId

                gameRosterData = crudLogic.fetchGameRoster(matchId, teamId)
                if gameRosterData is None:
                    # ESPN publishes the game roster around kickoff, so an
                    # upcoming week has nothing to show yet.
                    responseMessage = "No player availability published yet for " + selectedTeam.abbreviation + " in week " + str(weekOfSeason) + " of " + str(yearOfSeason) + "."
                    return renderPlayersPage(request, {"teams": nflTeams, 'years': yearsOnPage, 'weeks': weeksOnPage, 'responseMessage': responseMessage, 'sel_Team': teamParam, 'sel_Year': yearOfSeason, 'sel_Week': weekOfSeason, 'pullFresh': pullFresh})

                athleteAvailability = crudLogic.processGameRosterForAvailability(gameRosterData, selectedTeam, yearOfSeason, weekOfSeason)

                return renderPlayersPage(request, {"teams": nflTeams, 'years': yearsOnPage, 'weeks': weeksOnPage, 'athleteAvail': athleteAvailability, 'sel_Team': teamParam, 'sel_Year': yearOfSeason, 'sel_Week': weekOfSeason, 'pullFresh': pullFresh})

    return renderPlayersPage(request, pageDictionary)

def rosterPullStep(request):
    # One team of an every-team roster refresh the players page is driving.
    team = nflTeam.objects.filter(abbreviation = request.GET.get('team', '').strip()).first()
    if team == None:
        return JsonResponse({"status": "error", "error": "Unknown team"})

    try:
        roster, movedPlayers = crudLogic.refreshTeamRosterFromApi(team)
    except Exception as e:
        traceback.print_exc()
        return JsonResponse({"status": "error", "error": str(e)})

    if len(roster) == 0:
        return JsonResponse({"status": "error", "error": "ESPN returned no roster."})
    return JsonResponse({"status": "ok", "playerCount": len(roster), "moved": movedPlayers})

def availabilityPullStep(request):
    # One team-week of a pull the players page is driving (see getPlayers).
    seasonYear = request.GET.get('season', '').strip()
    weekOfSeason = int(request.GET.get('week', '0'))
    team = nflTeam.objects.filter(abbreviation = request.GET.get('team', '').strip()).first()
    if team == None:
        return JsonResponse({"status": "error", "error": "Unknown team"})

    try:
        return JsonResponse(crudLogic.pullTeamWeekAvailability(seasonYear, weekOfSeason, team))
    except Exception as e:
        traceback.print_exc()
        return JsonResponse({"status": "error", "error": str(e)})

def gamePullWeek(request):
    # The games in one week of a game data pull the Pull Data page is driving.
    try:
        seasonYear = int(request.GET.get('season', '0'))
        weekOfSeason = int(request.GET.get('week', '0'))
        return JsonResponse({"status": "ok", "games": crudLogic.gameIdsForWeek(seasonYear, weekOfSeason)})
    except Exception as e:
        traceback.print_exc()
        return JsonResponse({"status": "error", "error": str(e)})

def gamePullStep(request):
    # One game of a game data pull the Pull Data page is driving (see getData).
    gameEspnId = request.GET.get('game', '').strip()
    if not gameEspnId.isdigit():
        return JsonResponse({"status": "error", "error": "Unknown game"})

    try:
        seasonYear = int(request.GET.get('season', '0'))
        weekOfSeason = int(request.GET.get('week', '0'))
        return JsonResponse(crudLogic.pullGameData(seasonYear, weekOfSeason, gameEspnId))
    except Exception as e:
        traceback.print_exc()
        return JsonResponse({"status": "error", "error": str(e)})

def propPullMessage(inputReq):
    # What the prop line step of a Pull Data run stored, from the counts the page
    # passes along when it reloads.
    try:
        gameCount, postedCount, lineCount = (int(inputReq[key]) for key in ('propGames', 'propPosted', 'propLines'))
    except (KeyError, ValueError):
        return None
    if gameCount == 0:
        return "No upcoming games in these weeks or the week after, so no prop lines to pull."
    message = ("Prop lines: " + str(lineCount) + " stored for " + str(postedCount) + " of " + str(gameCount)
               + " upcoming game" + ("" if gameCount == 1 else "s") + ".")
    if postedCount < gameCount:
        missingCount = gameCount - postedCount
        message += " " + str(missingCount) + (" has" if missingCount == 1 else " have") + " no props posted yet."
    return message

def propPullGames(request):
    # The upcoming games whose prop lines the Pull Data page pulls once its games are in.
    try:
        seasonYear = int(request.GET.get('season', '0'))
        weeks = [int(week) for week in request.GET.get('weeks', '').split(',') if week.strip()]
        if not weeks:
            return JsonResponse({"status": "error", "error": "No weeks given"})
        return JsonResponse({"status": "ok", "games": propLines.upcomingPropMatchIds(seasonYear, weeks)})
    except Exception as e:
        traceback.print_exc()
        return JsonResponse({"status": "error", "error": str(e)})

def propPullStep(request):
    # One game's prop lines, for the Pull Data page.
    gameEspnId = request.GET.get('game', '').strip()
    if not gameEspnId.isdigit():
        return JsonResponse({"status": "error", "error": "Unknown game"})

    try:
        return JsonResponse(propLines.pullMatchPropLines(int(gameEspnId)))
    except Exception as e:
        traceback.print_exc()
        return JsonResponse({"status": "error", "error": str(e)})

def getInjuryStatus(request):
    print("Hit this")
    if(request.method == 'GET'):
        activeTeams = nflTeam.objects.all()
        for team in activeTeams:
            crudLogic.getCurrentWeekAthletesStatus(team.espnId)
        crudLogic.pullInjuryReports()
        
        return JsonResponse({}, status="200")
    

def sortInjuries(injuries):
    # A quarterback who is out goes to the top of the list, since losing the
    # starter matters more than anything else on it. Then sort by status.
    return sorted(injuries, key= lambda x: (not (x.player.playerPosition == 1 and x.isOut()), x.playerStatus))

def loadModel(request, target):
    weeksOnPage = weeksOnPage_Helper()
    
    yearsOnPage = yearsOnPage_Helper()
    
    movingAvgLenOptions = []
    for ma in range(3,17):
        movingAvgLenOptions.append(ma)

    inputReq = request.GET
    reqTarget = target
    if request.method == 'GET':
       
        if 'season' in request.GET and 'week' in request.GET:  
            
            yearOfSeason = inputReq['season'].strip()
            weekOfSeason = inputReq['week'].strip()
            selectedModel = inputReq['model']
            selectedLen = int(inputReq['movingavg'])

            
            anyGamesCompleted = False

            gamesInWeek = list(nflMatch.objects.filter(yearOfSeason = yearOfSeason).filter(weekOfSeason = int(weekOfSeason)))

            modelResults = businessLogic.getModelResultsForMatches(gamesInWeek, selectedModel, selectedLen)
            if selectedModel == "v3":
                businessLogic.addV3RatingDetails(gamesInWeek, modelResults)

            # Where each game's book line has been, for the hover on Book Line / Book O/U.
            lineHistories = businessLogic.lineHistoryByMatch(gamesInWeek)

            for match, individualModelResult in zip(gamesInWeek, modelResults):
                individualModelResult.lineHistory = lineHistories.get(match.id)
                if match.completed:
                    anyGamesCompleted = True

                team1 = nflTeam.objects.get(espnId = match.homeTeamEspnId)
                team2 = nflTeam.objects.get(espnId = match.awayTeamEspnId)

                homeTeamInjuries = []
                awayTeamInjuries = []

                homeTeamInjuriesInclDuplicates = playerWeekStatus.objects.filter(weekOfSeason = weekOfSeason, yearOfSeason = yearOfSeason, team = team1).exclude(playerStatus = 1).order_by('player__espnId', 'reportDate')#.distinct('player__espnId')



                for playerInjury in homeTeamInjuriesInclDuplicates:
                    if len(homeTeamInjuries) == 0:
                        homeTeamInjuries.append(playerInjury)
                    else: 
                        thisPlayersInjury = list(filter(lambda x: x.player == playerInjury.player, homeTeamInjuries))

                        if len(list(thisPlayersInjury)) == 0:
                            homeTeamInjuries.append(playerInjury)
                        elif len(thisPlayersInjury) ==  1:
                            try:
                                if thisPlayersInjury[0].reportDate < playerInjury.reportDate:
                                    homeTeamInjuries.remove(thisPlayersInjury[0])
                                    homeTeamInjuries.append(playerInjury)
                            except: 
                                pass
                            
                
                awayTeamInjuriesInclDuplicates = playerWeekStatus.objects.filter(weekOfSeason = weekOfSeason, yearOfSeason = yearOfSeason, team = team2).exclude(playerStatus = 1).order_by('player__espnId', 'reportDate')#.distinct('player__espnId')

                
                for playerInjury in awayTeamInjuriesInclDuplicates:
                    if len(homeTeamInjuries) == 0:
                        awayTeamInjuries.append(playerInjury)
                    else: 
                        thisPlayersInjury = list(filter(lambda x: x.player == playerInjury.player, awayTeamInjuries))

                        if len(list(thisPlayersInjury)) == 0:
                            awayTeamInjuries.append(playerInjury)
                        elif len(thisPlayersInjury) ==  1:
                            if thisPlayersInjury[0].reportDate != None:
                                try:
                                    if thisPlayersInjury[0].reportDate < playerInjury.reportDate:
                                        awayTeamInjuries.remove(thisPlayersInjury[0])
                                        awayTeamInjuries.append(playerInjury)
                                except:
                                    pass

                individualModelResult.homeTeamInjuries = sortInjuries(homeTeamInjuries)
                individualModelResult.awayTeamInjuries = sortInjuries(awayTeamInjuries)


            overUnderCorrect = len(list(filter(lambda x: x.overUnderBetIsCorrect == 'True', modelResults)))
            overUnderWrong = len(list(filter(lambda x: x.overUnderBetIsCorrect == 'False', modelResults)))
            overUnderPush = len(list(filter(lambda x: x.overUnderBetIsCorrect == 'Push', modelResults)))
            overUnderRecord = str(overUnderCorrect) + " - " + str(overUnderWrong) + " - " + str(overUnderPush)

            lineBetCorrect = len(list(filter(lambda x: x.lineBetIsCorrect == "True", modelResults)))
            lineBetWrong = len(list(filter(lambda x: x.lineBetIsCorrect == "False", modelResults)))
            lineBetPush = len(list(filter(lambda x: x.lineBetIsCorrect == "Push", modelResults)))
            lineBetRecord = str(lineBetCorrect) + " - " + str(lineBetWrong) + " - " + str(lineBetPush)

            # Completed games whose actual total went over / under the book O/U
            gamesWithActualTotal = list(filter(lambda x: x.gameCompleted and not x.previousWeekNotFinished and x.bookProvidedTotal, modelResults))
            actualOverCount = len(list(filter(lambda x: x.actualTotal > x.bookProvidedTotal, gamesWithActualTotal)))
            actualUnderCount = len(list(filter(lambda x: x.actualTotal < x.bookProvidedTotal, gamesWithActualTotal)))

            modelResults = businessLogic.setBetRankings(modelResults, selectedModel)
            for m in modelResults:
                print(m.team1Name + " vs. " + m.team2Name + " Bet Rank Score: " + str(m.betRankScore))
            
            

            print(selectedModel)
            if(reqTarget == 'showModel'):
                return render(request, 'nfl/bettingModel.html', {"selectedModel": selectedModel, "modelResults": modelResults, "yearOfSeason": yearOfSeason, "weekOfSeason":weekOfSeason,'weeks':weeksOnPage, 'years': yearsOnPage, 'ma_Len': movingAvgLenOptions, 'sel_ma': selectedLen})
            else:
                return render(request, 'nfl/modelSummary.html', {"selectedModel": selectedModel, "modelResults": modelResults, "yearOfSeason": yearOfSeason, "weekOfSeason":weekOfSeason, 'weeks':weeksOnPage, 'years': yearsOnPage, 'ma_Len': movingAvgLenOptions, 'anyCompleted': anyGamesCompleted, 'ouRecord': overUnderRecord, \
                                                                 'lbRecord': lineBetRecord, 'actualOverCount': actualOverCount, 'actualUnderCount': actualUnderCount, 'sel_ma': selectedLen, 'int_sel_week': int(weekOfSeason)})
        else: 
            if(reqTarget == 'showModel'):
                return render(request, 'nfl/bettingModel.html', {'weeks':weeksOnPage, 'years': yearsOnPage, 'ma_Len': movingAvgLenOptions})
            else:
                return render(request, 'nfl/modelSummary.html', {'weeks':weeksOnPage, 'years': yearsOnPage, 'ma_Len': movingAvgLenOptions})
    else:
        if(reqTarget == 'model'):
            return render(request, 'nfl/bettingModel.html', {'weeks':weeksOnPage, 'years': yearsOnPage, 'ma_Len': movingAvgLenOptions})
        else:
            return render(request, 'nfl/modelSummary.html', {'weeks':weeksOnPage, 'years': yearsOnPage, 'ma_Len': movingAvgLenOptions})

def setStartingQuarterback(request):
    """Remember the quarterback picked on a model page as a team's starter for an
    upcoming game (or, with no player, go back to the model's guess), then show
    that week again."""
    if request.method != 'POST':
        return redirect('/loadModelSummary/')
    try:
        yearOfSeason = int(request.POST['season'])
        weekOfSeason = int(request.POST['week'])
        teamEspnId = int(request.POST['team'])
        playerId = int(request.POST['player']) if request.POST.get('player') else None
        bettingModelV3.chooseStartingQuarterback(teamEspnId, yearOfSeason, weekOfSeason, playerId)
    except (KeyError, ValueError, nflTeam.DoesNotExist, player.DoesNotExist):
        return HttpResponseBadRequest("That team, week or quarterback could not be found.")

    page = '/loadModel/' if request.POST.get('returnTo') == 'breakdown' else '/loadModelSummary/'
    return redirect(page + '?' + urlencode({'season': yearOfSeason, 'week': weekOfSeason, 'model': "v3", 'movingavg': 5}))

def loadModelYear(request):
    yearsOnPage = yearsOnPage_Helper()   

    numResultsSelect = []
    numResultsSelect.append(20)
    for nr in range(2, 11):
        numResultsSelect.append(nr)
    
    

    topNumResults = 20

    modelsOnPage = []
    modelsOnPage.append(['v1', 'V1.0 (Avg Yds/Yds per Pt)'])
    modelsOnPage.append(['v1.5', 'V1.5 (V1 with Moving Avg.)'])
    modelsOnPage.append(['v3', 'V3.0 (Opponent-Adjusted Ratings)'])
    #modelsOnPage.append(['v2','V2.0 (Drives vs Drive Result)'])
    
    movingAvgLenOptions = []
    for ma in range(3,17):
        movingAvgLenOptions.append(ma)

    inputReq = request.GET

    if request.method == 'GET':
       
        if 'season' in request.GET and 'model' in request.GET: 
            selectedModel = inputReq['model']
            yearOfSeason = inputReq['season'].strip()
            selectedLen = int(inputReq['movingavg'])


            topNumResults = int(inputReq['topNumResults'].strip())
            # calculcatingCurrentSeason = businessLogic.checkIfCurrentSeason(yearOfSeason)

            seasonResults = []

            weeksInSeason = 18 if int(yearOfSeason) >= 2021 else 17

            totalOverUnderWins = 0
            totalOverUnderLosses = 0
            totalOverUnderPushes = 0
            totalLineBetWins = 0
            totalLineBetLosses = 0
            totalLineBetPushes = 0

            # if calculcatingCurrentSeason:
            #     for wk in range (2, weeksInSeason+1):
            #         url = ('https://sports.core.api.espn.com/v2/sports/football/leagues/nfl/seasons/'+yearOfSeason+'/types/2/weeks/'+str(wk)+'/events')
            #         response = requests.get(url)
            #         data = response.json()
            #         gameLinks = data['items']
            #         modelWeekResults = []
            #         for link in gameLinks:
                        
            #             gameDataResponse = requests.get(link['$ref'])
            #             gameData = gameDataResponse.json()
            #             completed = (gameData['competitions'][0]['boxscoreSource']['state'] == "full" and gameData['competitions'][0]['liveAvailable'] == False )

            #             if selectedModel == "v1":
            #                 individualModelResult = businessLogic.generateBettingModelV1(gameData, wk, yearOfSeason)

            #                 gameEspnId = gameData['id']
            #                 match = nflMatch.objects.get(espnId = gameEspnId)

            #                 if(completed):
            #                     team1 = nflTeam.objects.get(espnId = match.homeTeamEspnId)
            #                     team2 = nflTeam.objects.get(espnId = match.awayTeamEspnId)

            #                     #print("Game ID: ", gameEspnId)
            #                     if match.awayTeamPoints != None:     
            #                         individualModelResult.team1ActualYards = match.homeTeamTotalYards
            #                         individualModelResult.team2ActualYards = match.awayTeamTotalYards
            #                         individualModelResult.team1ActualPoints = match.homeTeamPoints
            #                         individualModelResult.team2ActualPoints = match.awayTeamPoints
            #                         individualModelResult.actualSpread = match.awayTeamPoints - match.homeTeamPoints
            #                         individualModelResult.actualTotal = match.homeTeamPoints + match.awayTeamPoints
            #                         individualModelResult.gameCompleted = True
                            
            #                     if match.overUnderLine != 0 and match.overUnderLine != None:
            #                         individualModelResult = businessLogic.checkModelBets(match.overUnderLine, match.matchLineHomeTeam, individualModelResult, team1.abbreviation, team2.abbreviation)
                            

            #             elif(selectedModel == "v2"):
            #                 individualModelResult = businessLogic.generateBettingModelV2(gameData, wk, yearOfSeason)

            #                 gameEspnId = gameData['id']
            #                 match = nflMatch.objects.get(espnId = gameEspnId)
                            

            #                 if(completed):
            #                     team1 = nflTeam.objects.get(espnId = match.homeTeamEspnId)
            #                     team2 = nflTeam.objects.get(espnId = match.awayTeamEspnId)
            #                     #team1_performance = teamMatchPerformance.objects.get(matchEspnId = gameEspnId, teamEspnId = match.homeTeamEspnId)
            #                     #team2_performance = teamMatchPerformance.objects.get(matchEspnId = gameEspnId, teamEspnId = match.awayTeamEspnId)    
            #                     team1_drives = driveOfPlay.objects.filter(nflMatch = match, teamOnOffense = team1)
            #                     team2_drives = driveOfPlay.objects.filter(nflMatch = match, teamOnOffense = team2)

            #                     if match.awayTeamPoints != None:     
            #                         individualModelResult.team1ActualYards = match.homeTeamTotalYards
            #                         individualModelResult.team1ActualPoints = match.homeTeamPoints
            #                         individualModelResult.actual_t1_OffenseDrives = len(team1_drives)
            #                         individualModelResult.actual_t1_DrivesRedZone = len(team1_drives.filter(reachedRedZone = True))
            #                         individualModelResult.actual_t1_RedZoneConv = len(team1_drives.filter(driveResult = 1))
                                    
                                    
            #                         individualModelResult.team2ActualYards = match.awayTeamTotalYards
            #                         individualModelResult.team2ActualPoints = match.awayTeamPoints
            #                         individualModelResult.actual_t2_OffenseDrives = len(team2_drives)
            #                         individualModelResult.actual_t2_DrivesRedZone = len(team2_drives.filter(reachedRedZone = True))
            #                         individualModelResult.actual_t2_RedZoneConv = len(team2_drives.filter(driveResult = 1))
                                    
                                    
            #                         individualModelResult.actualSpread = match.awayTeamPoints - match.homeTeamPoints
            #                         individualModelResult.actualTotal = match.homeTeamPoints + match.awayTeamPoints
            #                         individualModelResult.gameCompleted = True

            #                     if match.overUnderLine != 0 and match.overUnderLine != None:      
            #                         individualModelResult = businessLogic.checkModelBets(match.overUnderLine, match.matchLineHomeTeam, individualModelResult, team1.abbreviation, team2.abbreviation)
                            
            #             modelWeekResults.append(individualModelResult)

            #         overUnderCorrect = len(list(filter(lambda x: x.overUnderBetIsCorrect == 'True', modelWeekResults)))
            #         overUnderWrong = len(list(filter(lambda x: x.overUnderBetIsCorrect == 'False', modelWeekResults)))
            #         overUnderPush = len(list(filter(lambda x: x.overUnderBetIsCorrect == 'Push', modelWeekResults)))
            #         overUnderRecord = str(overUnderCorrect) + " - " + str(overUnderWrong) + " - " + str(overUnderPush)

            #         lineBetCorrect = len(list(filter(lambda x: x.lineBetIsCorrect == "True", modelWeekResults)))
            #         lineBetWrong = len(list(filter(lambda x: x.lineBetIsCorrect == "False", modelWeekResults)))
            #         lineBetPush = len(list(filter(lambda x: x.lineBetIsCorrect == "Push", modelWeekResults)))
            #         lineBetRecord = str(lineBetCorrect) + " - " + str(lineBetWrong) + " - " + str(lineBetPush)

            #         totalOverUnderWins += overUnderCorrect
            #         totalOverUnderLosses += overUnderWrong

            #         totalLineBetWins += lineBetCorrect
            #         totalLineBetLosses += lineBetWrong

            #         seasonResults.append([wk, overUnderRecord, lineBetRecord, modelWeekResults])
            
            # else:
            seasonMatches = list(nflMatch.objects.filter(yearOfSeason = yearOfSeason, weekOfSeason__gte = 2, weekOfSeason__lte = weeksInSeason))
            unfinishedWeeks = set(match.weekOfSeason for match in seasonMatches if not match.completed)
            finishedMatches = [match for match in seasonMatches if match.weekOfSeason not in unfinishedWeeks]
            finishedResults = businessLogic.getModelResultsForMatches(finishedMatches, selectedModel, selectedLen)

            for wk in range (2, weeksInSeason+1):
                if wk not in unfinishedWeeks:
                    modelWeekResults = [modelResult for match, modelResult in zip(finishedMatches, finishedResults) if match.weekOfSeason == wk]
                    modelWeekResults = businessLogic.setBetRankings(modelWeekResults, selectedModel)

                    topModelWeekResults = []
                    if topNumResults == 20:
                        for modelRslt in modelWeekResults:
                            topModelWeekResults.append(modelRslt)
                    else:
                        for i in range(0, topNumResults):
                            topModelWeekResults.append(modelWeekResults[i])

                    overUnderCorrect = len(list(filter(lambda x: x.overUnderBetIsCorrect == 'True', topModelWeekResults)))
                    overUnderWrong = len(list(filter(lambda x: x.overUnderBetIsCorrect == 'False', topModelWeekResults)))
                    overUnderPush = len(list(filter(lambda x: x.overUnderBetIsCorrect == 'Push', topModelWeekResults)))
                    overUnderRecord = str(overUnderCorrect) + " - " + str(overUnderWrong) + " - " + str(overUnderPush)

                    lineBetCorrect = len(list(filter(lambda x: x.lineBetIsCorrect == "True", topModelWeekResults)))
                    lineBetWrong = len(list(filter(lambda x: x.lineBetIsCorrect == "False", topModelWeekResults)))
                    lineBetPush = len(list(filter(lambda x: x.lineBetIsCorrect == "Push", topModelWeekResults)))
                    lineBetRecord = str(lineBetCorrect) + " - " + str(lineBetWrong) + " - " + str(lineBetPush)
                    

                    totalOverUnderWins += overUnderCorrect
                    totalOverUnderLosses += overUnderWrong
                    totalOverUnderPushes += overUnderPush

                    totalLineBetWins += lineBetCorrect
                    totalLineBetLosses += lineBetWrong
                    totalLineBetPushes += lineBetPush

                    seasonResults.append([wk, overUnderRecord, lineBetRecord, topModelWeekResults])

            totalOverUnderRecord = str(totalOverUnderWins) + " - " + str(totalOverUnderLosses) + " - " + str(totalOverUnderPushes)
            totalLineBetRecord = str(totalLineBetWins) + " - " + str(totalLineBetLosses) + " - " + str(totalLineBetPushes)


            return render(request, 'nfl/yearlySummary.html', {'models': modelsOnPage, 'years': yearsOnPage, 'selectedModel': selectedModel, 'seasonResults':seasonResults, 'ouRecord': totalOverUnderRecord, 'lineBetRecord': totalLineBetRecord, 'yearOfSeason':yearOfSeason, 'nrSelect': numResultsSelect, 'topNumResults': topNumResults, 'ma_Len':movingAvgLenOptions, 'sel_ma':selectedLen})
        else: 
            return render(request, 'nfl/yearlySummary.html', {'models': modelsOnPage, 'years': yearsOnPage, 'nrSelect': numResultsSelect, 'topNumResults': topNumResults, 'ma_Len':movingAvgLenOptions})
    else:
        return render(request, 'nfl/yearlySummary.html', {'models': modelsOnPage, 'years': yearsOnPage, 'nrSelect': numResultsSelect, 'topNumResults': topNumResults, 'ma_Len':movingAvgLenOptions})

# Ordered groupings for the Team Stats page. Each entry is
# (groupName, [(subGroupName or None, [fieldName, ...]), ...]).
# Field names must match attributes on teamMatchPerformance. Any stat field
# not listed here (and not in TEAM_STAT_METADATA_FIELDS) is appended to
# Miscellaneous by buildTeamStatGroups so nothing silently disappears.
TEAM_STAT_GROUPS = [
    ("Team / Overall", [
        (None, [
            "totalPointsScored", "totalPointsAllowed", "totalTouchdownsScored",
            "totalPenalties", "totalPenaltyYards",
        ]),
    ]),
    ("Offense", [
        ("Overall", [
            "totalYardsGained", "totalExplosivePlays", "totalGiveaways",
            "totalOffensePenalties", "totalOffensePenaltyYards",
        ]),
        ("Passing", [
            "passCompletions", "passingAttempts", "totalPassingYards",
            "passPlaysTwentyFivePlus", "qbHitsTaken", "sacksTaken", "sackYardsLost",
            "twoPtPassConversions", "twoPtPassAttempts", "interceptionsOnOffense",
            "passingFumbles", "passingFumblesLost",
        ]),
        ("Rushing", [
            "rushingAttempts", "rushingYards", "rushingPlaysTenPlus", "stuffsTaken",
            "stuffYardsLost", "twoPtRushConversions", "twoPtRushAttempts",
            "rushingFumbles", "rushingFumblesLost",
        ]),
        ("Receiving", [
            "totalReceivingYards", "receivingYardsAfterCatch",
        ]),
        ("Red Zone", [
            "redZoneAttempts", "redZoneTDConversions", "redZoneFumbles",
            "redZoneFumblesLost", "redZoneInterceptions",
        ]),
        ("Downs & Drives", [
            "firstDowns", "firstDownsRushing", "firstDownsPassing", "firstDownsByPenalty",
            "thirdDownAttempts", "thirdDownConvs", "fourthDownAttempts", "fourthDownConvs",
            "drivePinnedInsideTen", "drivePinnedInsideFive",
            "rushPctFirstDown", "passPctFirstDown", "completionPctFirstDown",
            "rushPctSecondDown", "passPctSecondDown", "completionPctSecondDown",
            "rushPctThirdDown", "passPctThirdDown", "completionPctThirdDown",
        ]),
        ("Scoring", [
            "passingTouchdowns", "rushingTouchdowns", "totalTwoPointConvs",
            "fieldGoalAttempts", "fieldGoalsMade", "extraPointAttempts", "extraPointsMade",
        ]),
    ]),
    ("Defense", [
        (None, [
            "totalPointsAllowedByDefense", "totalYardsAllowedByDefense",
            "totalPassYardsAllowed", "totalRushYardsAllowed",
            "totalTakeaways", "defenseInterceptions", "defenseInterceptionYards",
            "defenseInterceptionTouchdowns", "defenseForcedFumbles",
            "defenseFumblesRecovered", "defenseFumbleTouchdowns",
            "defenseSacks", "sackYardsGained", "qbHits", "defenseStuffs",
            "passesBattedDown", "defensiveTouchdownsScored", "safetiesScored",
            "totalDefensePenalties", "totalDefensePenaltyYards", "firstDownsByPenaltyGiven",
        ]),
    ]),
    ("Special Teams", [
        ("Punting", [
            "totalPunts", "opponentPinnedInsideTen", "opponentPinnedInsideFive",
        ]),
        ("Blocks & Returns", [
            "blockedFieldGoals", "blockedFieldGoalTouchdowns",
            "blockedPunts", "blockedPuntTouchdowns",
        ]),
        ("Penalties", [
            "specialTeamsPenalties", "specialTeamsPenaltyYards",
        ]),
    ]),
    ("Miscellaneous", [
        (None, [
            "twoPtReturns", "onePtSafetiesMade",
        ]),
    ]),
]

# Fields that are metadata rather than stats: excluded from the stat groups.
# weekOfSeason is surfaced separately as a metadata row in the template.
TEAM_STAT_METADATA_FIELDS = {
    'id', 'matchEspnId', 'nflMatch', 'team', 'teamEspnId', 'opponent',
    'yearOfSeason', 'atHome', 'weekOfSeason',
}


def buildTeamStatGroups():
    """Return the Team Stats groupings as template-friendly dicts, each field carrying
    its display label, appending any teamMatchPerformance stat field not explicitly
    placed in a group to Miscellaneous so newly added fields are never silently dropped."""
    groups = []
    covered = set()
    for groupName, subGroups in TEAM_STAT_GROUPS:
        builtSubs = []
        for subName, fields in subGroups:
            builtSubs.append({"name": subName, "fields": [{"field": statField, "label": teamStatLabel(statField)} for statField in fields]})
            covered.update(fields)
        groups.append({"name": groupName, "subGroups": builtSubs})

    uncovered = []
    for f in teamMatchPerformance._meta.get_fields():
        if f.name in TEAM_STAT_METADATA_FIELDS or f.name in covered:
            continue
        uncovered.append(f.name)

    if uncovered:
        miscGroup = next((g for g in groups if g["name"] == "Miscellaneous"), None)
        if miscGroup is None:
            miscGroup = {"name": "Miscellaneous", "subGroups": []}
            groups.append(miscGroup)
        miscGroup["subGroups"].append({"name": "Uncategorized", "fields": [{"field": statField, "label": teamStatLabel(statField)} for statField in uncovered]})

    return groups


def clampWeek(weekValue, weekCount):
    try:
        weekNumber = int(str(weekValue).strip())
    except ValueError:
        return 1
    return max(1, min(weekCount, weekNumber))


# Wording fixes applied after a field name is split into words, so the table and
# the Rankings dropdown read like football rather than like code.
TEAM_STAT_LABEL_REPLACEMENTS = [
    ("Qb ", "QB "),
    ("Pct", "%"),
    ("Twenty Five Plus", "25+"),
    ("Ten Plus", "10+"),
    ("Inside Ten", "Inside 10"),
    ("Inside Five", "Inside 5"),
    ("Convs", "Conversions"),
    ("Two Pt", "2-Pt"),
    ("One Pt", "1-Pt"),
    ("Two Point", "2-Point"),
]


def teamStatLabel(statField):
    """"totalPointsScored" -> "Total Points Scored", for the stat dropdowns."""
    spaced = re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", " ", statField)
    spaced = spaced[0].upper() + spaced[1:]
    for wordy, readable in TEAM_STAT_LABEL_REPLACEMENTS:
        spaced = spaced.replace(wordy, readable)
    return spaced


def teamStatOptionGroups():
    """The Rankings stat dropdown, grouped the same way the Full Stats table is."""
    optionGroups = []
    for group in buildTeamStatGroups():
        for subGroup in group["subGroups"]:
            groupLabel = group["name"] if subGroup["name"] == None else group["name"] + " - " + subGroup["name"]
            optionGroups.append({
                "label": groupLabel,
                "options": subGroup["fields"],
            })
    return optionGroups


def fullTeamStats(request):

    yearsOnPage = yearsOnPage_Helper()

    inputReq = request.GET

    statOptionGroups = teamStatOptionGroups()
    rankableStatFields = set()
    for optionGroup in statOptionGroups:
        for statOption in optionGroup["options"]:
            rankableStatFields.add(statOption["field"])

    if(request.method == 'GET'):
        if 'rankingStat' in inputReq:
            rankingYear = inputReq.get('rankingSeason', str(yearsOnPage[0])).strip()
            rankingStat = inputReq['rankingStat'].strip()
            if rankingStat not in rankableStatFields:
                rankingStat = "totalPointsScored"

            weekCount = crudLogic.regularSeasonWeekCount(rankingYear)
            rankingRange = inputReq.get('rankingRange', 'full').strip()
            if rankingRange == 'period':
                rankingStartWeek = clampWeek(inputReq.get('rankingStartWeek', 1), weekCount)
                rankingEndWeek = clampWeek(inputReq.get('rankingEndWeek', weekCount), weekCount)
                if rankingEndWeek < rankingStartWeek:
                    rankingStartWeek, rankingEndWeek = rankingEndWeek, rankingStartWeek
            else:
                rankingRange = 'full'
                rankingStartWeek, rankingEndWeek = 1, weekCount

            rankingWeeks, rankingRows, rankingLowerIsBetter, rankingAveraged = crudLogic.getTeamRankings(
                rankingYear, rankingStat, rankingStartWeek, rankingEndWeek)

            return render(request, 'nfl/teamDetailedStats.html', {
                "teams": nflTeam.objects.all().order_by('abbreviation'), 'years': yearsOnPage,
                'statOptionGroups': statOptionGroups, 'rankingActive': True,
                'rankingSeason': rankingYear, 'rankingStat': rankingStat,
                'rankingStatLabel': teamStatLabel(rankingStat), 'rankingRange': rankingRange,
                'rankingStartWeek': rankingStartWeek, 'rankingEndWeek': rankingEndWeek,
                'rankingWeekOptions': list(range(1, weekCount + 1)),
                'rankingWeeks': rankingWeeks, 'rankingRows': rankingRows,
                'rankingLowerIsBetter': rankingLowerIsBetter, 'rankingAveraged': rankingAveraged})

        elif 'teamName' in inputReq:
            
            yearOfSeason = inputReq['season']

            selectedTeam = nflTeam.objects.get(abbreviation = inputReq['teamName'])

            selectedTeamEspnId = selectedTeam.espnId
            print("Team EspnId: " + str(selectedTeamEspnId))

            teamHomeGames = nflMatch.objects.filter(homeTeam = selectedTeam).filter(yearOfSeason = yearOfSeason).filter(completed = True)
            teamAwayGames = nflMatch.objects.filter(awayTeam = selectedTeam).filter(yearOfSeason = yearOfSeason).filter(completed = True)

            allTeamGames = nflMatch.objects.filter(homeTeam = selectedTeam).filter(yearOfSeason = yearOfSeason).filter(completed = True) | nflMatch.objects.filter(awayTeam = selectedTeam).filter(yearOfSeason = yearOfSeason).filter(completed = True)

            allTeamGames = allTeamGames.order_by('datePlayed')

            listOfPerformances = []

            # print (str(len(allTeamGames)))
            
            for game in allTeamGames:
                try:
                    performance = teamMatchPerformance.objects.get(matchEspnId = game.espnId, teamEspnId = selectedTeamEspnId)
                    
                    
                    listOfPerformances.append(performance)
                except Exception as e:
                    print(e)

            statGroups = buildTeamStatGroups()

            return render(request, 'nfl/teamDetailedStats.html', {"teams": nflTeam.objects.all().order_by('abbreviation'), "season": yearOfSeason, "teamName": inputReq['teamName'], "selectedTeam": selectedTeam, "teamEspnId": selectedTeamEspnId, "teamPerf": listOfPerformances, "statGroups": statGroups, "colSpan": len(listOfPerformances) + 1, 'years': yearsOnPage, 'statOptionGroups': statOptionGroups, 'rankingWeekOptions': list(range(1, 19)), 'rankingStartWeek': 1, 'rankingEndWeek': 18})

            
        else:
            return render(request, 'nfl/teamDetailedStats.html', {"teams": nflTeam.objects.all().order_by('abbreviation'), 'years': yearsOnPage, 'statOptionGroups': statOptionGroups, 'rankingWeekOptions': list(range(1, 19)), 'rankingStartWeek': 1, 'rankingEndWeek': 18})
    else:
        return render(request, 'nfl/teamDetailedStats.html', {"teams": nflTeam.objects.all().order_by('abbreviation'), 'years': yearsOnPage, 'statOptionGroups': statOptionGroups, 'rankingWeekOptions': list(range(1, 19)), 'rankingStartWeek': 1, 'rankingEndWeek': 18})

def teamCharts(request):
    # Teams -> Charts: a radial chart of the chosen stat for each game in the
    # chosen weeks, either the team's own or what its defense allowed.
    yearsOnPage = yearsOnPage_Helper()
    weeksOnPage = weeksOnPage_Helper()
    weekLabels = {wk: f"Week {wk}" if wk <= 18 else label for wk, label in weeksOnPage}
    inputReq = request.GET
    pageDictionary = {
        'teams': nflTeam.objects.all().order_by('abbreviation'),
        'years': yearsOnPage, 'weeks': weeksOnPage,
        'selectedYear': str(yearsOnPage[0]), 'startWeek': 1, 'endWeek': 18, 'chartView': 'gained',
        'chartStats': [(statKey, chartStat["label"]) for statKey, chartStat in crudLogic.TEAM_CHART_STATS.items()], 'chartStat': 'receivingYards',
    }
    if 'teamName' not in inputReq:
        return render(request, 'nfl/teamCharts.html', pageDictionary)

    selectedYear = inputReq.get('season', '').strip()
    if selectedYear not in [str(yr) for yr in yearsOnPage]:
        selectedYear = str(yearsOnPage[0])
    startWeek = clampWeek(inputReq.get('startWeek', 1), len(weeksOnPage))
    endWeek = clampWeek(inputReq.get('endWeek', 18), len(weeksOnPage))
    if endWeek < startWeek:
        startWeek, endWeek = endWeek, startWeek
    chartView = 'allowed' if inputReq.get('chartView') == 'allowed' else 'gained'
    chartStat = inputReq.get('chartStat')
    if chartStat not in crudLogic.TEAM_CHART_STATS:
        chartStat = 'receivingYards'
    statDetails = crudLogic.TEAM_CHART_STATS[chartStat]
    selectedTeam = nflTeam.objects.filter(abbreviation = inputReq['teamName'].strip()).first()
    pageDictionary.update({
        'chartStat': chartStat, 'statLabel': statDetails["label"], 'statUnit': statDetails["unit"][1],
        'rushingChart': statDetails["roles"] == crudLogic.TEAM_CHART_RUSHING_ROLES,
        'chartSettings': {'label': statDetails["label"].lower(), 'unit': statDetails["unit"], 'roleCount': len(statDetails["roles"])},
        'chartsActive': True, 'selectedYear': selectedYear, 'selectedTeam': selectedTeam,
        'startWeek': startWeek, 'endWeek': endWeek, 'chartView': chartView,
        'periodLabel': weekLabels[startWeek] if startWeek == endWeek else f"{weekLabels[startWeek]} to {weekLabels[endWeek]}",
    })
    if selectedTeam != None:
        charts = crudLogic.getTeamStatCharts(selectedTeam, selectedYear, chartStat, startWeek, endWeek, allowed = chartView == 'allowed')
        for chart in charts:
            chart['title'] = weekLabels[chart['week']] + " " + chart['opponent']
        pageDictionary['charts'] = charts
        pageDictionary['depthChartGames'] = sum(chart['hasDepthChart'] for chart in charts)
        pageDictionary['yardageWeeks'] = ", ".join(weekLabels[chart['week']] for chart in charts if not chart['hasDepthChart'])
        pageDictionary['periodTotal'] = sum(chart['total'] for chart in charts)
        pageDictionary['periodAverage'] = pageDictionary['periodTotal'] / len(charts) if charts else None
    return render(request, 'nfl/teamCharts.html', pageDictionary)

def viewIndividualStat(request):
    pass

def testPage(request):
    inputReq = request.GET

    if(request.method == 'GET'):
        if 'week' in inputReq:
            yearOfSeason = inputReq['season']
            wkOfSeason = inputReq['week']

            selectedGames = nflMatch.objects.filter(yearOfSeason = yearOfSeason).order_by('weekOfSeason')

            return render(request, 'nfl/testPage.html', {"games": selectedGames})
        else:
            return render(request, 'nfl/testPage.html')

def playerSignificance(request):
    if(request.method == 'GET'):
      
        playerId = request.GET.get('playerId')
        playerStar = request.GET.get('isStar')
        playerContrib = request.GET.get('bigImpact')
        playerStarter = request.GET.get('starter')

        playerObj = player.objects.get(espnId = int(playerId))
        playerObj.starPlayer = True if playerStar == 'true' else False
        playerObj.currentlyHavingBigImpact = True if playerContrib == 'true' else False
        playerObj.isStarter = True if playerStarter == 'true' else False
        playerObj.save()

        return JsonResponse({}, status="200")



# CLAUDE CODE
def getPlays(request):
    nflTeams = nflTeam.objects.all().order_by('abbreviation')
    yearsOnPage = yearsOnPage_Helper()
    weeksOnPage = weeksOnPage_Helper()
    weeksOnPage.insert(0, ["100", "ALL"])

    pageDictionary = {}
    pageDictionary['weeks'] = weeksOnPage
    pageDictionary['years'] = yearsOnPage
    pageDictionary['teams'] = nflTeams
    pageDictionary['filterWeeks'] = weeksOnPage_Helper()
    pageDictionary['filterTypes'] = playFilterTypeOptions()
    pageDictionary['filterFieldPositions'] = playFilterFieldPositions
    pageDictionary['filterYardOptions'] = playFilterYards
    pageDictionary['filterDirections'] = playFilterDirectionOptions()
    
    if request.method == 'GET':
        if 'filterSeason' in request.GET:
            pageDictionary.update(getFilteredPlays(request.GET, nflTeams))
            return render(request, 'nfl/plays.html', pageDictionary)
        elif 'week' in request.GET and 'teamName' in request.GET:
            inputReq = request.GET
            yearOfSeason = inputReq['season'].strip()
            weekOfSeason = int(inputReq['week'].strip())
            selectedTeamAbbr = inputReq['teamName'].strip()
            
            pageDictionary['selectedYear'] = yearOfSeason
            pageDictionary['selectedWeek'] = weekOfSeason

            resultArray = []

            # Filter matches based on team selection
            if selectedTeamAbbr == "ALL":
                teamsToProcess = nflTeam.objects.all()
            else:
                teamsToProcess = [nflTeam.objects.get(abbreviation=selectedTeamAbbr)]
                # The team dropdown reads the selected team's abbreviation off the object.
                pageDictionary['selectedTeam'] = teamsToProcess[0]
            
            weeksToProcess = range(1, 19, 1) if weekOfSeason == 100 else [weekOfSeason]

            for s_week in weeksToProcess:
                print(f"Processing Week {s_week} - {len(teamsToProcess)} teams")
                
                teamsAlreadyProcessed = []

                for s_team in teamsToProcess:
                    if s_team.espnId in teamsAlreadyProcessed:
                        continue   
                    
                    teamId = s_team.espnId
                
                    # Get matches where the selected team is either home or away
                    matches = nflMatch.objects.filter(
                        yearOfSeason=yearOfSeason,
                        weekOfSeason=s_week
                    ).filter(
                        models.Q(homeTeamEspnId=teamId) | models.Q(awayTeamEspnId=teamId)
                    )
                    
                    for s_match in matches:
                        matchData = retrievePlaysForMatch(s_match, teamId)
                        teamsAlreadyProcessed.append(matchData[2])
                        resultArray.append(matchData)
            
            pageDictionary['resultArray'] = resultArray
            pageDictionary['weekNum'] = weekOfSeason
            pageDictionary['selectedYear'] = yearOfSeason
            
            return render(request, 'nfl/plays.html', pageDictionary)
        else:
            return render(request, 'nfl/plays.html', pageDictionary)
    
    return render(request, 'nfl/plays.html', pageDictionary)


# Plays page "By Filter" tab.
# Timeouts, end of period and the like aren't plays, so they are never offered or listed.
nonPlayTypes = [33, 34, 35, 36, 37, 38, 39]
# Return touchdowns have their own play types, but they're listed as the base
# play with the TD column set, so they fold into that type everywhere here.
touchdownPlayTypeBase = {16: 15, 18: 17, 20: 19}
# Field position is stored as yards from the end zone the offense is attacking.
playFilterFieldPositions = [
    ("redZone", "Red zone", models.Q(yardsFromEndzone__lte = 20)),
    ("opponentHalf", "Opponent half", models.Q(yardsFromEndzone__lt = 50)),
    ("ownHalf", "Own half", models.Q(yardsFromEndzone__gte = 50)),
]
playFilterYards = [
    ("loss", "Loss", models.Q(yardsOnPlay__lt = 0)),
    ("0to4", "0 to 4", models.Q(yardsOnPlay__gte = 0, yardsOnPlay__lte = 4)),
    ("5to9", "5 to 9", models.Q(yardsOnPlay__gte = 5, yardsOnPlay__lte = 9)),
    ("10plus", "10+", models.Q(yardsOnPlay__gte = 10)),
    ("20plus", "20+", models.Q(yardsOnPlay__gte = 20)),
    ("40plus", "40+", models.Q(yardsOnPlay__gte = 40)),
]
touchdownQuery = models.Q(scoringPlay = True, pointsScored = 6)
# Filtered results are capped - a whole season is ~50k plays.
playFilterRowLimit = 500
# Whoever had the ball: the receiver on a catch, the rusher on a run, the passer
# on an incompletion or sack, the returner on an interception, punt or kickoff.
playerStatSplitPriority = [receiverStatSplit, rusherStatSplit, passerStatSplit, returnerStatSplit]

# PAT and two-point tries are never stored as plays of their own - the try is part of
# the touchdown play (see patResult) - so there's nothing to filter on for them.
patPlayTypes = range(5, 13)

# Direction can only be picked once a Type is, and which directions make sense depends on it.
directionGroupByPlayType = {1: "run", 2: "pass", 3: "pass", 15: "pass"}

def directionGroup(direction):
    return "run" if direction in playByPlay.runDirections else "pass"

def playFilterTypeOptions():
    return [(str(value), prettyPlayType(label), directionGroupByPlayType.get(value, "")) for value, label in playByPlay.playTypes
            if value not in nonPlayTypes and value not in touchdownPlayTypeBase and value not in patPlayTypes]

def playFilterDirectionOptions():
    return [(str(value), prettyPlayType(label), directionGroup(value)) for value, label in playByPlay.playDirections]

def patResult(description):
    """Extra point / two-point try after a touchdown, read from the play description."""
    d = description or ""
    extraPoint = re.search(r"extra point is (\w+)", d, re.I)
    if extraPoint:
        return "Good" if extraPoint.group(1).upper() == "GOOD" else "Miss"
    twoPoint = re.search(r"TWO-POINT CONVERSION ATTEMPT.*?ATTEMPT (SUCCEEDS|FAILS)", d)
    if twoPoint:
        return "Good (2PT)" if twoPoint.group(1) == "SUCCEEDS" else "Miss (2PT)"
    # Older short-form descriptions: "... (Jake Elliott Kick)", "(Wil Lutz PAT failed)",
    # "(Two-Point Run Conversion Failed)", "(James Conner Run for Two-Point Conversion)".
    tail = re.search(r"\(([^()]*)\)\.?\s*$", d)
    if tail:
        tail = tail.group(1)
        if "Two-Point" in tail:
            return "Miss (2PT)" if "Failed" in tail else "Good (2PT)"
        if tail.endswith("Kick"):
            return "Good"
        if re.search(r"PAT (failed|blocked)", tail):
            return "Miss"
    return ""

def getFilteredPlays(inputReq, nflTeams):
    filterSeason = inputReq.get('filterSeason', '').strip()
    filterWeek = inputReq.get('filterWeek', '').strip()
    filterTeam = inputReq.get('filterTeam', '').strip()
    filterType = inputReq.get('filterType', '').strip()
    filterDown = inputReq.get('filterDown', '').strip()
    filterFieldPos = inputReq.get('filterFieldPos', '').strip()
    filterYards = inputReq.get('filterYards', '').strip()
    filterTouchdown = inputReq.get('filterTouchdown', '') == 'true'
    filterDirection = inputReq.get('filterDirection', '').strip()

    plays = playByPlay.objects.filter(nflMatch__yearOfSeason = filterSeason).exclude(playType__in = nonPlayTypes)
    if filterWeek:
        plays = plays.filter(nflMatch__weekOfSeason = filterWeek)
    if filterTeam:
        plays = plays.filter(teamOnOffense__abbreviation = filterTeam)
    if filterType:
        typeValue = int(filterType)
        plays = plays.filter(playType__in = [typeValue] + [t for t, base in touchdownPlayTypeBase.items() if base == typeValue])
        # Ignore a direction left over from a different kind of play.
        if filterDirection and directionGroupByPlayType.get(typeValue) == directionGroup(int(filterDirection)):
            plays = plays.filter(playDirection = filterDirection)
        else:
            filterDirection = ''
    else:
        filterDirection = ''
        # Plays wiped out by a penalty only clutter the list - show them only when asked for.
        plays = plays.exclude(playType = 32)
    if filterDown:
        plays = plays.filter(playDown = filterDown)
    for value, label, fieldPosQuery in playFilterFieldPositions:
        if filterFieldPos == value:
            plays = plays.filter(fieldPosQuery)
    for value, label, yardsQuery in playFilterYards:
        if filterYards == value:
            plays = plays.filter(yardsQuery)
    if filterTouchdown:
        plays = plays.filter(touchdownQuery)

    playCount = plays.count()
    plays = list(plays.select_related('nflMatch', 'teamOnOffense')
                 .order_by('nflMatch__weekOfSeason', 'nflMatch_id', 'sequenceNumber')[:playFilterRowLimit])

    playerByPlayId = {}
    playIds = [play.id for play in plays]
    for statSplit in playerStatSplitPriority:
        for split in statSplit.objects.filter(play_id__in = playIds).select_related('player'):
            playerByPlayId.setdefault(split.play_id, split.player)

    teamsByEspnId = {t.espnId: t.abbreviation for t in nflTeams}
    playTypeNames = dict(playByPlay.playTypes)
    for play in plays:
        match = play.nflMatch
        offenseIsHome = play.teamOnOffense.espnId == match.homeTeamEspnId
        defenseAbbr = teamsByEspnId.get(match.awayTeamEspnId if offenseIsHome else match.homeTeamEspnId, "")
        play.displayType = prettyPlayType(playTypeNames[touchdownPlayTypeBase.get(play.playType, play.playType)])
        play.directionLabel = prettyPlayType(play.get_playDirection_display()) if play.playDirection else ""
        play.isTouchdown = bool(play.scoringPlay and play.pointsScored == 6)
        play.patResult = patResult(play.playDescription) if play.isTouchdown else ""
        play.ballCarrier = playerByPlayId.get(play.id)
        play.matchLabel = teamsByEspnId.get(match.awayTeamEspnId, "") + " @ " + teamsByEspnId.get(match.homeTeamEspnId, "")
        play.defenseAbbr = defenseAbbr
        # Show the line of scrimmage the way a broadcast would, e.g. "BUF 24" / "DET 38".
        if play.yardsFromEndzone > 50:
            play.fieldPosLabel = play.teamOnOffense.abbreviation + " " + str(100 - play.yardsFromEndzone)
        elif play.yardsFromEndzone < 50:
            play.fieldPosLabel = defenseAbbr + " " + str(play.yardsFromEndzone)
        else:
            play.fieldPosLabel = "50"

    return {
        'filterActive': True,
        'filterSeason': filterSeason, 'filterWeek': filterWeek, 'filterTeam': filterTeam,
        'filterType': filterType, 'filterDown': filterDown, 'filterFieldPos': filterFieldPos,
        'filterYards': filterYards, 'filterTouchdown': filterTouchdown, 'filterDirection': filterDirection,
        'filteredPlays': plays, 'filteredPlayCount': playCount, 'filterRowLimit': playFilterRowLimit,
        'filteredHasTouchdown': any(play.isTouchdown for play in plays),
    }


# Play types are stored in capitals ("COMPLETED PASS"); show them as "Completed Pass",
# keeping abbreviations like PAT, FG, QB and 2PT in capitals and small words small
# ("End of Half", "Up the Middle").
playTypeAbbreviations = {"PAT", "FG", "QB", "TD", "2PT"}
playTypeSmallWords = {"Of", "The"}

def prettyPlayType(label):
    words = [word if word in playTypeAbbreviations else word.title() for word in label.split(" ")]
    return " ".join(word.lower() if word in playTypeSmallWords and i > 0 else word for i, word in enumerate(words))


# Rushing and passing touchdowns are stored as an ordinary RUSH or COMPLETED
# PASS flagged as an offensive score, so name them for display.
scoringPlayLabels = {1: "RUSHING TD", 2: "PASSING TD"}

def playTypeLabel(play):
    if play.scoringPlay and play.offenseScored and play.playType in scoringPlayLabels:
        return prettyPlayType(scoringPlayLabels[play.playType])
    return prettyPlayType(play.get_playType_display())


def retrievePlaysForMatch(s_match, teamId):
    """
    Retrieve all plays for a match, organized by drives.
    Stat splits should already exist from data loading.
    """
    # Get opposing team ID
    opposingTeam = s_match.homeTeamEspnId if teamId != s_match.homeTeamEspnId else s_match.awayTeamEspnId
    
    # Get all drives for this match, sorted by sequence
    drives = driveOfPlay.objects.filter(nflMatch=s_match).order_by('sequenceNumber')
    
    result_drives_array = []
    
    for s_drive in drives:
        # Get all plays for this drive, sorted by sequence. Official timeouts
        # aren't plays anyone is looking for, so leave them out.
        plays = playByPlay.objects.filter(driveOfPlay=s_drive).exclude(playType=34).order_by('sequenceNumber')
        
        result_plays_array = []
        
        for play in plays:
            play.displayType = playTypeLabel(play)
            # Attach existing stat splits to the play object for display
            play.passer_stats = passerStatSplit.objects.filter(play=play).first()
            play.rusher_stats = rusherStatSplit.objects.filter(play=play).first()
            # The catcher's row before anyone's who took a lateral after it.
            play.receiver_stats = receiverStatSplit.objects.filter(play=play).order_by('playerRole').first()
            play.returner_stats = returnerStatSplit.objects.filter(play=play).first()
            
            result_plays_array.append(play)
        
        result_drives_array.append([s_drive, result_plays_array])
    
    return [s_match, result_drives_array, opposingTeam]



def getTouchdowns(request):
    nflTeams = nflTeam.objects.all().order_by('abbreviation')
    yearsOnPage = yearsOnPage_Helper()
    
    pageDictionary = {}
    pageDictionary['years'] = yearsOnPage
    pageDictionary['teams'] = nflTeams
    
    if request.method == 'GET':
        if 'teamName' in request.GET and 'season' in request.GET:
            inputReq = request.GET
            yearOfSeason = inputReq['season'].strip()
            selectedTeam = nflTeam.objects.get(abbreviation=inputReq['teamName'])
            teamId = selectedTeam.espnId
            
            # Determine which touchdowns to load
            load_type = inputReq.get('loadType', 'team')  # 'team', 'opponent', or 'all'
            
            # Get all matches for this team in this season
            homeMatches = nflMatch.objects.filter(
                homeTeamEspnId=teamId,
                yearOfSeason=yearOfSeason,
                completed=True
            )
            awayMatches = nflMatch.objects.filter(
                awayTeamEspnId=teamId,
                yearOfSeason=yearOfSeason,
                completed=True
            )
            allMatches = homeMatches | awayMatches
            allMatches = allMatches.order_by('weekOfSeason')
            
            touchdownData = []
            opponentTouchdownData = []
            
            for match in allMatches:
                # Determine if team was home or away
                isHome = match.homeTeamEspnId == teamId
                opponent = nflTeam.objects.get(
                    espnId=match.awayTeamEspnId if isHome else match.homeTeamEspnId
                )
                
                # Get team's touchdowns (if requested)
                if load_type in ['team', 'all']:
                    teamTds = extractTouchdownsFromMatch(match, selectedTeam, opponent, isHome)
                    touchdownData.extend(teamTds)
                    touchdownData = sorted(touchdownData, key=lambda x: (
                        x['week'],
                        x['quarter'] if x['quarter'] else 'Z',
                        -x['secondsRemainingInPeriod'] if 'secondsRemainingInPeriod' in x and x['secondsRemainingInPeriod'] else 0
                    ))
                
                # Get opponent's touchdowns (if requested)
                if load_type in ['opponent', 'all']:
                    opponentTds = extractTouchdownsFromMatch(match, opponent, selectedTeam, not isHome)
                    opponentTouchdownData.extend(opponentTds)
                    opponentTouchdownData = sorted(opponentTouchdownData, key=lambda x: (
                        x['week'],
                        x['quarter'] if x['quarter'] else 'Z',
                        -x['secondsRemainingInPeriod'] if 'secondsRemainingInPeriod' in x and x['secondsRemainingInPeriod'] else 0
                    ))
            
            # Calculate totals and player summaries
            totalTouchdowns = len(touchdownData)

            playerTouchdowns = calculatePlayerTouchdowns(touchdownData)
            
            totalOpponentTouchdowns = len(opponentTouchdownData)
            # Use position-based calculation for opponent touchdowns
            opponentPositionTouchdowns = calculateTouchdownsByPosition(opponentTouchdownData)
            
            pageDictionary['touchdowns'] = touchdownData
            pageDictionary['opponentTouchdowns'] = opponentTouchdownData
            pageDictionary['selectedTeam'] = selectedTeam
            pageDictionary['yearOfSeason'] = yearOfSeason
            pageDictionary['totalTouchdowns'] = totalTouchdowns
            pageDictionary['playerTouchdowns'] = playerTouchdowns
            pageDictionary['totalOpponentTouchdowns'] = totalOpponentTouchdowns
            pageDictionary['opponentPositionTouchdowns'] = opponentPositionTouchdowns
            pageDictionary['loadType'] = load_type
            
            return render(request, 'nfl/touchdowns.html', pageDictionary)
    
    return render(request, 'nfl/touchdowns.html', pageDictionary)

def predictTouchdowns(request):
    nflTeams = nflTeam.objects.all().order_by('abbreviation')
    yearsOnPage = yearsOnPage_Helper()
    weeksOnPage = weeksOnPage_Helper()
    
    pageDictionary = {}
    pageDictionary['years'] = yearsOnPage
    pageDictionary['teams'] = nflTeams
    pageDictionary['weeks'] = weeksOnPage
    
    if request.method == 'GET':
        if 'teamName' in request.GET and 'season' in request.GET and 'week' in request.GET:
            inputReq = request.GET
            yearOfSeason = inputReq['season'].strip()
            weekOfSeason = int(inputReq['week'].strip())
            selectedTeam = nflTeam.objects.get(abbreviation=inputReq['teamName'])
            teamId = selectedTeam.espnId
            
            # Find the opponent for this week
            upcomingMatch = nflMatch.objects.filter(
                yearOfSeason=yearOfSeason,
                weekOfSeason=weekOfSeason
            ).filter(
                models.Q(homeTeamEspnId=teamId) | models.Q(awayTeamEspnId=teamId)
            ).first()
            
            if not upcomingMatch:
                pageDictionary['error'] = f"No match found for {selectedTeam.abbreviation} in Week {weekOfSeason}"
                return render(request, 'nfl/predictTouchdowns.html', pageDictionary)
            
            # Determine opponent
            opponentId = upcomingMatch.awayTeamEspnId if upcomingMatch.homeTeamEspnId == teamId else upcomingMatch.homeTeamEspnId
            opponent = nflTeam.objects.get(espnId=opponentId)
            
            # Get team's previous matches this season (before selected week)
            teamMatches = nflMatch.objects.filter(
                yearOfSeason=yearOfSeason,
                weekOfSeason__lt=weekOfSeason,
                completed=True
            ).filter(
                models.Q(homeTeamEspnId=teamId) | models.Q(awayTeamEspnId=teamId)
            ).order_by('weekOfSeason')
            
            # Get opponent's previous matches this season (before selected week)
            opponentMatches = nflMatch.objects.filter(
                yearOfSeason=yearOfSeason,
                weekOfSeason__lt=weekOfSeason,
                completed=True
            ).filter(
                models.Q(homeTeamEspnId=opponentId) | models.Q(awayTeamEspnId=opponentId)
            ).order_by('weekOfSeason')
            
            # Get team's touchdowns scored
            teamTouchdowns = []
            for match in teamMatches:
                isHome = match.homeTeamEspnId == teamId
                matchOpponent = nflTeam.objects.get(
                    espnId=match.awayTeamEspnId if isHome else match.homeTeamEspnId
                )
                tds = extractTouchdownsFromMatch(match, selectedTeam, matchOpponent, isHome)
                teamTouchdowns.extend(tds)
            
            # Sort team touchdowns chronologically
            teamTouchdowns = sorted(teamTouchdowns, key=lambda x: (
                x['week'],
                x['quarter'] if x['quarter'] else 'Z',
                -x['secondsRemainingInPeriod'] if 'secondsRemainingInPeriod' in x and x['secondsRemainingInPeriod'] else 0
            ))
            
            # Get opponent's touchdowns allowed (touchdowns scored by their opponents)
            opponentTouchdownsAllowed = []
            for match in opponentMatches:
                isHome = match.homeTeamEspnId == opponentId
                matchOpponent = nflTeam.objects.get(
                    espnId=match.awayTeamEspnId if isHome else match.homeTeamEspnId
                )
                # Get touchdowns scored BY the opponent's opponents (i.e., allowed by the opponent)
                tds = extractTouchdownsFromMatch(match, matchOpponent, opponent, not isHome)
                opponentTouchdownsAllowed.extend(tds)
            
            # Sort opponent touchdowns allowed chronologically
            opponentTouchdownsAllowed = sorted(opponentTouchdownsAllowed, key=lambda x: (
                x['week'],
                x['quarter'] if x['quarter'] else 'Z',
                -x['secondsRemainingInPeriod'] if 'secondsRemainingInPeriod' in x and x['secondsRemainingInPeriod'] else 0
            ))
            
            # Check if the selected week's game has been played
            gameHasBeenPlayed = upcomingMatch.completed
            actualGameTouchdowns = []

            if gameHasBeenPlayed:
                # Get touchdowns from the actual game
                isHome = upcomingMatch.homeTeamEspnId == teamId
                actualGameTouchdowns = extractTouchdownsFromMatch(upcomingMatch, selectedTeam, opponent, isHome)
                
                # Sort chronologically
                actualGameTouchdowns = sorted(actualGameTouchdowns, key=lambda x: (
                    x['quarter'] if x['quarter'] else 'Z',
                    -x['secondsRemainingInPeriod'] if 'secondsRemainingInPeriod' in x and x['secondsRemainingInPeriod'] else 0
                ))

            pageDictionary['teamTouchdowns'] = teamTouchdowns
            pageDictionary['opponentTouchdownsAllowed'] = opponentTouchdownsAllowed
            pageDictionary['selectedTeam'] = selectedTeam
            pageDictionary['opponent'] = opponent
            pageDictionary['yearOfSeason'] = yearOfSeason
            pageDictionary['weekOfSeason'] = weekOfSeason
            pageDictionary['totalTeamTouchdowns'] = len(teamTouchdowns)
            pageDictionary['totalOpponentTouchdownsAllowed'] = len(opponentTouchdownsAllowed)
            pageDictionary['gameHasBeenPlayed'] = gameHasBeenPlayed
            pageDictionary['actualGameTouchdowns'] = actualGameTouchdowns
            pageDictionary['totalActualGameTouchdowns'] = len(actualGameTouchdowns)
            
            return render(request, 'nfl/predictTouchdowns.html', pageDictionary)
    
    return render(request, 'nfl/predictTouchdowns.html', pageDictionary)

# What each Matchup category shows, as a list of tables. Each side of the
# matchup gets the whole list - "offense" is that side's attacking team and
# "defense" the team it faces - and the page shows one side, a split line, and
# then the other.
#   team:   one team's stats (keys from crudLogic.MATCHUP_METRICS);
#   paired: rows from both teams, each label prefixed with and underlined in
#           its team's colors;
#   player: the attacking team's players for one or more summed stat keys from
#           crudLogic.TEAM_WEEKLY_STATS, top `count` (None for everyone who
#           has any), optionally with positions.
# Every table has its team's opponents under the week headers (both teams', each
# labelled, on a paired table) so nobody has to scroll back up to see them -
# except a paired table with 'opponents': False, where two rows are too busy.
# Every table's heading collapses it.
MATCHUP_CATEGORIES = {
    'rushing': [
        {'kind': 'team', 'side': 'offense', 'title': "Offense", 'metrics': ["totalYardsGained", "rushingYards"]},
        {'kind': 'team', 'side': 'defense', 'title': "Defense", 'metrics': ["totalYardsAllowedByDefense", "totalRushYardsAllowed"]},
        {'kind': 'player', 'title': "Top Rushers", 'statKeys': ["rushingYards"], 'statLabel': "Rush Yds", 'count': 5},
        {'kind': 'player', 'title': "Rush Attempts", 'statKeys': ["rushingAttempts"], 'statLabel': "Carries", 'count': None,
         'showPosition': True},
    ],
    'receiving': [
        {'kind': 'team', 'side': 'offense', 'title': "Offense", 'metrics': ["totalYardsGained", "totalPassingYards"]},
        {'kind': 'team', 'side': 'defense', 'title': "Defense", 'metrics': ["totalYardsAllowedByDefense", "totalPassYardsAllowed"]},
        {'kind': 'player', 'title': "QBs", 'statKeys': ["passingYards"], 'statLabel': "Pass Yds", 'count': None},
        {'kind': 'player', 'title': "Receivers", 'statKeys': ["receivingYards"], 'statLabel': "Rec Yds", 'count': None, 'showPosition': True},
        {'kind': 'player', 'title': "Receptions", 'statKeys': ["receptions"], 'statLabel': "Catches", 'count': None,
         'showPosition': True},
        {'kind': 'team', 'side': 'defense', 'title': "Receiving Allowed per Position", 'metrics': [
            "wrReceivingYardsAllowed", "teReceivingYardsAllowed", "rbReceivingYardsAllowed"]},
        {'kind': 'paired', 'title': "INTs", 'rows': [('offense', "intsThrown"), ('defense', "intsCaught")], 'opponents': False},
    ],
    'scoring': [
        {'kind': 'team', 'side': 'offense', 'title': "Offense", 'metrics': [
            "points", "touchdowns", "rushingTds", "passingTds", "tdsOutsideRedZone", "pointsOffTurnovers",
            "firstHalfPoints", "secondHalfPoints", "twoPointPct"]},
        {'kind': 'team', 'side': 'defense', 'title': "Defense", 'metrics': [
            "pointsAllowed", "touchdownsAllowed", "rushingTdsAllowed", "passingTdsAllowed", "tdsOutsideRedZoneAllowed",
            "pointsOffTurnoversAllowed", "firstHalfPointsAllowed", "secondHalfPointsAllowed", "defensiveTds"]},
        {'kind': 'paired', 'title': "Red Zone", 'rows': [
            ('offense', "redZoneTrips"), ('defense', "redZoneTripsAllowed"),
            ('offense', "redZoneTdPct"), ('defense', "redZoneTdPctAllowed"),
            ('offense', "insideFiveTdPct"), ('defense', "insideFiveTdPctAllowed"),
            ('offense', "redZoneTurnovers"), ('defense', "redZoneTakeaways"),
            ('offense', "redZoneDowns"), ('defense', "redZoneStopsOnDowns")]},
        {'kind': 'paired', 'title': "Downs", 'rows': [
            ('offense', "thirdDownPct"), ('defense', "thirdDownPctAllowed"),
            ('offense', "fourthDownPct"), ('defense', "fourthDownPctAllowed")]},
        {'kind': 'player', 'title': "TD Scorers", 'statKeys': ["rushingTds", "receivingTds"], 'statLabel': "Rush + Rec TDs",
         'count': None, 'showPosition': True},
        {'kind': 'player', 'title': "Red Zone Touches", 'statKeys': ["redZoneCarries", "redZoneReceptions"], 'statLabel': "Carries + Catches",
         'count': 6, 'showPosition': True},
    ],
    'specialTeams': [
        {'kind': 'team', 'side': 'offense', 'title': "Kicking", 'metrics': [
            "fieldGoalsMade", "fieldGoalAttempts", "fieldGoalPct", "longFieldGoalPct", "extraPointPct", "punts", "puntsInsideTen"]},
        {'kind': 'paired', 'title': "Returns & Blocks", 'rows': [
            ('offense', "returnTds"), ('defense', "returnTdsAllowed"),
            ('offense', "kicksBlocked"), ('defense', "kicksBlockedAllowed"),
            ('offense', "averageDriveStart"), ('defense', "averageDriveStartAllowed")]},
        {'kind': 'player', 'title': "Returners", 'statKeys': ["returnYards"], 'statLabel': "Ret Yds",
         'count': 4, 'showPosition': True},
    ],
}


def matchupTeamStatRows(rowSpecs, seasonStats, seasonYear, throughWeek, weekColumns, resultWeek, labelWithTeam = False):
    # One Rankings-style row per (team, metric): the team's league rank, its total
    # over weeks 1..throughWeek and the week-by-week figures. resultWeek is the
    # match being previewed when its stats are stored - its cell carries the
    # result, which the page keeps hidden until Show result is ticked.
    # labelWithTeam prefixes the label with the team and underlines it in the
    # team's colors, for tables mixing both teams. A row spec can carry a third
    # item, 'offense' or 'defense', so a mixed table can shade each side apart.
    # Yards-allowed rows (crudLogic.MATCHUP_ALLOWED_PLAYER_STATS) also carry the
    # opposing players behind each week's figure, for the page's hover popup.
    teamGameStats, opponentByTeamWeek = seasonStats
    statRows = []
    for team, metricKey, *rowSide in rowSpecs:
        teamTotal = crudLogic.rankMatchupMetric(metricKey, teamGameStats, opponentByTeamWeek, throughWeek).get(team.espnId)
        if teamTotal == None:
            continue

        allowedPlayerSetup = crudLogic.MATCHUP_ALLOWED_PLAYER_STATS.get(metricKey)
        allowedPlayersByWeek = {}
        if allowedPlayerSetup != None:
            allowedPlayersByWeek = crudLogic.getPlayerYardsAllowedByWeek(team, seasonYear,
                [statKey for statKey, columnLabel in allowedPlayerSetup['columns']], allowedPlayerSetup['statKey'],
                list(range(1, throughWeek + 1)) + ([resultWeek] if resultWeek != None else []))

        weekCells = []
        for weekColumn in weekColumns:
            weekNumber = weekColumn['week']
            isResult = weekNumber == resultWeek
            if weekNumber > throughWeek and not isResult:
                # Weeks after this match stay empty so every table runs the whole season.
                weekCells.append({'future': True})
                continue
            weekValue = crudLogic.matchupMetricValue(metricKey, teamGameStats, opponentByTeamWeek, team.espnId, weekNumber)
            weekCells.append({
                'played': weekValue != None,
                'display': crudLogic.formatMatchupMetric(metricKey, weekValue[0], weekValue[1], False) if weekValue != None else None,
                'result': isResult,
                'allowedPlayers': allowedPlayersByWeek.get(weekNumber) if weekValue != None else None,
            })

        metricLabel = crudLogic.MATCHUP_METRICS[metricKey]['label']
        statRows.append({
            'label': f"{team.abbreviation} {metricLabel}" if labelWithTeam else metricLabel,
            'team': team if labelWithTeam else None,
            'side': rowSide[0] if rowSide else None,
            'rank': teamTotal.get('rank'),
            'tied': teamTotal.get('tied', False),
            'teamCount': teamTotal['teamCount'],
            'seasonDisplay': crudLogic.formatMatchupMetric(metricKey, teamTotal['numerator'], teamTotal['denominator'], True),
            'weekCells': weekCells,
            'allowedPlayerSetup': allowedPlayerSetup,
        })
    return statRows


MATCHUP_COUNTING_PLAYER_STATS = ["rushingTds", "receivingTds", "redZoneCarries", "redZoneReceptions"]


def matchupPlayerRows(team, seasonYear, statKeys, throughWeek, weekColumns, resultWeek, playerCount, lineWeek):
    # The team's leading players over weeks 1..throughWeek for one stat, or
    # several added together (rushing + receiving TDs), laid out on the same week
    # columns as the team tables so bye weeks line up. The ranking only looks at
    # those weeks; resultWeek's cells ride along hidden. Each row also carries the
    # player's line for the lineWeek game (the one being previewed), if any.
    def combinedWeekCells(throughWeekLimit):
        # {player id: player}, {player id: {week: cell}} with the stat keys summed.
        playersById, cellsByPlayerId = {}, {}
        for statKey in statKeys:
            playedWeeks, playerRows, teamTotalRow = crudLogic.getTeamStatByWeek(team, seasonYear, statKey, throughWeek = throughWeekLimit)
            for playerRow in playerRows:
                playersById[playerRow['player'].id] = playerRow['player']
                playerCells = cellsByPlayerId.setdefault(playerRow['player'].id, {})
                for playedWeek, weekCell in zip(playedWeeks, playerRow['weekCells']):
                    existingCell = playerCells.get(playedWeek['week'])
                    if existingCell == None:
                        playerCells[playedWeek['week']] = dict(weekCell)
                    elif weekCell['state'] == 'value' or existingCell['state'] == 'value':
                        playerCells[playedWeek['week']] = {'state': 'value',
                            'value': existingCell.get('value', 0) + weekCell.get('value', 0)}
            # Weeks the team played but nobody here touched the ball.
            for playerCells in cellsByPlayerId.values():
                for playedWeek in playedWeeks:
                    playerCells.setdefault(playedWeek['week'], {'state': 'value', 'value': 0})
        return playersById, cellsByPlayerId

    playersById, cellsByPlayerId = combinedWeekCells(throughWeek)
    resultCellsByPlayerId = combinedWeekCells(resultWeek)[1] if resultWeek != None else {}

    seasonTotals = {playerId: sum(cell.get('value', 0) for cell in playerCells.values() if cell['state'] == 'value')
        for playerId, playerCells in cellsByPlayerId.items()}
    # Counting stats (TDs, red zone touches) only list players who have some;
    # yardage tables keep everyone who touched the ball, as the Players page does.
    countingStat = any(statKey in MATCHUP_COUNTING_PLAYER_STATS for statKey in statKeys)
    rankedPlayerIds = sorted((playerId for playerId in seasonTotals if seasonTotals[playerId] > 0 or not countingStat),
        key = lambda playerId: (-seasonTotals[playerId], playersById[playerId].name))
    if playerCount != None:
        rankedPlayerIds = rankedPlayerIds[:playerCount]

    # The sportsbook's line for each player's game, for stats with a prop (yards,
    # catches, carries), keyed by (player id, week). Only this team's games count.
    propTypeId = propBoard.PROP_TYPE_BY_STAT_KEYS.get(tuple(statKeys))
    linesByPlayerWeek = {}
    if propTypeId != None:
        for propLine in playerPropLine.objects.filter(
            player_id__in = rankedPlayerIds, propTypeId = propTypeId, nflMatch__yearOfSeason = seasonYear,
        ).filter(models.Q(nflMatch__homeTeamEspnId = team.espnId) | models.Q(nflMatch__awayTeamEspnId = team.espnId)).select_related('nflMatch'):
            linesByPlayerWeek.setdefault((propLine.player_id, propLine.nflMatch.weekOfSeason), propLine)

    def withPropLine(playerId, weekNumber, cell):
        # The cell plus how it did against its line, when there was one.
        propLine = linesByPlayerWeek.get((playerId, weekNumber))
        if propLine == None or cell['state'] != 'value':
            return cell
        line = float(propLine.line)
        margin = cell['value'] - line
        return dict(cell, propLine = {'line': line,
            'outcome': 'over' if margin > 0 else 'under' if margin < 0 else 'push'})

    topRows = []
    for playerId in rankedPlayerIds:
        weekCells = []
        for weekColumn in weekColumns:
            weekNumber = weekColumn['week']
            if weekNumber == resultWeek:
                # Not in the result rows at all means no part in that game's stat.
                resultCell = resultCellsByPlayerId.get(playerId, {}).get(weekNumber, {'state': 'value', 'value': 0})
                weekCells.append(withPropLine(playerId, weekNumber, dict(resultCell, result = True)))
            elif weekNumber > throughWeek:
                weekCells.append({'state': 'future'})
            elif weekNumber in cellsByPlayerId[playerId]:
                weekCells.append(withPropLine(playerId, weekNumber, cellsByPlayerId[playerId][weekNumber]))
            else:
                weekCells.append({'state': 'bye'})
        topRows.append({
            'rank': len(topRows) + 1,
            'player': playersById[playerId],
            'seasonTotal': seasonTotals[playerId],
            'weekCells': weekCells,
            'line': float(linesByPlayerWeek[(playerId, lineWeek)].line) if (playerId, lineWeek) in linesByPlayerWeek else None,
        })
    return topRows


def matchupOpponentsByWeek(team, seasonYear, weekColumns):
    # The team's opponent for each week column ("@" for away games, BYE when it
    # had none), for the row under the week headers.
    abbreviationsByEspnId = dict(nflTeam.objects.values_list('espnId', 'abbreviation'))
    opponentsByWeek = {}
    for weekOfSeason, homeEspnId, awayEspnId in nflMatch.objects.filter(
        yearOfSeason = int(seasonYear),
    ).filter(
        models.Q(homeTeamEspnId = team.espnId) | models.Q(awayTeamEspnId = team.espnId)
    ).values_list('weekOfSeason', 'homeTeamEspnId', 'awayTeamEspnId'):
        if awayEspnId == team.espnId:
            opponentsByWeek[weekOfSeason] = "@" + abbreviationsByEspnId.get(homeEspnId, "?")
        else:
            opponentsByWeek[weekOfSeason] = abbreviationsByEspnId.get(awayEspnId, "?")
    return [opponentsByWeek.get(weekColumn['week'], "BYE") for weekColumn in weekColumns]


def matchupPlayedWeeks():
    # {season: {team abbreviation: [weeks with stats stored]}} - lets the page
    # switch Show result on and off as the Season/Week/Team inputs change.
    abbreviationsByEspnId = dict(nflTeam.objects.values_list('espnId', 'abbreviation'))
    playedWeeks = {}
    for yearOfSeason, teamEspnId, weekOfSeason in teamMatchPerformance.objects.values_list(
        'yearOfSeason', 'teamEspnId', 'weekOfSeason').distinct():
        abbreviation = abbreviationsByEspnId.get(teamEspnId)
        if abbreviation:
            playedWeeks.setdefault(str(yearOfSeason), {}).setdefault(abbreviation, []).append(weekOfSeason)
    return playedWeeks


def getMatchup(request):
    yearsOnPage = yearsOnPage_Helper()
    pageDictionary = {}
    pageDictionary['years'] = yearsOnPage
    # Short playoff labels so the narrow Week dropdown doesn't clip them
    shortPlayoffLabels = {19: "WC", 20: "DIV", 21: "CONF", 22: "SB"}
    pageDictionary['weeks'] = [[wk, shortPlayoffLabels.get(wk, label)] for wk, label in weeksOnPage_Helper()]
    pageDictionary['teams'] = nflTeam.objects.all().order_by('abbreviation')
    pageDictionary['categories'] = [
        ('rushing', 'Rushing'),
        ('receiving', 'Receiving'),
        ('scoring', 'Scoring'),
        ('specialTeams', 'Special Teams'),
    ]

    pageDictionary['playedWeeks'] = matchupPlayedWeeks()

    inputReq = request.GET
    if 'teamName' not in inputReq:
        return render(request, 'nfl/matchup.html', pageDictionary)

    yearOfSeason = inputReq.get('season', str(yearsOnPage[0])).strip()
    weekOfSeason = int(inputReq.get('week', 1))
    category = inputReq.get('category', 'rushing').strip()
    selectedTeam = nflTeam.objects.filter(abbreviation = inputReq['teamName'].strip()).first()

    pageDictionary['matchupActive'] = True
    pageDictionary['selectedYear'] = yearOfSeason
    pageDictionary['selectedWeek'] = weekOfSeason
    pageDictionary['selectedCategory'] = category
    pageDictionary['selectedTeam'] = selectedTeam
    # "Week 4", or the round's full name for a playoff game
    fullWeekLabels = dict(weeksOnPage_Helper())
    pageDictionary['selectedWeekLabel'] = f"Week {weekOfSeason}" if weekOfSeason <= 18 else fullWeekLabels.get(weekOfSeason, f"Week {weekOfSeason}")
    if selectedTeam == None:
        return render(request, 'nfl/matchup.html', pageDictionary)

    selectedMatch = nflMatch.objects.filter(
        yearOfSeason = yearOfSeason,
        weekOfSeason = weekOfSeason,
    ).filter(
        models.Q(homeTeamEspnId = selectedTeam.espnId) | models.Q(awayTeamEspnId = selectedTeam.espnId)
    ).first()
    if selectedMatch == None:
        return render(request, 'nfl/matchup.html', pageDictionary)

    awayGame = selectedMatch.awayTeamEspnId == selectedTeam.espnId
    opponentEspnId = selectedMatch.homeTeamEspnId if awayGame else selectedMatch.awayTeamEspnId
    pageDictionary['selectedMatch'] = selectedMatch
    pageDictionary['awayGame'] = awayGame
    pageDictionary['opponent'] = nflTeam.objects.filter(espnId = opponentEspnId).first()

    # The result can only be shown once the match's stats have been pulled.
    resultAvailable = teamMatchPerformance.objects.filter(
        yearOfSeason = yearOfSeason, weekOfSeason = weekOfSeason, teamEspnId = selectedTeam.espnId,
    ).exists()
    resultWeek = weekOfSeason if resultAvailable else None
    pageDictionary['resultAvailable'] = resultAvailable
    pageDictionary['showResult'] = resultAvailable and inputReq.get('showResult') == '1'
    if resultAvailable:
        pageDictionary['selectedTeamPoints'] = selectedMatch.awayTeamPoints if awayGame else selectedMatch.homeTeamPoints
        pageDictionary['opponentPoints'] = selectedMatch.homeTeamPoints if awayGame else selectedMatch.awayTeamPoints

    pageDictionary['categoryBuilt'] = category in MATCHUP_CATEGORIES
    if not pageDictionary['categoryBuilt']:
        return render(request, 'nfl/matchup.html', pageDictionary)

    # Only the games before this one count, capped at the regular season.
    throughWeek = min(weekOfSeason - 1, crudLogic.regularSeasonWeekCount(yearOfSeason))
    pageDictionary['throughWeek'] = throughWeek
    if throughWeek < 1 or pageDictionary['opponent'] == None:
        return render(request, 'nfl/matchup.html', pageDictionary)

    categorySetup = MATCHUP_CATEGORIES[category]
    opponent = pageDictionary['opponent']
    # Columns up to the week being previewed (its own column holds the result), or
    # the whole regular season for a playoff match, whose result gets a column of
    # its own on the end.
    lastWeekColumn = min(weekOfSeason, crudLogic.regularSeasonWeekCount(yearOfSeason))
    weekColumns = [{'week': weekNumber, 'label': f"W{weekNumber}"} for weekNumber in range(1, lastWeekColumn + 1)]
    if resultWeek != None and resultWeek > weekColumns[-1]['week']:
        weekColumns.append({'week': resultWeek, 'label': shortPlayoffLabels.get(resultWeek, f"W{resultWeek}")})
    for weekColumn in weekColumns:
        weekColumn['isResult'] = weekColumn['week'] == resultWeek
    pageDictionary['matchupWeeks'] = weekColumns

    opponentsByTeamId = {matchupTeam.id: matchupOpponentsByWeek(matchupTeam, yearOfSeason, weekColumns)
        for matchupTeam in [selectedTeam, opponent]}
    seasonStats = crudLogic.getMatchupSeasonStats(yearOfSeason)

    def opponentRow(team, labelled = False, side = None):
        # labelled names the team, for tables mixing both teams; side shades the
        # row to match that team's stat rows.
        return {'team': team if labelled else None, 'side': side, 'labels': opponentsByTeamId[team.id]}

    def sideSections(offenseTeam, defenseTeam):
        # One side of the matchup: offenseTeam's attack against defenseTeam's defense.
        sideTeams = {'offense': offenseTeam, 'defense': defenseTeam}
        side = []
        for sectionSetup in categorySetup:
            if sectionSetup['kind'] == 'team':
                sectionTeam = sideTeams[sectionSetup['side']]
                side.append({'kind': 'team', 'title': f"{sectionTeam.abbreviation} {sectionSetup['title']}", 'team': sectionTeam,
                    'opponentRows': [opponentRow(sectionTeam)],
                    'rows': matchupTeamStatRows([(sectionTeam, metricKey) for metricKey in sectionSetup['metrics']],
                        seasonStats, yearOfSeason, throughWeek, weekColumns, resultWeek)})
            elif sectionSetup['kind'] == 'paired':
                side.append({'kind': 'team', 'title': f"{offenseTeam.abbreviation} {sectionSetup['title']}", 'team': offenseTeam,
                    'opponentRows': [opponentRow(offenseTeam, labelled = True, side = 'offense'),
                        opponentRow(defenseTeam, labelled = True, side = 'defense')]
                        if sectionSetup.get('opponents', True) else [],
                    'rows': matchupTeamStatRows([(sideTeams[rowSide], metricKey, rowSide) for rowSide, metricKey in sectionSetup['rows']],
                        seasonStats, yearOfSeason, throughWeek, weekColumns, resultWeek, labelWithTeam = True)})
            else:
                side.append({'kind': 'player', 'title': f"{offenseTeam.abbreviation} {sectionSetup['title']}", 'team': offenseTeam,
                    'statLabel': sectionSetup['statLabel'], 'showPosition': sectionSetup.get('showPosition', False),
                    'opponentRows': [opponentRow(offenseTeam)],
                    # Stats with a sportsbook prop get a Line column for this game.
                    'lineColumn': tuple(sectionSetup['statKeys']) in propBoard.PROP_TYPE_BY_STAT_KEYS,
                    'rows': matchupPlayerRows(offenseTeam, yearOfSeason, sectionSetup['statKeys'], throughWeek, weekColumns, resultWeek, sectionSetup['count'], weekOfSeason)})
        return side

    sections = sideSections(selectedTeam, opponent) + [{'kind': 'split'}] + sideSections(opponent, selectedTeam)
    pageDictionary['sections'] = sections

    return render(request, 'nfl/matchup.html', pageDictionary)

def getProps(request):
    # Props page: one prop type's lines for a week, each against the player's recent
    # games, plus how the lean has done across the season.
    pageDictionary = {
        'propStats': [(propTypeId, label) for propTypeId, label, statKeys, edgeFloor in propBoard.PROP_STATS],
        'recentGameChoices': propBoard.RECENT_GAME_CHOICES,
    }
    seasons = sorted(set(playerPropLine.objects.values_list('nflMatch__yearOfSeason', flat = True)), reverse = True)
    pageDictionary['seasons'] = seasons
    if not seasons:
        return render(request, 'nfl/props.html', pageDictionary)

    def intParam(name, default, allowed):
        try:
            value = int(request.GET.get(name, default))
        except (TypeError, ValueError):
            return default
        return value if value in allowed else default

    currentSeason = crudLogic.currentSeasonYear()
    yearOfSeason = intParam('season', currentSeason if currentSeason in seasons else seasons[0], seasons)
    weeksWithLines = sorted(set(playerPropLine.objects.filter(nflMatch__yearOfSeason = yearOfSeason)
                                .values_list('nflMatch__weekOfSeason', flat = True)))
    # This week if its props are up, otherwise the latest week that has any.
    upcomingWeek = propLines.currentWeek(yearOfSeason)
    defaultWeek = upcomingWeek if upcomingWeek in weeksWithLines else weeksWithLines[-1]
    weekOfSeason = intParam('week', defaultWeek, weeksWithLines)
    propTypeId = intParam('prop', propBoard.PROP_STATS[0][0], propBoard.PROP_STATS_BY_ID)
    recentGames = intParam('games', propBoard.DEFAULT_RECENT_GAMES, propBoard.RECENT_GAME_CHOICES)
    # A game narrows the table to the props of both its teams.
    gameChoices = propBoard.weekGameChoices(yearOfSeason, weekOfSeason)
    gameLabels = dict(gameChoices)
    selectedGame = intParam('game', None, gameLabels)

    weekLabels = dict(weeksOnPage_Helper())
    pageDictionary.update({
        'selectedSeason': yearOfSeason,
        'selectedWeek': weekOfSeason,
        'selectedProp': propTypeId,
        'selectedGames': recentGames,
        'selectedGame': selectedGame,
        'gameChoices': gameChoices,
        'selectedGameLabel': gameLabels.get(selectedGame),
        'weeks': [(week, weekLabels.get(week, week) if week > 18 else week) for week in weeksWithLines],
        'weekLabel': ("Week " + str(weekOfSeason)) if weekOfSeason <= 18 else weekLabels.get(weekOfSeason, "Week " + str(weekOfSeason)),
        'previousWeek': max([week for week in weeksWithLines if week < weekOfSeason], default = None),
        'nextWeek': min([week for week in weeksWithLines if week > weekOfSeason], default = None),
        'board': propBoard.buildPropBoard(yearOfSeason, weekOfSeason, propTypeId, recentGames, selectedGame),
        'breakEvenRate': 110 / 210,
    })
    sportsbooks = sorted(set(playerPropLine.objects.filter(nflMatch__yearOfSeason = yearOfSeason, nflMatch__weekOfSeason = weekOfSeason)
                             .values_list('sportsbook', flat = True)))
    pageDictionary['sportsbooks'] = ", ".join(sportsbooks)
    return render(request, 'nfl/props.html', pageDictionary)

def getTouchdownsByWeek(request):
    yearsOnPage = yearsOnPage_Helper()
    weeksOnPage = weeksOnPage_Helper()

    pageDictionary = {}
    pageDictionary['years'] = yearsOnPage
    pageDictionary['weeks'] = weeksOnPage

    # Before anything is picked, preselect the latest week played in the newest season
    latestPlayedMatch = nflMatch.objects.filter(
        yearOfSeason=yearsOnPage[0],
        weekOfSeason__gte=1,
        completed=True
    ).order_by('-weekOfSeason').first()
    pageDictionary['weekOfSeason'] = latestPlayedMatch.weekOfSeason if latestPlayedMatch else 1

    if request.method == 'GET':
        if 'season' in request.GET and 'week' in request.GET:
            inputReq = request.GET
            yearOfSeason = inputReq['season'].strip()
            weekOfSeason = int(inputReq['week'].strip())

            # Earlier kickoff windows first; games in the same window keep a stable order
            weekMatches = nflMatch.objects.filter(
                yearOfSeason=yearOfSeason,
                weekOfSeason=weekOfSeason
            ).order_by('datePlayed', 'espnId')

            teamsByEspnId = {team.espnId: team for team in nflTeam.objects.all()}

            touchdownData = []
            for match in weekMatches:
                awayTeam = teamsByEspnId[match.awayTeamEspnId]
                homeTeam = teamsByEspnId[match.homeTeamEspnId]

                # Keep opponents next to each other: away team's TDs, then the home team's
                for team, opponent, isHome in ((awayTeam, homeTeam, False), (homeTeam, awayTeam, True)):
                    teamTds = extractTouchdownsFromMatch(match, team, opponent, isHome)
                    teamTds = sorted(teamTds, key=lambda x: (
                        x['quarter'] if x['quarter'] else 'Z',
                        -x['secondsRemainingInPeriod'] if 'secondsRemainingInPeriod' in x and x['secondsRemainingInPeriod'] else 0
                    ))
                    touchdownData.extend(teamTds)

            pageDictionary['touchdowns'] = touchdownData
            pageDictionary['totalTouchdowns'] = len(touchdownData)
            pageDictionary['positionTouchdowns'] = calculateTouchdownsByPosition(touchdownData)
            pageDictionary['yearOfSeason'] = yearOfSeason
            pageDictionary['weekOfSeason'] = weekOfSeason
            pageDictionary['weekLoaded'] = True

            return render(request, 'nfl/touchdownsByWeek.html', pageDictionary)

    return render(request, 'nfl/touchdownsByWeek.html', pageDictionary)

def extractTouchdownsFromMatch(match, team, opponent, isHome):
    """
    Extract all touchdowns scored by a team in a match
    Returns list of touchdown dictionaries
    """
    touchdowns = []
    
    # Offensive TDs (rushing and passing)
    offensive_tds = playByPlay.objects.filter(
        nflMatch=match,
        teamOnOffense=team,
        scoringPlay=True,
        offenseScored=True,
        pointsScored__gte=6
    ).exclude(playType__in=[5, 6, 7, 8, 9, 10, 11, 12])  # Exclude PAT and 2PT conversions
    
    for play in offensive_tds:
        td = createTouchdownDict(play, match, team, opponent, isHome, 'Offensive')
        touchdowns.append(td)
    
    # Defensive/Special Teams TDs
    # For defensive TDs, the teamOnOffense is the OPPONENT (they had the ball)
    # and offenseScored should be False (because the DEFENSE scored)
    defensive_scoring_plays = [16, 19, 20, 21, 25, 27, 41]
    
    defensive_tds = playByPlay.objects.filter(
        nflMatch=match,
        teamOnOffense=opponent,  # OPPONENT had the ball
        scoringPlay=True,
        offenseScored=False,  # But DEFENSE scored
        playType__in=defensive_scoring_plays
    )
    
    for play in defensive_tds:
        td = createTouchdownDict(play, match, team, opponent, isHome, 'Defensive')
        touchdowns.append(td)
    
    # For return TDs
    punt_return_td_drives = driveOfPlay.objects.filter(
        nflMatch=match,
        teamOnOffense=opponent,
        driveResult__in=[21]  # PUNT RETURN TD
    )
    kickoff_return_td_drives = driveOfPlay.objects.filter(
        nflMatch=match,
        teamOnOffense=opponent,
        driveResult__in=[1],  # PUNT RETURN TD
        numberOffensivePlays=0
    )
    return_td_drives = []
    return_td_drives.extend(punt_return_td_drives)
    return_td_drives.extend(kickoff_return_td_drives)

    
    for drive in return_td_drives:
        # Find the scoring play in this drive
        scoring_play = playByPlay.objects.filter(
            driveOfPlay=drive,
            scoringPlay=True
        ).first()
        
        if scoring_play:
            td = createTouchdownDict(scoring_play, match, team, opponent, isHome, 'Return')
            touchdowns.append(td)
    
    all_scoring_plays = playByPlay.objects.filter(
        nflMatch=match,
        scoringPlay=True,
        pointsScored__gte=6
    ).exclude(playType__in=[5, 6, 7, 8, 9, 10, 11, 12])

    print(f"\n=== All scoring plays for {team.abbreviation} vs {opponent.abbreviation} ===")
    for play in all_scoring_plays:
        print(f"Play {play.espnId}: Type={play.playType}, TeamOnOffense={play.teamOnOffense.abbreviation}, "
            f"OffenseScored={play.offenseScored}, Points={play.pointsScored}")

    print(f"\n=== All TDs for {team.abbreviation} vs {opponent.abbreviation} ===")
    for play in touchdowns:
        print(f"Play {play['espnId']}: Type={play['playType']}, TD Type={play['tdType']}, TeamOnOffense={play['teamOnOffense']}, "
            f"Off_Scored={play['offenseScored']}, Points={play['pointsScored']}, Desc={play['description']}")
    
    return touchdowns

def createTouchdownDict(play, match, team, opponent, isHome, td_type):
    """
    Create a standardized touchdown dictionary
    """
    play_url = f'http://sports.core.api.espn.com/v2/sports/football/leagues/nfl/events/{match.espnId}/competitions/{match.espnId}/plays/{play.espnId}?lang=en&region=us'
    
    td = {
        'url': play_url,
        'week': match.weekOfSeason,
        'date': match.datePlayed,
        'matchEspnId': match.espnId,
        'espnId': play.espnId,
        'team': team.abbreviation,
        'opponent': opponent.abbreviation,
        'homeAway': 'Home' if isHome else 'Away',
        'teamOnOffense': play.teamOnOffense.abbreviation,
        'offenseScored': play.offenseScored,
        'quarter': play.quarter,
        'time': play.displayClockTime,
        'secondsRemainingInPeriod': play.secondsRemainingInPeriod,
        'playType': play.get_playType_display(),
        'tdType': td_type,  # 'Offensive', 'Defensive', or 'Return'
        'description': play.playDescription[:200] if play.playDescription else 'N/A',
        'yardsOnPlay': play.yardsOnPlay,
        'pointsScored': play.pointsScored,
        'down': play.playDown,
        'scorer': None,
        'scorerPosition': None,
        'passer': None,
    }
    
    # Get scorer information based on TD type
    if td_type == 'Offensive':
        # Check for rushing TD
        rusher = rusherStatSplit.objects.filter(play=play, rushingTdScored=True).first()
        if rusher:
            td['scorer'] = rusher.player.name
            td['scorerPosition'] = rusher.player.get_playerPosition_display()
        
        # Check for receiving TD
        receiver = receiverStatSplit.objects.filter(play=play, receivingTdScored=True).first()
        if receiver:
            td['scorer'] = receiver.player.name
            td['scorerPosition'] = receiver.player.get_playerPosition_display()
            
            # Get the passer
            passer = passerStatSplit.objects.filter(play=play, passingTdScored=True).first()
            if passer:
                td['passer'] = passer.player.name
    
    elif td_type in ['Defensive', 'Return']:
        # Check for returner
        returner = returnerStatSplit.objects.filter(play=play).first()
        if returner:
            td['scorer'] = returner.player.name
            if play.playType == 24 or play.playType == 26:
                td['scorerPosition'] = "ST"
            else:
                td['scorerPosition'] = returner.player.get_playerPosition_display()
    
    # Fallback to description parsing
    if not td['scorer'] and play.playDescription:
        td['scorer'] = extractPlayerFromDescription(play.playDescription, 'touchdown')
    
    return td

def calculatePlayerTouchdowns(touchdown_list):
    """
    Calculate touchdown statistics by player
    """
    playerTouchdowns = {}
    
    for td in touchdown_list:
        if td['scorer'] and td['scorer'] != 'Unknown':
            if td['scorer'] not in playerTouchdowns:
                playerTouchdowns[td['scorer']] = {
                    'rushing': 0,
                    'receiving': 0,
                    'defensive': 0,
                    'return': 0,
                    'total': 0,
                    'position': td.get('scorerPosition', '-')
                }
            
            if td['tdType'] == 'Offensive':
                if 'RUSH' in td['playType']:
                    playerTouchdowns[td['scorer']]['rushing'] += 1
                elif 'PASS' in td['playType']:
                    playerTouchdowns[td['scorer']]['receiving'] += 1
            elif td['tdType'] == 'Defensive':
                playerTouchdowns[td['scorer']]['defensive'] += 1
            elif td['tdType'] == 'Return':
                playerTouchdowns[td['scorer']]['return'] += 1
            
            playerTouchdowns[td['scorer']]['total'] += 1
    
    # Sort by total touchdowns
    return sorted(playerTouchdowns.items(), key=lambda x: x[1]['total'], reverse=True)

def calculateTouchdownsByPosition(touchdown_list):
    """
    Calculate touchdown statistics by position group
    """
    positionTouchdowns = {}
    
    # Define position groups
    position_groups = {
        'QB': 'QB',
        'RB': 'RB', 'FB': 'RB',
        'WR': 'WR',
        'TE': 'TE',
        'OL': 'OL', 'C': 'OL', 'G': 'OL', 'T': 'OL',
        'DL': 'DL', 'DE': 'DL', 'DT': 'DL', 'NT': 'DL',
        'LB': 'LB', 'ILB': 'LB', 'OLB': 'LB', 'MLB': 'LB',
        'CB': 'CB', 'DB': 'CB',
        'S': 'S', 'SS': 'S', 'FS': 'S',
        'ST': 'ST',  # Special Teams
        'K': 'K',
        'P': 'P'
    }
    
    for td in touchdown_list:
        if td['scorer'] and td['scorer'] != 'Unknown':
            position = td.get('scorerPosition', '-')
            
            # Map to position group
            pos_group = position_groups.get(position, position)
            
            if pos_group not in positionTouchdowns:
                positionTouchdowns[pos_group] = {
                    'rushing': 0,
                    'receiving': 0,
                    'defensive': 0,
                    'return': 0,
                    'total': 0
                }
            
            if td['tdType'] == 'Offensive':
                if 'RUSH' in td['playType']:
                    positionTouchdowns[pos_group]['rushing'] += 1
                elif 'PASS' in td['playType']:
                    positionTouchdowns[pos_group]['receiving'] += 1
            elif td['tdType'] == 'Defensive':
                positionTouchdowns[pos_group]['defensive'] += 1
            elif td['tdType'] == 'Return':
                positionTouchdowns[pos_group]['return'] += 1
            
            positionTouchdowns[pos_group]['total'] += 1
    
    # Sort by total touchdowns
    return sorted(positionTouchdowns.items(), key=lambda x: x[1]['total'], reverse=True)

def extractPlayerFromDescription(description, keyword='touchdown'):
    """
    Extract player name from play description
    """
    import re
    
    # Common patterns for touchdowns
    patterns = [
        r'([A-Z]\.\w+)\s+\d+\s+[Yy]d\s+[Rr]un',  # J.Conner 1 Yd Run
        r'([A-Z]\.\w+)\s+\d+\s+[Yy]ard',  # J.Conner 1 yard
        r'([A-Z]\.\w+)\s+rush',  # J.Conner rush
        r'pass.*?to\s+([A-Z]\.\w+)',  # pass to M.Harrison
        r'([A-Z]\.\w+)\s+pass',  # K.Murray pass
    ]
    
    for pattern in patterns:
        match = re.search(pattern, description)
        if match:
            return match.group(1)
    
    return None

def weeksOnPage_Helper():
    weeksOnPage = []
    for w in range(1,19):
        weeksOnPage.append([w, w])
    weeksOnPage.append([19, "Wildcard Weekend"])
    weeksOnPage.append([20, "Divisional Round"])
    weeksOnPage.append([21, "Conference Championship"])
    weeksOnPage.append([22, "Super Bowl"])

    return weeksOnPage

def yearsOnPage_Helper():
    yearsOnPage = []
    for y in range(2026, 2016, -1):
        yearsOnPage.append(y)
    
    return yearsOnPage        
    



