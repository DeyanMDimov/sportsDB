from nfl_db import models, players, businessLogic
from nfl_db.models import nflTeam, nflMatch, teamMatchPerformance, driveOfPlay, playByPlay, player, playerTeamTenure, playerMatchPerformance, playerMatchOffense, playerMatchDefense, playerWeekStatus, playerMatchUsage, playerInjuryReport, matchDepthChartEntry
from nfl_db.models import rusherStatSplit, receiverStatSplit, returnerStatSplit, passerStatSplit
from django.db import IntegrityError, transaction
from django.db.models import Q, Sum, Count
from django.utils import timezone as djangoTimezone
from collections import namedtuple
from datetime import datetime, date, time, timezone, timedelta
from zoneinfo import ZoneInfo

import json, re, requests, traceback
import time as clock

def processGameData(gameData, weekOfSeason, yearOfSeason):
    exceptionCollection = []

    matchEspnId = gameData['id']
    dateOfGameFromApi = gameData['date']
    dateOfGame = datetime.fromisoformat(dateOfGameFromApi.replace("Z", ":00"))

    homeTeamEspnId = gameData['competitions'][0]['competitors'][0]['id']
    awayTeamEspnId = gameData['competitions'][0]['competitors'][1]['id']
    homeTeamAbbr = nflTeam.objects.get(espnId = homeTeamEspnId).abbreviation
    awayTeamAbbr = nflTeam.objects.get(espnId = awayTeamEspnId).abbreviation
    
    print()
    print("Processing " + homeTeamAbbr + " vs. " + awayTeamAbbr)

    gameStatusUrl = gameData['competitions'][0]['status']['$ref']
    gameStatusResponse = requests.get(gameStatusUrl)
    gameStatus = gameStatusResponse.json()

    gameCompleted = (gameStatus['type']['completed'] == True)
    gameOvertime = ("OT" in gameStatus['type']['detail']) 

    try:
        oddsUrl = gameData['competitions'][0]['odds']['$ref']
        oddsResponse = requests.get(oddsUrl)
        oddsData = oddsResponse.json()
    except:
        oddsData = None
        print("No odds available yet.")


    

    existingMatch = None
    existingHomeTeamPerf = None
    existingAwayTeamPerf = None

    try:
        existingMatch = nflMatch.objects.get(espnId = matchEspnId)
    except Exception as e:
        print("Match ID: " + str(matchEspnId))
        print("Home Team ID: " + str(homeTeamEspnId))
        print(e)

    try:
        existingHomeTeamPerf = teamMatchPerformance.objects.get(matchEspnId = matchEspnId, teamEspnId = homeTeamEspnId)
    except Exception as e:
        print("Match ID: " + str(matchEspnId))
        print("Home Team ID: " + str(homeTeamEspnId))
        print(e)

    try:    
        existingAwayTeamPerf = teamMatchPerformance.objects.get(matchEspnId = matchEspnId, teamEspnId = awayTeamEspnId)
    except Exception as e:
        print("Match ID: " + str(matchEspnId))
        print("Away Team ID: " + str(awayTeamEspnId))
        print(e)                        

    if datetime.now()<dateOfGame or gameCompleted==False:
        createOrUpdateScheduledNflMatch(existingMatch, gameData, oddsData, str(weekOfSeason), str(yearOfSeason))

    else:
        homeTeamStatsUrl = gameData['competitions'][0]['competitors'][0]['statistics']['$ref']
        homeTeamStatsResponse = requests.get(homeTeamStatsUrl)
        homeTeamStats = homeTeamStatsResponse.json()

        homeTeamScoreUrl = gameData['competitions'][0]['competitors'][0]['score']['$ref']
        homeTeamScoreResponse = requests.get(homeTeamScoreUrl)
        homeTeamScore = homeTeamScoreResponse.json()

        awayTeamStatsUrl = gameData['competitions'][0]['competitors'][1]['statistics']['$ref']
        awayTeamStatsResponse = requests.get(awayTeamStatsUrl)
        awayTeamStats = awayTeamStatsResponse.json()
        
        awayTeamScoreUrl = gameData['competitions'][0]['competitors'][1]['score']['$ref']
        awayTeamScoreResponse = requests.get(awayTeamScoreUrl)
        awayTeamScore = awayTeamScoreResponse.json()

        drivesDataUrl = gameData['competitions'][0]['drives']['$ref']
        drivesData = drivesDataObj(drivesDataUrl)
        #print(f'Drives URL: {drivesDataUrl}')
        playsDataUrl = gameData['competitions'][0]['details']['$ref']
        playsDataResponse = requests.get(playsDataUrl)
        #print(f'Plays URL: {playsDataUrl}')
        playsData = playsDataResponse.json()

        playByPlayOfGame = playByPlayData(playsData)
        
        pagesOfPlaysData = playsData['pageCount']
        if pagesOfPlaysData > 1:
            for page in range(2, pagesOfPlaysData+1):
                multiPagePlaysDataUrl = playsDataUrl+"&page="+str(page)
                pagePlaysDataResponse = requests.get(multiPagePlaysDataUrl)
                pagePlaysData = pagePlaysDataResponse.json()
                playByPlayOfGame.addJSON(pagePlaysData)
        
        try:
            matchData = createOrUpdateFinishedNflMatch(existingMatch, gameData, gameCompleted, gameOvertime, homeTeamScore, homeTeamStats, awayTeamScore, awayTeamStats, oddsData, playsData, drivesData, str(weekOfSeason), str(yearOfSeason))
        except Exception as e:
            matchData = nflMatch.objects.get(espnId = matchEspnId)
            print("There was an exception")
            game_exception = []
            if len(e.args) > 1:
                game_exception.append("There were multiple exceptions when pulling game " + str(matchEspnId) + " from week " + str(weekOfSeason) + " of year " + str(yearOfSeason) + ".")
                print("Multiple exceptions in one game")
                game_exception.append(e.args[0][0][0])
                game_exception.append(e.args[0][0][1])
            else:
                game_exception.append("There was an exception when pulling game " + str(matchEspnId) + " from week " + str(weekOfSeason) + " of year " + str(yearOfSeason) + ".")
                game_exception.append(e.args[0][0][0])
                game_exception.append(e.args[0][0][1])
                game_exception.append(matchEspnId)
            exceptionCollection.append(game_exception)

 
        try:
            createOrUpdateTeamMatchPerformance(existingHomeTeamPerf, homeTeamScore, homeTeamStats, matchData.espnId, matchData.homeTeamEspnId, matchData.awayTeamEspnId, awayTeamStats, playsData, playByPlayOfGame, drivesData, seasonWeek=str(weekOfSeason), seasonYear=str(yearOfSeason))                        
        except Exception as e: 
            print("Problem with creating home team Match performance")
            game_exception = []
            game_exception.append("There was an exception when pulling game " + str(matchEspnId) + " from week " + str(weekOfSeason) + " of year " + str(yearOfSeason) + ".")
            game_exception.append(e.args[0][0][0])
            game_exception.append(e.args[0][0][1])
            game_exception.append(str(matchEspnId)+str(homeTeamEspnId))
            exceptionCollection.append(game_exception)
            
        try:
            createOrUpdateTeamMatchPerformance(existingAwayTeamPerf, awayTeamScore, awayTeamStats, matchData.espnId, matchData.awayTeamEspnId, matchData.homeTeamEspnId, homeTeamStats, playsData, playByPlayOfGame, drivesData, seasonWeek=str(weekOfSeason), seasonYear=str(yearOfSeason))    
        except Exception as e:
            print("Problem with creating away team Match performance")
            game_exception = []
            game_exception.append("There was an exception when pulling game " + str(matchEspnId) + " from week " + str(weekOfSeason) + " of year " + str(yearOfSeason) + ".")
            game_exception.append(e.args[0][0][0])
            game_exception.append(e.args[0][0][1])
            game_exception.append(str(matchEspnId)+str(awayTeamEspnId))
            exceptionCollection.append(game_exception)

        # Stored model results for later weeks were built from this match's old data.
        businessLogic.invalidateModelResults(yearOfSeason, weekOfSeason)
        
        print("Completed.")    

        if len(exceptionCollection) > 0:
            raise Exception(exceptionCollection)

def extractOddsFromItems(oddsData):
    """Pull spread / over-under / moneylines out of ESPN's odds response.

    ESPN returns one or more sportsbook 'items' (ESPN BET, DraftKings, ...), and
    which book shows up changes year to year. The field names never move, so we
    take the first item that actually has each field instead of filtering by
    provider name or season. Returns None for anything genuinely missing, which
    is distinct from a real 0 (a pick'em spread / even money).
    """
    items = oddsData.get('items', []) if oddsData else []
    odds = {'spread': None, 'overUnder': None, 'homeML': None, 'awayML': None}
    for item in items:
        if odds['spread'] is None and 'spread' in item:
            odds['spread'] = item['spread']
        if odds['overUnder'] is None and 'overUnder' in item:
            odds['overUnder'] = item['overUnder']
        if odds['homeML'] is None and item.get('homeTeamOdds', {}).get('moneyLine') is not None:
            odds['homeML'] = item['homeTeamOdds']['moneyLine']
        if odds['awayML'] is None and item.get('awayTeamOdds', {}).get('moneyLine') is not None:
            odds['awayML'] = item['awayTeamOdds']['moneyLine']
    return odds

def parseBookLine(value, isTotal):
    """A spread or total from ESPN's open/close odds ('-3.5', '+7', 'PK', '47.5') as a
    float, or None when it isn't one. In 2022-23 ESPN BET's 'close' fields hold the
    odds ('-115') instead of the line, so anything that can't be a line is dropped."""
    if value is None:
        return None
    text = str(value).strip().upper()
    if not isTotal and text in ('PK', 'PICK', 'EVEN'):
        return 0.0
    try:
        number = float(text)
    except ValueError:
        return None
    if number * 2 != round(number * 2):
        return None
    if isTotal:
        return number if 20 <= number <= 90 else None
    return number if abs(number) <= 30 else None

def extractOpenCloseFromItems(oddsData):
    """The opening and closing home spread and total from ESPN's odds response, as
    {'open': {'spread', 'total', 'sportsbook'} or None, 'close': ... or None}. Taken
    from the first sportsbook that has them, leaving out live-odds books. ESPN only
    has these from 2024 on."""
    items = oddsData.get('items', []) if oddsData else []
    found = {'open': None, 'close': None}
    for kind in found:
        for item in items:
            sportsbook = (item.get('provider') or {}).get('name') or ''
            if 'live' in sportsbook.lower():
                continue
            homeSpread = (((item.get('homeTeamOdds') or {}).get(kind) or {}).get('pointSpread') or {}).get('american')
            spread = parseBookLine(homeSpread, False)
            if spread is None:
                awaySpread = parseBookLine((((item.get('awayTeamOdds') or {}).get(kind) or {}).get('pointSpread') or {}).get('american'), False)
                spread = -awaySpread if awaySpread is not None else None
            total = parseBookLine(((item.get(kind) or {}).get('total') or {}).get('american'), True)
            if spread is not None or total is not None:
                found[kind] = {'spread': spread, 'total': total, 'sportsbook': sportsbook}
                break
    return found

def recordLineSnapshots(matchData, oddsData, kickoffText):
    """Keep where the match's line has been (models.nflMatchLineSnapshot): the opening
    line, the line at this pull if the game hasn't kicked off, and the closing line
    once it has. Called by every game pull; never stops one."""
    if not oddsData or not oddsData.get('items'):
        return
    try:
        now = djangoTimezone.now()
        kickoff = datetime.fromisoformat(kickoffText.replace('Z', '+00:00'))
        if kickoff.tzinfo is None:
            kickoff = kickoff.replace(tzinfo = timezone.utc)
        openClose = extractOpenCloseFromItems(oddsData)

        if openClose['open'] is not None:
            # recordedAt stays the first time the opening line was seen.
            openSnapshot, created = models.nflMatchLineSnapshot.objects.get_or_create(
                nflMatch = matchData, kind = 'open',
                defaults = dict(openClose['open'], recordedAt = now))
            if not created:
                for field, value in openClose['open'].items():
                    setattr(openSnapshot, field, value)
                openSnapshot.save()

        if now < kickoff:
            odds = extractOddsFromItems(oddsData)
            if odds['spread'] is not None or odds['overUnder'] is not None:
                sportsbook = next(((item.get('provider') or {}).get('name') or '' for item in oddsData['items'] if 'spread' in item), '')
                models.nflMatchLineSnapshot.objects.create(
                    nflMatch = matchData, kind = 'pull', recordedAt = now, sportsbook = sportsbook,
                    spread = odds['spread'], total = odds['overUnder'])
        elif openClose['close'] is not None:
            models.nflMatchLineSnapshot.objects.update_or_create(
                nflMatch = matchData, kind = 'close',
                defaults = dict(openClose['close'], recordedAt = kickoff))
    except Exception as e:
        print("Couldn't record the line history for match " + str(matchData.espnId) + ": " + repr(e))

def createOrUpdateFinishedNflMatch(nflMatchObject, gameData, gameCompleted, gameOvertime, homeTeamScore, homeTeamStats, awayTeamScore, awayTeamStats, oddsData, playsData, drivesData, weekOfSeason, seasonYear):
    
    exceptionThrown = False
    exceptions = []

    mappedHomeTeamStats = teamStatsJsonMap(homeTeamStats)
    mappedAwayTeamStats = teamStatsJsonMap(awayTeamStats)

    homeTeamAbrv = nflTeam.objects.get(espnId = gameData['competitions'][0]['competitors'][0]['id']).abbreviation
    awayTeamAbrv = nflTeam.objects.get(espnId = gameData['competitions'][0]['competitors'][1]['id']).abbreviation

    homeTeamEspnId = gameData['competitions'][0]['competitors'][0]['id']
    awayTeamEspnId = gameData['competitions'][0]['competitors'][1]['id']


    if nflMatchObject == None:
        matchData = nflMatch.objects.create(
                        espnId = gameData['id'],
                        datePlayed = gameData['date'],
                        homeTeamEspnId = homeTeamEspnId,
                        awayTeamEspnId = awayTeamEspnId,
                        weekOfSeason = weekOfSeason,
                        yearOfSeason = seasonYear,
                        neutralStadium = gameData['competitions'][0]['neutralSite'],
                        playoffs = False,
                        indoorStadium = gameData['competitions'][0]['venue']['indoor'],
                        preseason= True if int(weekOfSeason) < 0 else False,
                    )
        
    else:
        matchData = nflMatchObject
        
    matchData.completed = gameCompleted
    matchData.overtime = gameOvertime
    matchData.homeTeamPoints                = homeTeamScore['value']
    matchData.homeTeamPointsAllowed         = awayTeamScore['value']
    matchData.homeTeamTotalYards            = mappedHomeTeamStats['passing']['totalYards']
    matchData.homeTeamYardsAllowed          = mappedAwayTeamStats['passing']['totalYards']
    matchData.homeTeamRushingYards          = mappedHomeTeamStats['rushing']['rushingYards']
    matchData.homeTeamRushYardsAllowed      = mappedAwayTeamStats['rushing']['rushingYards']
    matchData.homeTeamReceivingYards        = mappedHomeTeamStats['receiving']['receivingYards']
    matchData.homeTeamReceivingYardsAllowed = mappedAwayTeamStats['receiving']['receivingYards']
    matchData.homeTeamGiveaways             = mappedHomeTeamStats['passing']['interceptions'] + mappedHomeTeamStats['general']['fumblesLost']
    matchData.homeTeamTakeaways             = mappedAwayTeamStats['passing']['interceptions'] + mappedHomeTeamStats['general']['fumblesLost']
    matchData.homeTeamRushingTDScored       = mappedHomeTeamStats['scoring']['rushingTouchdowns']
    matchData.homeTeamRushingTDAllowed      = mappedAwayTeamStats['scoring']['rushingTouchdowns']
    matchData.homeTeamReceivingTDScored     = mappedHomeTeamStats['scoring']['receivingTouchdowns']
    matchData.homeTeamReceivingTDAllowed    = mappedAwayTeamStats['scoring']['receivingTouchdowns']
    matchData.homeTeamFGScored              = mappedHomeTeamStats['scoring']['fieldGoals']
    matchData.homeTeamFGAllowed             = mappedAwayTeamStats['scoring']['fieldGoals']
    matchData.homeTeamSpecialTeamsPointsScored  = mappedHomeTeamStats['scoring']['kickExtraPoints']
    matchData.homeTeamDefensePointsScored       = int((mappedHomeTeamStats['defensiveInterceptions']['interceptionTouchdowns']+mappedHomeTeamStats['general']['defensiveFumblesTouchdowns'])*6)
    #awayTeam stuff
    matchData.awayTeamPoints                = awayTeamScore['value']
    matchData.awayTeamPointsAllowed         = homeTeamScore['value']
    matchData.awayTeamTotalYards            = mappedAwayTeamStats['passing']['totalYards']
    matchData.awayTeamYardsAllowed          = mappedHomeTeamStats['passing']['totalYards']
    matchData.awayTeamRushingYards          = mappedAwayTeamStats['rushing']['rushingYards']
    matchData.awayTeamRushYardsAllowed      = mappedHomeTeamStats['rushing']['rushingYards']
    matchData.awayTeamReceivingYards        = mappedAwayTeamStats['receiving']['receivingYards']
    matchData.awayTeamReceivingYardsAllowed = mappedHomeTeamStats['receiving']['receivingYards']
    matchData.awayTeamGiveaways             = mappedAwayTeamStats['passing']['interceptions'] + mappedHomeTeamStats['general']['fumblesLost']
    matchData.awayTeamTakeaways             = mappedHomeTeamStats['passing']['interceptions'] + mappedHomeTeamStats['general']['fumblesLost']
    matchData.awayTeamRushingTDScored       = mappedAwayTeamStats['scoring']['rushingTouchdowns']
    matchData.awayTeamRushingTDAllowed      = mappedHomeTeamStats['scoring']['rushingTouchdowns']
    matchData.awayTeamReceivingTDScored     = mappedAwayTeamStats['scoring']['receivingTouchdowns']
    matchData.awayTeamReceivingTDAllowed    = mappedHomeTeamStats['scoring']['receivingTouchdowns']
    matchData.awayTeamFGScored              = mappedAwayTeamStats['scoring']['fieldGoals']
    matchData.awayTeamFGAllowed             = mappedHomeTeamStats['scoring']['fieldGoals']
    matchData.awayTeamSpecialTeamsPointsScored  = mappedAwayTeamStats['scoring']['kickExtraPoints']
    matchData.awayTeamDefensePointsScored       = int((mappedAwayTeamStats['defensiveInterceptions']['interceptionTouchdowns']+mappedAwayTeamStats['general']['defensiveFumblesTouchdowns'])*6)
   

    theHomeTeam = models.nflTeam.objects.get(espnId=homeTeamEspnId)
    matchData.homeTeam.add(theHomeTeam)

    theAwayTeam = models.nflTeam.objects.get(espnId=awayTeamEspnId)
    matchData.awayTeam.add(theAwayTeam)
        
    if oddsData and oddsData.get('items'):
        odds = extractOddsFromItems(oddsData)
        matchData.matchLineHomeTeam = odds['spread']
        matchData.overUnderLine     = odds['overUnder']
        matchData.homeTeamMoneyLine = odds['homeML']
        matchData.awayTeamMoneyLine = odds['awayML']
        for name, value in odds.items():
            if value is None:
                print("No " + name + " odds found for " + homeTeamAbrv + " vs. " + awayTeamAbrv)
                

    
    exceptions.extend(storeDrives(drivesData, matchData))

    matchData.save()
    recordLineSnapshots(matchData, oddsData, gameData['date'])

    # Raised after the save so the match is stored either way; processGameData
    # reports it and carries on with the team performances.
    if len(exceptions) > 0:
        raise Exception(exceptions)

    return matchData

def storeDrives(drivesData, matchData):
    # Each drive is stored on its own: one ESPN sends something unexpected for
    # used to stop every drive after it being stored, without a word on the page.
    # Returns [[problem, drive JSON], ...] for the drives that couldn't be.
    problems = []
    for drivesPage in drivesData.drivesPages:
        for individualDrive in drivesPage['items']:
            try:
                createDriveOfPlay(individualDrive, matchData)
            except Exception as e:
                tback = traceback.extract_tb(e.__traceback__)
                problem_text = "Line " + str(tback[-1].lineno) + ":" + tback[-1].line
                print("Drives problem ")
                print(problem_text)
                problems.append([problem_text, individualDrive])
    return problems

def teamStatsJsonMap(teamStats):
    teamStatsCategories = teamStats['splits']['categories']
    teamStatsMapped = {}
    for catNum in range(0, len(teamStats['splits']['categories'])):

        teamStatsMapped[teamStatsCategories[catNum]['name']] = {'key': catNum}

        for statNum in range(0, len(teamStatsCategories[catNum]['stats'])):
            teamStatsMapped[teamStatsCategories[catNum]['name']][teamStatsCategories[catNum]['stats'][statNum]['name']] = teamStatsCategories[catNum]['stats'][statNum]['value']
            
    return teamStatsMapped

def createOrUpdateScheduledNflMatch(nflMatchObject, gameData, oddsData, weekOfSeason, seasonYear):

    homeTeamAbrv = nflTeam.objects.get(espnId = gameData['competitions'][0]['competitors'][0]['id']).abbreviation
    awayTeamAbrv = nflTeam.objects.get(espnId = gameData['competitions'][0]['competitors'][1]['id']).abbreviation
    
    if nflMatchObject == None:
        matchData = nflMatch.objects.create(
                        espnId = gameData['id'],
                        datePlayed = gameData['date'],
                        homeTeamEspnId = gameData['competitions'][0]['competitors'][0]['id'],
                        awayTeamEspnId = gameData['competitions'][0]['competitors'][1]['id'],
                        completed = (gameData['competitions'][0]['boxscoreSource']['state'] == "full"),
                        weekOfSeason = weekOfSeason,
                        yearOfSeason = seasonYear,
                        neutralStadium = gameData['competitions'][0]['neutralSite'],
                        playoffs= False,
                        indoorStadium = gameData['competitions'][0]['venue']['indoor'],
                        
                    )
        homeTeamEspnId = gameData['competitions'][0]['competitors'][0]['id']
        awayTeamEspnId = gameData['competitions'][0]['competitors'][1]['id']
        matchData.homeTeam.add(models.nflTeam.objects.get(espnId=homeTeamEspnId))
        matchData.awayTeam.add(models.nflTeam.objects.get(espnId=awayTeamEspnId))
        
        if oddsData and oddsData.get('items'):
            odds = extractOddsFromItems(oddsData)
            matchData.matchLineHomeTeam = odds['spread']
            matchData.overUnderLine     = odds['overUnder']
            matchData.homeTeamMoneyLine = odds['homeML']
            matchData.awayTeamMoneyLine = odds['awayML']
            for name, value in odds.items():
                if value is None:
                    print("No " + name + " odds found for " + homeTeamAbrv + " vs. " + awayTeamAbrv)

        matchData.save()
        recordLineSnapshots(matchData, oddsData, gameData['date'])
    else:
        matchData = nflMatchObject
        if oddsData and oddsData.get('items'):
            odds = extractOddsFromItems(oddsData)
            matchData.matchLineHomeTeam = odds['spread']
            matchData.overUnderLine     = odds['overUnder']
            matchData.homeTeamMoneyLine = odds['homeML']
            matchData.awayTeamMoneyLine = odds['awayML']
            for name, value in odds.items():
                if value is None:
                    print("No " + name + " odds found for " + homeTeamAbrv + " vs. " + awayTeamAbrv)
            print("Over Under: " + str(matchData.overUnderLine))
            print("Home Team ML: " + str(matchData.homeTeamMoneyLine))
            print("Away Team ML: " + str(matchData.awayTeamMoneyLine))
            print("Match Line: " + str(matchData.matchLineHomeTeam))


            matchData.save()   
            recordLineSnapshots(matchData, oddsData, gameData['date'])

    return matchData

def createOrUpdateTeamMatchPerformance(existingTeamPerformance, teamScore, teamStats, matchEspnId, teamId, opponentId, opponentStats, playByPlayData, playByPlayObj, drivesData, seasonWeek, seasonYear):
    exceptions = [] 

    mappedTeamStats = teamStatsJsonMap(teamStats)

    mappedOpponentStats = teamStatsJsonMap(opponentStats)
    
    if existingTeamPerformance == None:
        
        teamPerf = teamMatchPerformance.objects.create(
            matchEspnId     = matchEspnId,
            teamEspnId      = teamId,
            weekOfSeason    = seasonWeek,
            yearOfSeason    = seasonYear,
            #-----general
            totalPointsScored       = teamScore['value'],
            totalTouchdownsScored   = mappedTeamStats['passing']['totalTouchdowns'],
            totalPenalties          = mappedTeamStats['miscellaneous']['totalPenalties'],
            totalPenaltyYards       = mappedTeamStats['miscellaneous']['totalPenaltyYards'],
            #-----offense
            totalYardsGained            = mappedTeamStats['passing']['totalYards'],
            #totalExplosivePlays         = 
            totalGiveaways              = mappedTeamStats['passing']['interceptions'] + mappedTeamStats['general']['fumblesLost'],
            #redZoneAttempts             = 
            #redZoneTDConversions        = 
            #redZoneFumbles              = 
            #redZoneFumblesLost          = 
            #redZoneInterceptions        = 
            #totalOffensePenalties       = 
            #totalOffensePenaltyYards    = 
            #-----offense-passing
            passCompletions             = mappedTeamStats['passing']['completions'],
            passingAttempts             = mappedTeamStats['passing']['passingAttempts'],
            #passPlaysTwentyFivePlus     = 
            totalPassingYards           = mappedTeamStats['receiving']['receivingYards'],
            #qbHitsTaken                 = 
            sacksTaken                  = mappedTeamStats['passing']['sacks'],
            sackYardsLost               = mappedTeamStats['passing']['sackYardsLost'],
            twoPtPassConversions        = mappedTeamStats['passing']['twoPointPassConvs'],
            twoPtPassAttempts           = mappedTeamStats['passing']['twoPtPassAttempts'],
            #-----offense-rushing
            rushingAttempts             = mappedTeamStats['rushing']['rushingAttempts'],
            rushingYards                = mappedTeamStats['rushing']['rushingYards'],
            stuffsTaken                 = mappedOpponentStats['defensive']['stuffs'],
            stuffYardsLost              = mappedOpponentStats['defensive']['stuffYards'],
            #rushingPlaysTenPlus         = 
            twoPtRushConversions        = mappedTeamStats['rushing']['twoPointRushConvs'],
            twoPtRushAttempts           = mappedTeamStats['rushing']['twoPtRushAttempts'],
            totalReceivingYards         = mappedTeamStats['receiving']['receivingYards'],
            receivingYardsAfterCatch    = mappedTeamStats['receiving']['receivingYardsAfterCatch'],
            interceptionsOnOffense      = mappedTeamStats['passing']['interceptions'],
            passingFumbles              = mappedTeamStats['passing']['passingFumbles'],
            passingFumblesLost          = mappedTeamStats['passing']['passingFumblesLost'],
            rushingFumbles              = mappedTeamStats['rushing']['rushingFumbles'],
            rushingFumblesLost          = mappedTeamStats['rushing']['rushingFumblesLost'],
            #-----defense
            # totalPointsAllowed              = 
            # totalYardsAllowedByDefense      = 
            # totalPassYardsAllowed           = 
            # totalRushYardsAllowed           = 
            defensiveTouchdownsScored       = mappedTeamStats['defensive']['defensiveTouchdowns'] + mappedTeamStats['general']['defensiveFumblesTouchdowns'],
            passesBattedDown                = mappedTeamStats['defensive']['passesBattedDown'],
            #qbHits                          = teamStats['splits']['categories'][4]['stats'][13]['value'],
            defenseSacks                    = mappedTeamStats['defensive']['sacks'],
            sackYardsGained                 = mappedTeamStats['defensive']['sackYards'],
            safetiesScored                  = mappedTeamStats['defensive']['safeties'],
            defenseStuffs                   = mappedTeamStats['defensive']['stuffs'],
            defenseInterceptions            = mappedTeamStats['defensiveInterceptions']['interceptions'],
            defenseInterceptionTouchdowns   = mappedTeamStats['defensiveInterceptions']['interceptionTouchdowns'],
            defenseInterceptionYards        = mappedTeamStats['defensiveInterceptions']['interceptionYards'],
            defenseForcedFumbles            = mappedTeamStats['general']['fumblesForced'],
            #defenseFumblesRecovered         = 
            defenseFumbleTouchdowns         = mappedTeamStats['general']['fumblesTouchdowns'],
            #totalDefensePenalties           = 
            #totalDefensePenaltyYards        = 
            #firstDownsByPenaltyGiven        = 
            #-----specialTeams
            #blockedFieldGoals           = 
            # blockedFieldGoalTouchdowns  = mappedTeamStats['defensive']['blockedFieldGoalTouchdowns'],
            #blockedPunts                = 
            #blockedPuntTouchdowns       = mappedTeamStats['defensive']['blockedPuntTouchdowns'],
            #specialTeamsPenalties       = models.SmallIntegerField(null = True, blank = True)
            #specialTeamsPenaltyYards    = models.SmallIntegerField(null = True, blank = True)
            #-----punting
            
            #opponentPinnedInsideTen     = 
            #opponentPinnedInsideFive    = 
            #-----scoring
            passingTouchdowns           = mappedTeamStats['passing']['passingTouchdowns'],
            rushingTouchdowns           = mappedTeamStats['rushing']['rushingTouchdowns'],
            totalTwoPointConvs          = mappedTeamStats['scoring']['totalTwoPointConvs'],
            fieldGoalAttempts           = mappedTeamStats['kicking']['fieldGoalAttempts'],
            fieldGoalsMade              = mappedTeamStats['kicking']['fieldGoalsMade'],
            extraPointAttempts          = mappedTeamStats['kicking']['extraPointAttempts'],
            extraPointsMade             = mappedTeamStats['kicking']['extraPointsMade'],
            #-----down and distance
            firstDowns                  = mappedTeamStats['miscellaneous']['firstDowns'],
            firstDownsRushing           = mappedTeamStats['miscellaneous']['firstDownsRushing'],
            firstDownsPassing           = mappedTeamStats['miscellaneous']['firstDownsPassing'],
            firstDownsByPenalty         = mappedTeamStats['miscellaneous']['firstDownsPenalty'],
            thirdDownAttempts           = mappedTeamStats['miscellaneous']['thirdDownAttempts'],
            thirdDownConvs              = mappedTeamStats['miscellaneous']['thirdDownConvs'],
            fourthDownAttempts          = mappedTeamStats['miscellaneous']['fourthDownAttempts'],
            fourthDownConvs             = mappedTeamStats['miscellaneous']['fourthDownConvs'],
            #drivePinnedInsideTen        = 
            #drivePinnedInsideFive       = 
            # rushPctFirstDown            = models.DecimalField(max_digits = 5, decimal_places = 1, null = True, blank = True)
            # passPctFirstDown            = models.DecimalField(max_digits = 5, decimal_places = 1, null = True, blank = True)
            # completionPctFirstDown      = models.DecimalField(max_digits = 5, decimal_places = 1, null = True, blank = True)
            # rushPctSecondDown           = models.DecimalField(max_digits = 5, decimal_places = 1, null = True, blank = True)
            # passPctSecondDown           = models.DecimalField(max_digits = 5, decimal_places = 1, null = True, blank = True)
            # completionPctSecondDown     = models.DecimalField(max_digits = 5, decimal_places = 1, null = True, blank = True)
            # rushPctThirdDown            = models.DecimalField(max_digits = 5, decimal_places = 1, null = True, blank = True)
            # passPctThirdDown            = models.DecimalField(max_digits = 5, decimal_places = 1, null = True, blank = True)
            # completionPctThirdDown      = models.DecimalField(max_digits = 5, decimal_places = 1, null = True, blank = True)
            #miscellaneous
            twoPtReturns                = mappedTeamStats['defensive']['twoPtReturns'],
            onePtSafetiesMade           = mappedTeamStats['defensive']['onePtSafetiesMade'],
        )
        
        nflMatchInstance = models.nflMatch.objects.get(espnId=matchEspnId)
        associatedTeamObject = models.nflTeam.objects.get(espnId=teamId)
        opponentTeamObject = models.nflTeam.objects.get(espnId=opponentId)
        
        teamPerf.nflMatch.add(nflMatchInstance)
        teamPerf.team.add(associatedTeamObject)
        teamPerf.opponent.add(opponentTeamObject)

        if 'punting' in mappedTeamStats:
            teamPerf.totalPunts = mappedTeamStats['punting']['punts']
        else:
            teamPerf.totalPunts = 0

        if 'blockedPuntTouchdowns' in mappedTeamStats['defensive']:
            teamPerf.blockedPuntTouchdowns = mappedTeamStats['defensive']['blockedPuntTouchdowns']
        else:
            teamPerf.blockedPuntTouchdowns = 0

        if 'blockedFieldGoalTouchdowns' in mappedTeamStats['defensive']:
            teamPerf.blockedFieldGoalTouchdowns  = mappedTeamStats['defensive']['blockedFieldGoalTouchdowns']
        else:
            teamPerf.blockedFieldGoalTouchdowns = 0

        if 'QBHits' in mappedOpponentStats['defensive']:
            teamPerf.qbHitsTaken = mappedOpponentStats['defensive']['QBHits']
        else:
            teamPerf.qbHitsTaken = 0
        


        if associatedTeamObject.espnId == nflMatchInstance.homeTeamEspnId:
            teamPerf.totalPointsAllowed             = nflMatchInstance.awayTeamPoints
            teamPerf.totalPointsAllowedByDefense    = nflMatchInstance.awayTeamPoints-nflMatchInstance.awayTeamDefensePointsScored
            teamPerf.totalYardsAllowedByDefense     = nflMatchInstance.homeTeamYardsAllowed
            teamPerf.totalPassYardsAllowed          = nflMatchInstance.homeTeamReceivingYardsAllowed
            teamPerf.totalRushYardsAllowed          = nflMatchInstance.homeTeamRushYardsAllowed
            teamPerf.totalTakeaways                 = nflMatchInstance.homeTeamTakeaways
            if nflMatchInstance.neutralStadium == True:
                teamPerf.atHome = False
            else:
                teamPerf.atHome = True
        elif associatedTeamObject.espnId == nflMatchInstance.awayTeamEspnId:
            teamPerf.totalPointsAllowed             = nflMatchInstance.homeTeamPoints
            teamPerf.totalPointsAllowedByDefense    = nflMatchInstance.homeTeamPoints-nflMatchInstance.homeTeamDefensePointsScored
            teamPerf.totalYardsAllowedByDefense     = nflMatchInstance.awayTeamYardsAllowed
            teamPerf.totalPassYardsAllowed          = nflMatchInstance.awayTeamReceivingYardsAllowed
            teamPerf.totalRushYardsAllowed          = nflMatchInstance.awayTeamRushYardsAllowed
            teamPerf.totalTakeaways                 = nflMatchInstance.awayTeamTakeaways
            teamPerf.atHome = False

        teamPerf.save()
        #print()
        #print("Team Perf saved. MatchID: " + str(teamPerf.matchEspnId) + " Team ID: " + str(teamPerf.teamEspnId))

    else:
        existingTeamPerformance.matchEspnId     = matchEspnId
        existingTeamPerformance.teamEspnId      = teamId
        existingTeamPerformance.weekOfSeason    = seasonWeek
        existingTeamPerformance.yearOfSeason    = seasonYear
        #-----general
        existingTeamPerformance.totalPointsScored       = teamScore['value']
        existingTeamPerformance.totalTouchdownsScored   = mappedTeamStats['passing']['totalTouchdowns']
        existingTeamPerformance.totalPenalties          = mappedTeamStats['miscellaneous']['totalPenalties']
        existingTeamPerformance.totalPenaltyYards       = mappedTeamStats['miscellaneous']['totalPenaltyYards']

        #-----offense
        existingTeamPerformance.totalYardsGained            = mappedTeamStats['passing']['totalYards']
        #totalExplosivePlays         = 
        existingTeamPerformance.totalGiveaways              = mappedTeamStats['passing']['interceptions'] + mappedTeamStats['general']['fumblesLost']
        #redZoneAttempts             = 
        #redZoneTDConversions        = 
        #redZoneFumbles              = 
        #redZoneFumblesLost          = 
        #redZoneInterceptions        = 
        #totalOffensePenalties       = 
        #totalOffensePenaltyYards    = 
        #-----offense-passing
        existingTeamPerformance.passCompletions             = mappedTeamStats['passing']['completions']
        existingTeamPerformance.passingAttempts             = mappedTeamStats['passing']['passingAttempts']
        #passPlaysTwentyFivePlus     = 
        existingTeamPerformance.totalPassingYards           = mappedTeamStats['receiving']['receivingYards']
        #qbHitsTaken                 = 
        existingTeamPerformance.sacksTaken                  = mappedTeamStats['passing']['sacks']
        existingTeamPerformance.sackYardsLost               = mappedTeamStats['passing']['sackYardsLost']
        existingTeamPerformance.twoPtPassConversions        = mappedTeamStats['passing']['twoPointPassConvs']
        existingTeamPerformance.twoPtPassAttempts           = mappedTeamStats['passing']['twoPtPassAttempts']
        #-----offense-rushing
        existingTeamPerformance.rushingAttempts             = mappedTeamStats['rushing']['rushingAttempts']
        existingTeamPerformance.rushingYards                = mappedTeamStats['rushing']['rushingYards']
        existingTeamPerformance.stuffsTaken                 = mappedOpponentStats['defensive']['stuffs']
        existingTeamPerformance.stuffYardsLost              = mappedOpponentStats['defensive']['stuffYards']
        #rushingPlaysTenPlus         = 
        existingTeamPerformance.twoPtRushConversions        = mappedTeamStats['rushing']['twoPointRushConvs']
        existingTeamPerformance.twoPtRushAttempts           = mappedTeamStats['rushing']['twoPtRushAttempts']
        existingTeamPerformance.totalReceivingYards         = mappedTeamStats['receiving']['receivingYards']
        existingTeamPerformance.receivingYardsAfterCatch    = mappedTeamStats['receiving']['receivingYardsAfterCatch']
        existingTeamPerformance.interceptionsOnOffense      = mappedTeamStats['passing']['interceptions']
        existingTeamPerformance.passingFumbles              = mappedTeamStats['passing']['passingFumbles']
        existingTeamPerformance.passingFumblesLost          = mappedTeamStats['passing']['passingFumblesLost']
        existingTeamPerformance.rushingFumbles              = mappedTeamStats['rushing']['rushingFumbles']
        existingTeamPerformance.rushingFumblesLost          = mappedTeamStats['rushing']['rushingFumblesLost']

        #-----defense
        # totalPointsAllowed              = 
        # totalYardsAllowedByDefense      = 
        # totalPassYardsAllowed           = 
        # totalRushYardsAllowed           = 
        existingTeamPerformance.defensiveTouchdownsScored       = mappedTeamStats['defensive']['defensiveTouchdowns'] + mappedTeamStats['general']['defensiveFumblesTouchdowns']
        existingTeamPerformance.passesBattedDown                = mappedTeamStats['defensive']['passesBattedDown']
        #qbHits                          = teamStats['splits']['categories'][4]['stats'][13]['value'],
        existingTeamPerformance.defenseSacks                    = mappedTeamStats['defensive']['sacks']
        existingTeamPerformance.sackYardsGained                 = mappedTeamStats['defensive']['sackYards']
        existingTeamPerformance.safetiesScored                  = mappedTeamStats['defensive']['safeties']
        existingTeamPerformance.defenseStuffs                   = mappedTeamStats['defensive']['stuffs']
        existingTeamPerformance.defenseInterceptions            = mappedTeamStats['defensiveInterceptions']['interceptions']
        existingTeamPerformance.defenseInterceptionTouchdowns   = mappedTeamStats['defensiveInterceptions']['interceptionTouchdowns']
        existingTeamPerformance.defenseInterceptionYards        = mappedTeamStats['defensiveInterceptions']['interceptionYards']
        existingTeamPerformance.defenseForcedFumbles            = mappedTeamStats['general']['fumblesForced']
        #defenseFumblesRecovered         = 
        existingTeamPerformance.defenseFumbleTouchdowns         = mappedTeamStats['general']['fumblesTouchdowns']
        #totalDefensePenalties           = 
        #totalDefensePenaltyYards        = 
        #firstDownsByPenaltyGiven        = 
        #-----specialTeams
        #blockedFieldGoals           = 
        
        #blockedPunts                = 
        
        #specialTeamsPenalties       = models.SmallIntegerField(null = True, blank = True)
        #specialTeamsPenaltyYards    = models.SmallIntegerField(null = True, blank = True)
        #-----punting
        
        #opponentPinnedInsideTen     = 
        #opponentPinnedInsideFive    = 

        #-----scoring
        existingTeamPerformance.passingTouchdowns           = mappedTeamStats['passing']['passingTouchdowns']
        existingTeamPerformance.rushingTouchdowns           = mappedTeamStats['rushing']['rushingTouchdowns']
        existingTeamPerformance.totalTwoPointConvs          = mappedTeamStats['scoring']['totalTwoPointConvs']
        existingTeamPerformance.fieldGoalAttempts           = mappedTeamStats['kicking']['fieldGoalAttempts']
        existingTeamPerformance.fieldGoalsMade              = mappedTeamStats['kicking']['fieldGoalsMade']
        existingTeamPerformance.extraPointAttempts          = mappedTeamStats['kicking']['extraPointAttempts']
        existingTeamPerformance.extraPointsMade             = mappedTeamStats['kicking']['extraPointsMade']

        #-----down and distance
        existingTeamPerformance.firstDowns                  = mappedTeamStats['miscellaneous']['firstDowns']
        existingTeamPerformance.firstDownsRushing           = mappedTeamStats['miscellaneous']['firstDownsRushing']
        existingTeamPerformance.firstDownsPassing           = mappedTeamStats['miscellaneous']['firstDownsPassing']
        existingTeamPerformance.firstDownsByPenalty         = mappedTeamStats['miscellaneous']['firstDownsPenalty']
        existingTeamPerformance.thirdDownAttempts           = mappedTeamStats['miscellaneous']['thirdDownAttempts']
        existingTeamPerformance.thirdDownConvs              = mappedTeamStats['miscellaneous']['thirdDownConvs']
        existingTeamPerformance.fourthDownAttempts          = mappedTeamStats['miscellaneous']['fourthDownAttempts']
        existingTeamPerformance.fourthDownConvs             = mappedTeamStats['miscellaneous']['fourthDownConvs']

        #drivePinnedInsideTen        = 
        #drivePinnedInsideFive       = 
        # rushPctFirstDown            = models.DecimalField(max_digits = 5, decimal_places = 1, null = True, blank = True)
        # passPctFirstDown            = models.DecimalField(max_digits = 5, decimal_places = 1, null = True, blank = True)
        # completionPctFirstDown      = models.DecimalField(max_digits = 5, decimal_places = 1, null = True, blank = True)
        # rushPctSecondDown           = models.DecimalField(max_digits = 5, decimal_places = 1, null = True, blank = True)
        # passPctSecondDown           = models.DecimalField(max_digits = 5, decimal_places = 1, null = True, blank = True)
        # completionPctSecondDown     = models.DecimalField(max_digits = 5, decimal_places = 1, null = True, blank = True)
        # rushPctThirdDown            = models.DecimalField(max_digits = 5, decimal_places = 1, null = True, blank = True)
        # passPctThirdDown            = models.DecimalField(max_digits = 5, decimal_places = 1, null = True, blank = True)
        # completionPctThirdDown      = models.DecimalField(max_digits = 5, decimal_places = 1, null = True, blank = True)
        #miscellaneous

        if 'twoPtReturns' in mappedTeamStats['defensive']:
            existingTeamPerformance.twoPtReturns                = mappedTeamStats['defensive']['twoPtReturns']
        else:
            existingTeamPerformance.twoPtReturns                = 0

        if 'onePtSafetiesMade' in mappedTeamStats['defensive']:
            existingTeamPerformance.onePtSafetiesMade           = mappedTeamStats['defensive']['onePtSafetiesMade']
        else:
            existingTeamPerformance.onePtSafetiesMade           = 0
        
        
        
        nflMatchInstance = models.nflMatch.objects.get(espnId=matchEspnId)
        associatedTeamObject = models.nflTeam.objects.get(espnId=teamId)
        opponentTeamObject = models.nflTeam.objects.get(espnId=opponentId)
        
        existingTeamPerformance.nflMatch.add(nflMatchInstance)
        existingTeamPerformance.team.add(associatedTeamObject)
        existingTeamPerformance.opponent.add(opponentTeamObject)
    
        if 'punting' in mappedTeamStats:
            existingTeamPerformance.totalPunts = mappedTeamStats['punting']['punts']
        else:
            existingTeamPerformance.totalPunts = 0

        if 'blockedPuntTouchdowns' in mappedTeamStats['defensive']:
            existingTeamPerformance.blockedPuntTouchdowns = mappedTeamStats['defensive']['blockedPuntTouchdowns']
        else:
            existingTeamPerformance.blockedPuntTouchdowns = 0

        if 'blockedFieldGoalTouchdowns' in mappedTeamStats['defensive']:
            existingTeamPerformance.blockedFieldGoalTouchdowns  = mappedTeamStats['defensive']['blockedFieldGoalTouchdowns']
        else:
            existingTeamPerformance.blockedFieldGoalTouchdowns = 0
        
        if 'QBHits' in mappedOpponentStats['defensive']:
            existingTeamPerformance.qbHitsTaken = mappedOpponentStats['defensive']['QBHits']
        else:
            existingTeamPerformance.qbHitsTaken = 0
 
        
        

        
        if associatedTeamObject.espnId == nflMatchInstance.homeTeamEspnId:
            try:

                existingTeamPerformance.totalPointsAllowed             = nflMatchInstance.awayTeamPoints
                existingTeamPerformance.totalPointsAllowedByDefense    = nflMatchInstance.awayTeamPoints-nflMatchInstance.awayTeamDefensePointsScored
                existingTeamPerformance.totalYardsAllowedByDefense     = nflMatchInstance.homeTeamYardsAllowed
                existingTeamPerformance.totalPassYardsAllowed          = nflMatchInstance.homeTeamReceivingYardsAllowed
                existingTeamPerformance.totalRushYardsAllowed          = nflMatchInstance.homeTeamRushYardsAllowed
                existingTeamPerformance.totalTakeaways                 = nflMatchInstance.homeTeamTakeaways
                if nflMatchInstance.neutralStadium == True:
                    existingTeamPerformance.atHome = False
                else:
                    existingTeamPerformance.atHome = True
            except:
                print("This has to be it")
                print(nflMatchInstance.awayTeamPoints)
                print(nflMatchInstance.awayTeamDefensePointsScored)

        elif associatedTeamObject.espnId == nflMatchInstance.awayTeamEspnId:
            existingTeamPerformance.totalPointsAllowed             = nflMatchInstance.homeTeamPoints
            existingTeamPerformance.totalPointsAllowedByDefense    = nflMatchInstance.homeTeamPoints-nflMatchInstance.homeTeamDefensePointsScored
            existingTeamPerformance.totalYardsAllowedByDefense     = nflMatchInstance.awayTeamYardsAllowed
            existingTeamPerformance.totalPassYardsAllowed          = nflMatchInstance.awayTeamReceivingYardsAllowed
            existingTeamPerformance.totalRushYardsAllowed          = nflMatchInstance.awayTeamRushYardsAllowed
            existingTeamPerformance.totalTakeaways                 = nflMatchInstance.awayTeamTakeaways
            existingTeamPerformance.atHome = False
            existingTeamPerformance.save()
        
        #print()
        #print("Team Perf saved. MatchID: " + str(existingTeamPerformance.matchEspnId) + " Team ID: " + str(existingTeamPerformance.teamEspnId))

        teamPerf = existingTeamPerformance

    try:
        captureStatsFromPlayByPlay(playByPlayData, playByPlayObj, teamId, opponentId, teamPerf)
    except Exception as e:
            tback = traceback.extract_tb(e.__traceback__)
            problem_text = "Line " + str(tback[-1].lineno) + ":" + tback[-1].line
            jsonObject = json.dumps(playByPlayData)
            exceptions.append([problem_text, jsonObject])
            raise Exception(exceptions)
        
    try:
        captureStatsFromDrives(drivesData, matchEspnId, teamId, opponentId, teamPerf)
    except Exception as e:
            tback = traceback.extract_tb(e.__traceback__)
            problem_text = "Line " + str(tback[-1].lineno) + ":" + tback[-1].line
            jsonObject = json.dumps(drivesData)
            exceptions.append([problem_text, jsonObject])
            raise Exception(exceptions)

def fillMissingPlayText(playsPage):
    # ESPN sometimes drops a play's full description - an edit after the game can
    # leave only shortText - and everything downstream reads play['text'], so one
    # such play used to stop the rest of the game being stored. The short form is
    # worded differently ("35 Yd Rush", not "for 35 yards"), so what's parsed out
    # of the description can miss on that play, but the play itself is kept.
    for play in playsPage.get('items', []):
        if not play.get('text'):
            play['text'] = play.get('shortText') or play.get('shortAlternativeText') or ""

class playByPlayData:
    playByPlayPages = []

    def __init__(self, playByPlayJSON):
        self.playByPlayPages = []
        self.addJSON(playByPlayJSON)

    def addJSON(self, playByPlayJSON):
        fillMissingPlayText(playByPlayJSON)
        self.playByPlayPages.append(playByPlayJSON)

class drivesDataObj:
    drivesPages = []

    def __init__(self, drivesUrl):
        self.drivesPages = []
        drivesDataResponse = requests.get(drivesUrl)
        drivesJSON = drivesDataResponse.json()

        self.addPage(drivesJSON)
        pagesOfDrivesData = drivesJSON['pageCount']

        if pagesOfDrivesData > 1:
            for page in range(2, pagesOfDrivesData+1):
                multiPageDrivesDataUrl = drivesUrl+"&page="+str(page)
                pageDrivesDataResponse = requests.get(multiPageDrivesDataUrl)
                pageDrivesData = pageDrivesDataResponse.json()
                self.addPage(pageDrivesData)

    def addPage(self, drivesJSON):
        for individualDrive in drivesJSON.get('items', []):
            fillMissingPlayText(individualDrive.get('plays', {}))
        self.drivesPages.append(drivesJSON)

    



def captureStatsFromPlayByPlay(playByPlayData, playByPlayObj, teamId, opponentId, teamPerf):
    
    exceptions = [] 
    
    teamAbbreviation = nflTeam.objects.get(espnId = teamId).abbreviation
    opponentAbbreviation = nflTeam.objects.get(espnId = opponentId).abbreviation

    teamPenaltyText = ("PENALTY on " + teamAbbreviation)
    opponentPenaltyText = ("PENALTY on " + opponentAbbreviation)
    
    teamRushingTenPlus          = 0
    teamPassPlaysTwentyFivePlus = 0
    redZoneFumbles              = 0
    redZoneFumblesLost          = 0
    redZoneInterceptions        = 0
    totalOffensePenalties       = 0
    totalOffensePenaltyYards    = 0
    defenseFumblesRecovered     = 0
    totalDefensePenalties       = 0
    totalDefensePenaltyYards    = 0
    firstDownsByPenaltyGiven    = 0
    
    rushPctFirstDown            = 0.0
    passPctFirstDown            = 0.0
    completionPctFirstDown      = 0.0
    totalFirstDownPlays         = 0
    totalRushOnFirstDown        = 0
    totalPassOnFirstDown        = 0
    totalCompletionsOnFirstDown = 0
    rushPctSecondDown           = 0.0
    passPctSecondDown           = 0.0
    completionPctSecondDown     = 0.0
    totalSecondDownPlays        = 0
    totalRushOnSecondDown        = 0
    totalPassOnSecondDown        = 0
    totalCompletionsOnSecondDown = 0
    rushPctThirdDown            = 0.0
    passPctThirdDown            = 0.0
    completionPctThirdDown      = 0.0
    totalThirdDownPlays         = 0
    totalRushOnThirdDown        = 0
    totalPassOnThirdDown        = 0
    totalCompletionsOnThirdDown = 0

    listOfPlayTypes = []
    playPages = 0
    
  

    playByPlayPage = 0
    playNumberOnPage = 0
    
    try:
        for playByPlayData in playByPlayObj.playByPlayPages:
            for play in playByPlayData['items']:
                if 'type' not in play:
                    if 'Aborted' in play['text']:
                        if play['start']['down'] == 1:
                            totalFirstDownPlays += 1
                        elif play['start']['down'] == 2:
                            totalSecondDownPlays += 1
                        elif play['start']['down'] == 3:
                            totalThirdDownPlays +=1
                else:
                    playType = play['type']['text']
                    if playType not in listOfPlayTypes:
                        listOfPlayTypes.append(playType)

                    teamRefUrl = ""
                    try:
                        teamRefUrl = play['team']['$ref']
                    except(KeyError):
                        continue
                    
                    teamIdString = "teams/"+str(teamId)+"?"
                    


                    if teamIdString in teamRefUrl:
                        if "No Play" in play['text']: 
                            if teamPenaltyText in play['text']:
                                totalOffensePenalties += 1
                                totalOffensePenaltyYards += abs(play['statYardage'])
                                # print(teamAbbreviation + " penalty: " + str(abs(play['statYardage'])))
                            elif teamAbbreviation == "ARI" and "on ARZ" in play['text']:
                                totalOffensePenalties += 1
                                totalOffensePenaltyYards += abs(play['statYardage'])
                                #print(teamAbbreviation + " penalty: " + str(abs(play['statYardage'])))
                        else:
                            if play['start']['down'] == 1:
                                totalFirstDownPlays += 1
                                if(play['type']['text'] == "Rush"):
                                    totalRushOnFirstDown += 1
                                elif (play['type']['text'] == "Pass Reception"):
                                    totalPassOnFirstDown += 1
                                    totalCompletionsOnFirstDown += 1
                                elif (play['type']['text'] == "Pass Incompletion") or (play['type']['text'] == "Sack") or (play['type']['text'] == "Interception Return Touchdown") or (play['type']['text'] == "Interception Return Touchdown"):
                                    totalPassOnFirstDown += 1
                                
                            elif play['start']['down'] == 2:
                                totalSecondDownPlays += 1
                                if(play['type']['text'] == "Rush"):
                                    totalRushOnSecondDown += 1
                                elif (play['type']['text'] == "Pass Reception"):
                                    totalPassOnSecondDown += 1
                                    totalCompletionsOnSecondDown += 1
                                elif (play['type']['text'] == "Pass Incompletion") or (play['type']['text'] == "Sack") or (play['type']['text'] == "Interception Return Touchdown") or (play['type']['text'] == "Interception Return Touchdown"):
                                    totalPassOnSecondDown += 1
                            
                            elif play['start']['down'] == 3:
                                totalThirdDownPlays +=1
                                if(play['type']['text'] == "Rush"):
                                    totalRushOnThirdDown += 1
                                elif (play['type']['text'] == "Pass Reception"):
                                    totalPassOnThirdDown += 1
                                    totalCompletionsOnThirdDown += 1
                                elif (play['type']['text'] == "Pass Incompletion") or (play['type']['text'] == "Sack") or (play['type']['text'] == "Interception Return Touchdown") or (play['type']['text'] == "Interception Return Touchdown"):
                                    totalPassOnThirdDown += 1



                        

                            # if play['type']['text'] != "Punt" and play['type']['text'] != "Kickoff" and "Field goal" not in play['type']['text']:
                            #     if play['statYardage'] < 0:
                            #         totalOffensePenalties +=1
                            #         totalOffensePenaltyYards += play['statYardage']
                            # elif play['start']['down']
                        if 'Aborted' in play['text']:
                            pass
                        elif(play['type']['text'] == "Rush" and play['statYardage']>=10):
                            if 'PENALTY' not in play['text']: 
                                teamRushingTenPlus += 1
                            # else:
                            #     if str('PENALTY on ' + opponentAbbreviation) in play['text']:
                           
                        elif (play['type']['text'] == "Pass Reception" and play['statYardage']>=25):
                            if 'PENALTY' not in play['text']: 
                                teamPassPlaysTwentyFivePlus += 1
                            

                        if(play['start']['yardsToEndzone'] <= 25):
                            if(play['type']['text'] == "Fumble Recovery (Opponent)" or play['type']['text'] == "Fumble Recovery (Opponent)"):
                                redZoneFumbles += 1
                                redZoneFumblesLost += 1
                            elif(play['type']['text'] == "Fumble Recovery (Own)"):
                                redZoneFumbles += 1
                            elif(play['type']['text'] == "Pass Interception Return" or play['type']['text'] == "Interception Return Touchdown"):
                                redZoneInterceptions += 1
                    
                    else:
                        if "No Play" in play['text'] : 
                            if teamPenaltyText in play['text']:
                                totalDefensePenalties += 1
                                totalDefensePenaltyYards += abs(play['statYardage'])
                        else:
                            if "penalty" in play['text'].lower():
                                if teamPenaltyText in play['text']:
                                    totalDefensePenalties += 1
                                    totalDefensePenaltyYards += abs(play['statYardage'])
                                if play['type']['text'] == "Pass Incompletion" and play['end']['down'] == 1:
                                    firstDownsByPenaltyGiven += 1
                            if play['type']['text'] == "Fumble Recovery (Opponent)":
                                defenseFumblesRecovered += 1
                    playNumberOnPage = playNumberOnPage + 1
            
            playByPlayPage = playByPlayPage + 1
        
    except Exception as e:
        print("Play doesn't have type: Play Page: " + str(playByPlayPage) + " Play Number: " + str(playNumberOnPage))
        raise Exception("Play doesn't have type: Play Page: " + str(playByPlayPage) + " Play Number: " + str(playNumberOnPage))


    # for pt in listOfPlayTypes:
    #     print(pt)

    if(totalFirstDownPlays != 0):
        rushPctFirstDown            = totalRushOnFirstDown/totalFirstDownPlays * 100
        passPctFirstDown            = totalPassOnFirstDown/totalFirstDownPlays * 100
        completionPctFirstDown      = totalCompletionsOnFirstDown/totalFirstDownPlays * 100

    if(totalSecondDownPlays != 0):
        rushPctSecondDown           = totalRushOnSecondDown/totalSecondDownPlays * 100
        passPctSecondDown           = totalPassOnSecondDown/totalSecondDownPlays * 100
        completionPctSecondDown     = totalCompletionsOnThirdDown/totalSecondDownPlays * 100

    if(totalThirdDownPlays != 0):
        rushPctThirdDown            = totalRushOnThirdDown/totalThirdDownPlays * 100
        passPctThirdDown            = totalPassOnThirdDown/totalThirdDownPlays * 100
        completionPctThirdDown      = totalCompletionsOnThirdDown/totalThirdDownPlays * 100
    
    
    teamPerf.rushPctFirstDown           = rushPctFirstDown
    teamPerf.passPctFirstDown           = passPctFirstDown
    teamPerf.completionPctFirstDown     = completionPctFirstDown
    
    teamPerf.rushPctSecondDown          = rushPctSecondDown
    teamPerf.passPctSecondDown          = passPctSecondDown
    teamPerf.completionPctSecondDown    = completionPctSecondDown
    
    teamPerf.rushPctThirdDown           = rushPctThirdDown
    teamPerf.passPctThirdDown           = passPctThirdDown
    teamPerf.completionPctThirdDown     = completionPctThirdDown

    teamPerf.rushingPlaysTenPlus        = teamRushingTenPlus
    teamPerf.passPlaysTwentyFivePlus    = teamPassPlaysTwentyFivePlus
    # An explosive play is one of those two, counted here off the full play feed.
    # The old match-level count only ever read the first page of that feed, so
    # nflMatch.homeTeamExplosivePlays / awayTeamExplosivePlays are no longer used.
    teamPerf.totalExplosivePlays        = teamRushingTenPlus + teamPassPlaysTwentyFivePlus

    teamPerf.totalOffensePenalties      = totalOffensePenalties
    teamPerf.totalOffensePenaltyYards   = totalOffensePenaltyYards
    teamPerf.totalDefensePenalties      = totalDefensePenalties
    teamPerf.totalDefensePenaltyYards   = totalDefensePenaltyYards
    teamPerf.firstDownsByPenaltyGiven   = firstDownsByPenaltyGiven

    teamPerf.defenseFumblesRecovered    = defenseFumblesRecovered

    teamPerf.redZoneFumbles             = redZoneFumbles
    teamPerf.redZoneFumblesLost         = redZoneFumblesLost
    teamPerf.redZoneInterceptions       = redZoneInterceptions

    teamPerf.save()
    
    # except Exception as e:
    #     pass
        # tback = traceback.extract_tb(e.__traceback__)
        # problem_text = "Line " + str(tback[-1].lineno) + ":" + tback[-1].line
        # jsonObject = json.dumps(playByPlayData)
        # exceptions.append([problem_text, jsonObject])
        # raise Exception(exceptions)

def captureStatsFromDrives(drivesData, matchEspnId, teamId, opponentId, teamPerf):
    redZoneAttempts             = 0
    redZoneTDConversions        = 0
    opponentPinnedInsideTen     = 0
    opponentPinnedInsideFive    = 0
    drivePinnedInsideTen        = 0
    drivePinnedInsideFive       = 0

    listOfOffensiveDrives = driveOfPlay.objects.filter(nflMatch__espnId = matchEspnId).filter(teamOnOffense__espnId = teamId)

    for individualDrive in listOfOffensiveDrives:
        if individualDrive.reachedRedZone:
            redZoneAttempts += 1
            if individualDrive.driveResult == 1:
                redZoneTDConversions += 1
        if individualDrive.startOfDriveYardLine <=10:
            drivePinnedInsideTen += 1
            if individualDrive.startOfDriveYardLine <=5:
                drivePinnedInsideFive += 1
    
    listOfDefensiveDrives = driveOfPlay.objects.filter(nflMatch__espnId = matchEspnId).filter(teamOnOffense__espnId = opponentId)
    
    for individualDrive in listOfDefensiveDrives:
        if individualDrive.startOfDriveYardLine <=10:
            opponentPinnedInsideTen += 1
            if individualDrive.startOfDriveYardLine <=5:
                opponentPinnedInsideFive += 1
    
    teamPerf.redZoneAttempts = redZoneAttempts
    teamPerf.redZoneTDConversions = redZoneTDConversions
    teamPerf.opponentPinnedInsideTen = opponentPinnedInsideTen
    teamPerf.opponentPinnedInsideFive = opponentPinnedInsideFive
    teamPerf.drivePinnedInsideTen = drivePinnedInsideTen
    teamPerf.drivePinnedInsideFive = drivePinnedInsideFive

    teamPerf.save()

def createDriveOfPlay (individualDrive, matchData):
    
    try:
        teamOnOffenseUrl = individualDrive['team']['$ref']
    except:
        return
    teamOnOffenseId = checkTeamFromRefUrl(teamOnOffenseUrl)
    offenseTeam = nflTeam.objects.get(espnId = teamOnOffenseId)

    resultOfDrive = setResultOfDrive(individualDrive['result'], matchData.espnId)



    #print("Drive " + str(individualDrive['sequenceNumber']) + ": " + individualDrive['result'] + "     - Recorded Result: " + str(resultOfDrive))


    try:
        addedDrive = driveOfPlay.objects.create(
            espnId = individualDrive['id'],
            sequenceNumber = individualDrive['sequenceNumber'],
            nflMatch = matchData,
            teamOnOffense = offenseTeam,

            timeElapsedInSeconds = individualDrive['timeElapsed']['value'],

            driveResult = resultOfDrive,
            
            startOfDriveYardLine = individualDrive['start']['yardLine'],
            endOfDriveYardLine = individualDrive['end']['yardLine'],
            numberOffensivePlays = individualDrive['offensivePlays'],
            
            reachedRedZone = True if (individualDrive['plays']['items'][-1]['start']['yardLine'] <= 25) else False

        )
    except IntegrityError:
        addedDrive = driveOfPlay.objects.get(espnId = individualDrive['id'])
        
        addedDrive.sequenceNumber = individualDrive['sequenceNumber']
        addedDrive.nflMatch = matchData
        addedDrive.teamOnOffense = offenseTeam

        addedDrive.timeElapsedInSeconds = individualDrive['timeElapsed']['value']
        addedDrive.driveResult = resultOfDrive

        addedDrive.startOfDriveYardLine = individualDrive['start']['yardLine']
        addedDrive.endOfDriveYardLine = individualDrive['end']['yardLine']
        addedDrive.numberOffensivePlays = individualDrive['offensivePlays']
        
        addedDrive.reachedRedZone = True if (individualDrive['plays']['items'][-1]['start']['yardLine'] <= 25) else False
    

    for play in individualDrive['plays']['items']:
        created_play = createPlayByPlay(play, addedDrive.espnId, matchData, offenseTeam)
        if(play['start']['yardsToEndzone'] <= 25):
            addedDrive.reachedRedZone = True
        

    addedDrive.save()

def updateDriveOfPlay ():
    pass

def deleteDriveOfPlay ():
    driveOfPlay.objects.all().delete()
    return "All drives deleted"

def setResultOfDrive(inputResult, matchEspnId = ""):
    def switch(inputResult):
        if str.lower(inputResult) == str.lower("TD"):
            return 1
        elif str.lower(inputResult) == str.lower("FG"):
            return 2
        elif str.lower(inputResult) == str.lower("MISSED FG"):
            return 3
        elif str.lower(inputResult) == str.lower("PUNT"):
            return 4
        elif str.lower(inputResult) == str.lower("PUNT RETURN TD") or str.lower(inputResult) == str.lower("PUNT TD"):
            return 21
        elif str.lower(inputResult) == str.lower("BLOCKED PUNT"):
            return 5
        elif str.lower(inputResult) == str.lower("BLOCKED PUNT TD"):
            return 6
        elif str.lower(inputResult) == str.lower("INT"):
            return 7
        elif str.lower(inputResult) == str.lower("INT TD"):
            return 8
        elif str.lower(inputResult) == str.lower("FUMBLE"):
            return 9
        elif str.lower(inputResult) == str.lower("FUMBLE RETURN TD") or str.lower(inputResult) == str.lower("FUMBLE TD"):
            return 10
        elif str.lower(inputResult) == str.lower("DOWNS"):
            return 12
        elif str.lower(inputResult) == str.lower("END OF HALF"):
            return 13
        elif str.lower(inputResult) == str.lower("END OF GAME"):
            return 14
        elif str.lower(inputResult) == str.lower("SAFETY") or str.lower(inputResult) == str.lower("SF"):
            return 16
        elif str.lower(inputResult) == str.lower("BLOCKED FG TD") : 
            return 18
        elif str.lower(inputResult) == str.lower("BLOCKED FG") or str.lower(inputResult) == str.lower("BLOCKED FG, DOWNS"): 
            return 19
        
        else:
            print("UNEXPECTED DRIVE RESULT - ", inputResult, "Match ID: ", matchEspnId)
            return 17
    
    return switch(inputResult)

def createPlayByPlay (individualPlay, driveEspnId, matchData, offenseTeam):
    playObject = None
    playAlreadyExists = False
    
    try:
        playObject = playByPlay.objects.get(espnId = individualPlay['id'])
    except:
        pass
    
    try:
        playType = setPlayType(individualPlay['type']['text'], individualPlay)
    except:
        print(individualPlay['$ref'])
        playType = setPlayType("Unknown", individualPlay)    
        
    if playType == 40:
        print("playType is other. playText is: " + individualPlay['text'])
   
    try:
        if playObject == None:
            createdPlay = playByPlay.objects.create(
                espnId = individualPlay['id'],
                playType = playType,
                yardsFromEndzone = individualPlay['start']['yardsToEndzone'],
                yardsOnPlay = individualPlay['statYardage'],
                playDown = individualPlay['start']['down'],
                distanceTilFirstDown = individualPlay['start']['distance'],
                scoringPlay = individualPlay['scoringPlay'],
                driveOfPlay = models.driveOfPlay.objects.get(espnId = driveEspnId),
                teamOnOffense = offenseTeam,
                pointsScored = individualPlay['scoreValue'],
                turnover = False,
                penaltyOnPlay = False,
                nflMatch = matchData,
                quarter = individualPlay['period']['number'],
                displayClockTime = individualPlay['clock']['displayValue'],
                secondsRemainingInPeriod = int(individualPlay['clock']['value']),
                playDescription = individualPlay['text'],
                sequenceNumber = individualPlay['sequenceNumber']
            )
        else:
            playAlreadyExists = True
            createdPlay = playObject
            createdPlay.playType = playType
            createdPlay.quarter = individualPlay['period']['number']
            createdPlay.displayClockTime = individualPlay['clock']['displayValue']
            createdPlay.secondsRemainingInPeriod = int(individualPlay['clock']['value'])
            createdPlay.distanceTilFirstDown = int(individualPlay['start']['distance'])
            createdPlay.playDown = int(individualPlay['start']['down'])
            createdPlay.sequenceNumber = int(individualPlay['sequenceNumber'])
            createdPlay.playDescription = individualPlay['text']
            createdPlay.yardsFromEndzone = individualPlay['start']['yardsToEndzone']
            createdPlay.yardsOnPlay = individualPlay['statYardage']
    except Exception as e:
        print("PLAY TYPE EXCEPTION IN PLAY BY PLAY CREATE: " + str(playType))
        print("The Json value: " + individualPlay['type']['text'])
        print(e)
        print(individualPlay['text'])
        raise(e)

    createdPlay.playDirection = playByPlay.directionFromDescription(createdPlay.playType, createdPlay.playDescription)

    if createdPlay.playType in [15, 16, 19, 20]:  # Interception and fumble plays
        createdPlay.turnover = True

    # NEW LOGIC: For scoring plays, determine who actually scored
    if createdPlay.scoringPlay:
        # Get the team that scored from the play's team field
        if 'team' in individualPlay:
            scoring_team_ref = individualPlay['team']['$ref']
            scoring_team_id = checkTeamFromRefUrl(scoring_team_ref)
            
            # Check if the offense scored or defense scored
            if int(scoring_team_id) == offenseTeam.espnId:
                createdPlay.offenseScored = True
            else:
                createdPlay.offenseScored = False
        else:
            # Fallback to old logic if team field doesn't exist
            defensive_scoring_plays = [16, 19, 20, 21, 23, 24, 25, 27, 41]
            if createdPlay.playType in defensive_scoring_plays:
                createdPlay.offenseScored = False
            else:
                createdPlay.offenseScored = True
        
    
    if 'scoringType' in individualPlay:
        if individualPlay['scoringType']['abbreviation'] == "TD":
            try:
                createdPlay.extraPointOutcome = individualPlay['pointAfterAttempt']['text']
            except:
                pass
    
    teamAbbreviation = createdPlay.teamOnOffense.abbreviation
    teamPenaltyText = ("PENALTY on " + teamAbbreviation)
    
    if "No Play" in individualPlay['text']: 
        if teamPenaltyText in individualPlay['text']:
            createdPlay.penaltyOnPlay = True
            createdPlay.penaltyIsOnOffense = True
            createdPlay.yardsGainedOrLostOnPenalty = abs(individualPlay['statYardage'])
        elif teamAbbreviation == "ARI" and "on ARZ" in individualPlay['text']:
            createdPlay.penaltyOnPlay = True
            createdPlay.penaltyIsOnOffense = True
            createdPlay.yardsGainedOrLostOnPenalty = abs(individualPlay['statYardage'])
        else:
            if "penalty" in individualPlay['text'].lower():               
                createdPlay.penaltyOnPlay = True
                createdPlay.penaltyIsOnOffense = False
                createdPlay.yardsGainedOrLostOnPenalty = abs(individualPlay['statYardage'])
    
    createdPlay.save()



    populatePlayStatSplits(createdPlay, individualPlay, matchData.espnId, False)

    return createdPlay

def setPlayType(inputType, indiv_play):
    
    def switch(inputType):
        if str.lower(inputType) == str.lower("Rush") or str.lower(inputType) == str.lower("Rushing Touchdown"):
            return 1
        elif str.lower(inputType) == str.lower("Pass Reception") or str.lower(inputType) == str.lower("Passing Touchdown"):
            return 2
        elif str.lower(inputType) == str.lower("Pass"):
            if indiv_play['statYardage'] > 0:
                return 2
            else:
                return 3
        elif str.lower(inputType) == str.lower("Pass Incompletion"):
            return 3
        elif str.lower(inputType) == str.lower("Sack"):
            return 4
        elif str.lower(inputType) == str.lower("PAT KICK MADE"):
            return 5
        elif str.lower(inputType) == str.lower("PAT KICK MISSED"):
            return 6
        elif str.lower(inputType) == str.lower("2PT CONVERSION SUCCESS RUSH"):
            return 7
        elif str.lower(inputType) == str.lower("2PT CONVERSION SUCCESS PASS"):
            return 8
        elif str.lower(inputType) == str.lower("2PT CONVERSION FAILED RUSH"):
            return 9
        elif str.lower(inputType) == str.lower("2PT CONVERSION FAILED PASS"):
            return 10
        elif str.lower(inputType) == str.lower("2PT CONVERSION SUCCESS OTHER"):
            return 11
        elif str.lower(inputType) == str.lower("2PT CONVERSION FAILED OTHER"):
            return 12
        elif str.lower(inputType) == str.lower("Field Goal Good"):
            return 13
        elif str.lower(inputType) == str.lower("FG KICK MISSED") or str.lower(inputType) == str.lower("Field Goal Missed"):
            return 14
        elif str.lower(inputType) == str.lower("FG KICK Blocked") or str.lower(inputType) == str.lower("Blocked Field Goal") or str.lower(inputType) == str.lower("Blocked Field Goal Touchdown"):
            return 41
        elif str.lower(inputType) == str.lower("INTERCEPTION") or str.lower(inputType) == str.lower("Pass Interception Return"):
            return 15
        elif str.lower(inputType) == str.lower("INTERCEPTION RETURN TOUCHDOWN"):
            return 16
        elif str.lower(inputType) == str.lower("OFFENSIVE FUMBLE RECOVERY") or str.lower(inputType) == str.lower("Fumble Recovery (Own)"):
            return 17
        elif str.lower(inputType) == str.lower("OFFENSIVE FUMBLE RECOVERY TOUCHDOWN"):
            return 18
        elif str.lower(inputType) == str.lower("DEFENSIVE FUMBLE RECOVERY") or str.lower(inputType) == str.lower("Fumble Recovery (Opponent)") or str.lower(inputType) == str.lower("Sack Opp Fumble Recovery"):
            return 19
        elif str.lower(inputType) == str.lower("DEFENSIVE FUMBLE RECOVERY TOUCHDOWN") or str.lower(inputType) == str.lower("Fumble Return Touchdown"):
            return 20
        elif str.lower(inputType) == str.lower("QB FUMBLE (UNCLEAR TYPE) - DEFENSIVE RECOVERY"):
            return 21
        elif str.lower(inputType) == str.lower("QB FUMBLE (UNCLEAR TYPE) - OFFENSIVE RECOVERY"):
            return 22
        elif str.lower(inputType) == str.lower("SAFETY"):
            return 23
        elif str.lower(inputType) == str.lower("PUNT") or str.lower(inputType) == str.lower("Punt Return Touchdown"):
            return 24
        elif str.lower(inputType) == str.lower("Blocked Punt") or str.lower(inputType) == str.lower("Blocked Punt Touchdown"):
            return 25
        elif str.lower(inputType) == str.lower("PUNT MUFFED PUNTING TEAM RECOVERY"):
            return 26
        elif str.lower(inputType) == str.lower("PUNT MUFFED RECEIVING TEAM RECOVERY"):
            return 27
        elif str.lower(inputType) == str.lower("Kickoff Return (Offense)") or str.lower(inputType) == str.lower("Kickoff") or str.lower(inputType) == str.lower("Kickoff Return Touchdown"):
            return 28
        elif str.lower(inputType) == str.lower("KICKOFF RECOVERY KICKING TEAM"): 
            return 29
        elif str.lower(inputType) == str.lower("KNEEL"):
            return 30
        elif str.lower(inputType) == str.lower("SPIKE"):
            return 31
        elif str.lower(inputType) == str.lower("NO PLAY/BLOWN DEAD") or str.lower(inputType) == str.lower("Penalty"):
            return 32
        elif str.lower(inputType) == str.lower("Timeout"):
            return 33
        elif str.lower(inputType) == str.lower("Official Timeout"):
            return 34
        elif str.lower(inputType) == str.lower("End Period"):
            return 35
        elif str.lower(inputType) == str.lower("Two-minute warning") or str.lower(inputType) == str.lower("Two minute warning"):
            return 36
        elif str.lower(inputType) == str.lower("End Of Half"):
            return 37
        elif str.lower(inputType) == str.lower("End Of Game"):
            return 38
        elif str.lower(inputType) == str.lower("End Of Regulation"):
            return 39
        else:
            print("UNEXPECTED PLAY TYPE - ", inputType)
            return 40
        
    return switch(inputType)

def reprocessMatchPlays(match_espn_id):
    """
    Reprocess all plays for a given match to correct scoring flags and update stat splits
    """
    try:
        match = nflMatch.objects.get(espnId=match_espn_id)
        all_plays = playByPlay.objects.filter(nflMatch=match).order_by('sequenceNumber')
        
        plays_updated = 0
        scoring_plays_corrected = 0
        
        print(f"Found {all_plays.count()} plays to reprocess")
        
        for play in all_plays:
            # Update scoring flag if it's a scoring play
            if play.scoringPlay and play.espnId:
                # Fetch the play data from ESPN API to get the correct team
                play_url = f'http://sports.core.api.espn.com/v2/sports/football/leagues/nfl/events/{match_espn_id}/competitions/{match_espn_id}/plays/{play.espnId}?lang=en&region=us'
                
                try:
                    play_response = requests.get(play_url)
                    if play_response.status_code == 200:
                        play_data = play_response.json()
                        
                        old_offense_scored = play.offenseScored
                        
                        # Get the team that scored from the API data
                        if 'team' in play_data:
                            scoring_team_ref = play_data['team']['$ref']
                            scoring_team_id = checkTeamFromRefUrl(scoring_team_ref)
                            scoring_team = nflTeam.objects.get(espnId=scoring_team_id)

                            # Check if the offense scored or defense scored
                            if int(scoring_team_id) == play.teamOnOffense.espnId:
                                play.offenseScored = True
                                print(f"Play {play.espnId}: Offense scored ({scoring_team.abbreviation} was on offense)")
                            else:
                                play.offenseScored = False
                                print(f"Play {play.espnId}: Defense scored ({scoring_team.abbreviation} scored, but {play.teamOnOffense.abbreviation} was on offense)")
                        else:
                            # Fallback to play type logic if team field doesn't exist
                            defensive_scoring_plays = [16, 19, 20, 21, 23, 24, 25, 27, 41]
                            
                            if play.playType in defensive_scoring_plays:
                                play.offenseScored = False
                                print(f"Play {play.espnId}: Defense scored (based on play type {play.playType})")
                            else:
                                play.offenseScored = True
                                print(f"Play {play.espnId}: Offense scored (based on play type {play.playType})")
                        
                        if old_offense_scored != play.offenseScored:
                            print(f"  -> Corrected play {play.espnId}: offenseScored changed from {old_offense_scored} to {play.offenseScored}")
                            scoring_plays_corrected += 1
                        else:
                            print(f"  -> No change needed (was already {old_offense_scored})")
                        
                        play.save()
                    else:
                        print(f"Could not fetch play {play.espnId}, status code: {play_response.status_code}")
                        
                except Exception as e:
                    print(f"Error fetching play {play.espnId}: {e}")
                    # Continue with next play rather than failing entirely
                    continue
            
            # Update stat splits - delete old ones and recreate
            passerStatSplit.objects.filter(play=play).delete()
            rusherStatSplit.objects.filter(play=play).delete()
            receiverStatSplit.objects.filter(play=play).delete()
            returnerStatSplit.objects.filter(play=play).delete()
            
            # Recreate stat splits with correct info. There's no play JSON to
            # hand over here, so have each play's participants fetched.
            populatePlayStatSplits(play, None, match_espn_id, True)
            
            plays_updated += 1
        
        print(f"Reprocessed {plays_updated} plays, corrected {scoring_plays_corrected} scoring flags")
        return plays_updated, scoring_plays_corrected
        
    except Exception as e:
        print(f"Error in reprocessMatchPlays: {e}")
        import traceback
        traceback.print_exc()
        raise

def checkTeamFromRefUrl(refUrl):
    teamEspnId = refUrl[refUrl.index('?')-2:refUrl.index('?')]
    
    if '/' in teamEspnId:
        teamEspnId = teamEspnId[1]
    
    return teamEspnId

def createTeamPerformance(teamScore, teamStats, matchEspnId, teamId, opponentId, playByPlayData, drivesData, seasonWeek, seasonYear):
    
    teamPerf = teamMatchPerformance.objects.create(
        matchEspnId      = matchEspnId,
        #nflMatch         = 
        #team             = 
        #opponent        = models.ManyToManyField(nflTeam, related_name = "opponent", blank = True)
        teamEspnId      = teamId,
        weekOfSeason    = seasonWeek,
        yearOfSeason    = seasonYear,
        #atHome
        #-----general
        totalPointsScored       = teamScore['value'],
        totalTouchdownsScored   = teamStats['splits']['categories'][1]['stats'][31]['value'],
        totalPenalties          = teamStats['splits']['categories'][10]['stats'][34]['value'],
        totalPenaltyYards       = teamStats['splits']['categories'][10]['stats'][35]['value'],
        #-----offense
        totalYardsGained            = teamStats['splits']['categories'][1]['stats'][32]['value'],
        totalGiveaways              = teamStats['splits']['categories'][10]['stats'][33]['value'],
        #-----offense-passing
        passCompletions             = teamStats['splits']['categories'][1]['stats'][2]['value'],
        passingAttempts             = teamStats['splits']['categories'][1]['stats'][12]['value'],
        totalPassingYards           = teamStats['splits']['categories'][3]['stats'][12]['value'],
        sacksTaken                  = teamStats['splits']['categories'][1]['stats'][24]['value'],
        sackYardsLost               = teamStats['splits']['categories'][1]['stats'][25]['value'],
        twoPtPassConversions        = teamStats['splits']['categories'][1]['stats'][34]['value'],
        twoPtPassAttempts           = teamStats['splits']['categories'][1]['stats'][36]['value'],
        #-----offense-rushing
        rushingAttempts             = teamStats['splits']['categories'][2]['stats'][6]['value'],
        rushingYards                = teamStats['splits']['categories'][2]['stats'][12]['value'],
        stuffsTaken                 = teamStats['splits']['categories'][2]['stats'][14]['value'],
        stuffYardsLost              = teamStats['splits']['categories'][2]['stats'][15]['value'],
        #rushingPlaysTenPlus         = 
        twoPtRushConversions        = teamStats['splits']['categories'][2]['stats'][23]['value'],
        twoPtRushAttempts           = teamStats['splits']['categories'][2]['stats'][25]['value'],
        totalReceivingYards         = teamStats['splits']['categories'][3]['stats'][12]['value'],
        receivingYardsAfterCatch    = teamStats['splits']['categories'][3]['stats'][13]['value'],
        interceptionsOnOffense      = teamStats['splits']['categories'][1]['stats'][5]['value'],
        passingFumbles              = teamStats['splits']['categories'][3]['stats'][8]['value'],
        passingFumblesLost          = teamStats['splits']['categories'][3]['stats'][9]['value'],
        rushingFumbles              = teamStats['splits']['categories'][2]['stats'][9]['value'],
        rushingFumblesLost          = teamStats['splits']['categories'][2]['stats'][10]['value'],
        #-----defense
        totalTakeaways                  = teamStats['splits']['categories'][10]['stats'][37]['value'],
        defensiveTouchdownsScored       = teamStats['splits']['categories'][5]['stats'][1]['value']+teamStats['splits']['categories'][0]['stats'][9]['value'],
        passesBattedDown                = teamStats['splits']['categories'][4]['stats'][11]['value'],
        qbHits                          = teamStats['splits']['categories'][4]['stats'][13]['value'],
        defenseSacks                    = teamStats['splits']['categories'][4]['stats'][15]['value'],
        sackYardsGained                 = teamStats['splits']['categories'][4]['stats'][18]['value'],
        safetiesScored                  = teamStats['splits']['categories'][4]['stats'][19]['value'],
        defenseStuffs                   = teamStats['splits']['categories'][4]['stats'][21]['value'],
        defenseInterceptions            = teamStats['splits']['categories'][5]['stats'][0]['value'],
        defenseInterceptionTouchdowns   = teamStats['splits']['categories'][5]['stats'][1]['value'],
        defenseInterceptionYards        = teamStats['splits']['categories'][5]['stats'][2]['value'],
        defenseForcedFumbles            = teamStats['splits']['categories'][0]['stats'][2]['value'],
        defenseFumbleTouchdowns         = teamStats['splits']['categories'][0]['stats'][9]['value'],
        #-----specialTeams
        blockedFieldGoalTouchdowns  = teamStats['splits']['categories'][4]['stats'][4]['value'],
        blockedPuntTouchdowns       = teamStats['splits']['categories'][4]['stats'][5]['value'],
        #-----punting
        totalPunts                  = teamStats['splits']['categories'][8]['stats'][7]['value'],
        #-----scoring
        passingTouchdowns           = teamStats['splits']['categories'][1]['stats'][18]['value'],
        rushingTouchdowns           = teamStats['splits']['categories'][2]['stats'][11]['value'],
        totalTwoPointConvs          = teamStats['splits']['categories'][9]['stats'][12]['value'],
        fieldGoalAttempts           = teamStats['splits']['categories'][6]['stats'][9]['value'],
        fieldGoalsMade              = teamStats['splits']['categories'][6]['stats'][21]['value'],
        extraPointAttempts          = teamStats['splits']['categories'][6]['stats'][2]['value'],
        extraPointsMade             = teamStats['splits']['categories'][6]['stats'][6]['value'],
        #-----down and distance
        firstDowns                  = teamStats['splits']['categories'][10]['stats'][0]['value'],
        firstDownsRushing           = teamStats['splits']['categories'][10]['stats'][4]['value'],
        firstDownsPassing           = teamStats['splits']['categories'][10]['stats'][1]['value'],
        firstDownsByPenalty         = teamStats['splits']['categories'][10]['stats'][2]['value'],
        thirdDownAttempts           = teamStats['splits']['categories'][10]['stats'][29]['value'],
        thirdDownConvs              = teamStats['splits']['categories'][10]['stats'][31]['value'],
        fourthDownAttempts          = teamStats['splits']['categories'][10]['stats'][5]['value'],
        fourthDownConvs             = teamStats['splits']['categories'][10]['stats'][7]['value'],
        #miscellaneous
        twoPtReturns                = teamStats['splits']['categories'][4]['stats'][14]['value'],
        onePtSafetiesMade           = teamStats['splits']['categories'][9]['stats'][15]['value'],
    )
    
    nflMatchInstance = models.nflMatch.objects.get(espnId=matchEspnId)
    associatedTeamObject = models.nflTeam.objects.get(espnId=teamId)
    opponentTeamObject = models.nflTeam.objects.get(espnId=opponentId)
    
    teamPerf.nflMatch.add(nflMatchInstance)
    teamPerf.team.add(associatedTeamObject)
    teamPerf.opponent.add(opponentTeamObject)

    if associatedTeamObject.espnId == nflMatchInstance.homeTeamEspnId:
        teamPerf.totalPointsAllowed             = nflMatchInstance.awayTeamPoints
        teamPerf.totalPointsAllowedByDefense    = nflMatchInstance.awayTeamPoints-nflMatchInstance.awayTeamDefensePointsScored
        teamPerf.totalYardsAllowedByDefense     = nflMatchInstance.homeTeamYardsAllowed
        teamPerf.totalPassYardsAllowed          = nflMatchInstance.homeTeamReceivingYardsAllowed
        teamPerf.totalRushYardsAllowed          = nflMatchInstance.homeTeamRushYardsAllowed
        if nflMatchInstance.neutralStadium == True:
            teamPerf.atHome = False
        else:
            teamPerf.atHome = True
    elif associatedTeamObject.espnId == nflMatchInstance.awayTeamEspnId:
        teamPerf.totalPointsAllowed             = nflMatchInstance.homeTeamPoints
        teamPerf.totalPointsAllowedByDefense    = nflMatchInstance.homeTeamPoints-nflMatchInstance.homeTeamDefensePointsScored
        teamPerf.totalYardsAllowedByDefense     = nflMatchInstance.awayTeamYardsAllowed
        teamPerf.totalPassYardsAllowed          = nflMatchInstance.awayTeamReceivingYardsAllowed
        teamPerf.totalRushYardsAllowed          = nflMatchInstance.awayTeamRushYardsAllowed
        teamPerf.atHome = False

    teamPerf.save()

    captureStatsFromPlayByPlay(playByPlayData, drivesData, teamId, opponentId, teamPerf)

def getExplosivePlays(playByPlayData, teamId):

    teamExplosivePlays = 0
    for play in playByPlayData['items']:
        
        teamRefUrl = ""
        try:
            teamRefUrl = play['team']['$ref']
        except(KeyError):
            continue
        
        teamIdString = "teams/"+str(teamId)+"?"

        if teamIdString in teamRefUrl:
            if(play['type']['text'] == "Rush" and play['statYardage']>=10):
                teamExplosivePlays += 1
            elif (play['type']['text'] == "Pass Reception" and play['statYardage']>=25):
                teamExplosivePlays += 1
    
    return teamExplosivePlays
          
def organizeRosterAvailabilityArrays(seasonAvailability, weekAvailability, weekNum):
    if len(seasonAvailability) == 0:
        for playerRecord in weekAvailability:
            seasonAvailability.append([playerRecord[0], [playerRecord[1]]])
        
        return seasonAvailability
    else:
        #seasonAvailability.sort(key= lambda x: x[0].name)
        
        for player in weekAvailability:
            playerRow = list(filter(lambda y: y[0] == player[0], seasonAvailability))
           
            if len(playerRow) != 0:
                indexOfPlayer = seasonAvailability.index(playerRow[0])
                seasonAvailability[indexOfPlayer][1].append(player[1])
            else:
                availabilityArray = []
                for i in range(1, weekNum):
                    availabilityArray.append("Not in Roster")
                availabilityArray.append(player[1])
                seasonAvailability.append([player[0], availabilityArray])
        
        for player in seasonAvailability:
            if len(player[1]) != weekNum:
                player[1].append("Not in Roster")

        return seasonAvailability
            
# ---------------------------------------------------------------------------
# Weekly player performances (Players page -> Performances tab)
#
# Three sources, because no single one is complete:
#   * counts (attempts, receptions, touchdowns, sacks taken) come from the
#     per-play stat splits, which are reliable row-for-row;
#   * yardage is read out of the play description ("... for 16 yards").
#     play.yardsOnPlay includes penalty yardage tacked onto the play, so it
#     overstates the gain. The yardage columns on the split rows hold the same
#     description reading for rows written or repaired since November 2026
#     (see runStatSplitRepair); before that many repeated the player's
#     whole-game total on every row;
#   * interceptions, fumbles, targets and drops are read back out of the play
#     descriptions too. Passer rows are written for interceptions now, but
#     older games only have them once the repair has run, the fumble flags are
#     never set, and receiver rows are only written for completions.
# Team totals come from teamMatchPerformance, which ESPN populates directly.
# ---------------------------------------------------------------------------

PERFORMANCE_STAT_LABELS = {
    "passingYards": "Pass Yds",
    "passingAttempts": "Pass Att",
    "passingTds": "Pass TD",
    "rushingYards": "Rush Yds",
    "rushingAttempts": "Rush Att",
    "rushingTds": "Rush TD",
    "receivingYards": "Rec Yds",
    "receptions": "Recs",
    "targets": "Targets",
    "receivingTds": "Rec TD",
    "interceptions": "INT",
    "fumbles": "Fumbles",
    "sacks": "Sacks",
    "drops": "Drops",
    "offenseSnaps": "Off Snaps",
}

RECEIVER_PERFORMANCE_STATS = ["receivingYards", "receptions", "targets", "receivingTds", "fumbles", "drops"]

PERFORMANCE_STATS_BY_POSITION = {
    1: ["passingYards", "passingAttempts", "passingTds", "rushingYards", "rushingAttempts",
        "rushingTds", "interceptions", "fumbles", "sacks"],
    4: ["rushingYards", "rushingAttempts", "rushingTds", "receivingYards", "receptions",
        "targets", "receivingTds", "fumbles", "drops"],
    2: RECEIVER_PERFORMANCE_STATS,
    3: RECEIVER_PERFORMANCE_STATS,
}

PERFORMANCE_POSITIONS = [(1, "QB"), (4, "RB"), (2, "WR"), (3, "TE")]

PLAY_YARDS_REGEX = re.compile(r"for (-?\d+) yards?|for no gain")
# Some plays carry ESPN's summary wording instead: "JuJu Smith-Schuster 13 Yd
# pass from Patrick Mahomes", "Daniel Jones Pass Complete for 48 Yds to Laquon Treadwell",
# and for 2021's touchdowns "DJ Moore Pass From Sam Darnold for 2 Yrds",
# "Mike Evans Pass From Tom Brady for 1 Yard", "Taysom Hill 44 Yard Rush".
SCORING_PLAY_YARDS_REGEX = re.compile(r"(-?\d+) (?:Yds?|Yrds?|Yards?)\b")
# After a replay reversal ESPN repeats the play as it now stands: "...and the
# play was REVERSED.(Shotgun) T.Lawrence pass short left to P.Washington ran ob
# at CIN 41 for 7 yards".
REPLAY_REVERSED_REGEX = re.compile(r"the play was REVERSED\.\s*")
# Field spots read "CIN 27", or just "50" at midfield.
FIELD_SPOT_PATTERN = r"(?:([A-Z]{2,3}) )?(\d{1,2})"
# Where the ball ended up, right before the gain: "to CIN 5 for 87 yards",
# "pushed ob at CIN 19 for 11 yards".
PLAY_END_SPOT_REGEX = re.compile(r"\b(?:to|at) " + FIELD_SPOT_PATTERN + r" $")
PENALTY_ENFORCED_SPOT_REGEX = re.compile(r"enforced at " + FIELD_SPOT_PATTERN)
# The team an enforced (not declined) penalty went against.
ENFORCED_PENALTY_TEAM_REGEX = re.compile(r"PENALTY on ([A-Z]{2,3})-[^,]+, [^,]+, \d+ yards?, enforced at", re.IGNORECASE)
# A lateral straight after a gain, up to its own "for N yards": "for 4 yards.
# Lateral to T.Henderson pushed ob at LV 45 for 12 yards".
LATERAL_AFTER_GAIN_REGEX = re.compile(r"(?: \([^)]*\)| \[[^\]]*\])*\.\s*Lateral to (?:(?!FUMBLES).)*?(?=for (?:-?\d+ yards?|no gain))")
# Receiver rows for a player who took a lateral after the catch rather than
# making it, stored with playerPlayParticipant's "other" role.
LATERAL_RECEIVER_ROLE = 20
# Where the catcher is named: "pass short left to A.St. Brown ...".
CATCHER_NAME_REGEX = re.compile(r"\bpass\b.*?\bto ")


def namedFieldSpot(name):
    return r"(?:(?P<" + name + r"Team>[A-Z]{2,3}) )?(?P<" + name + r"Line>\d{1,2})"


# A fumble straight after a gain, and who ended up with the ball where:
# "for 17 yards (D.Ward). FUMBLES (D.Ward), recovered by JAX-B.Tuten at CLV 41",
# "FUMBLES (N.Dean), touched at NO 40, RECOVERED by LV-E.Stokes at NO 35",
# "FUMBLES (J.Sherwood), and recovers at GB 43". ESPN writes "recovered" in
# lower case for a teammate and upper case for the other team.
FUMBLE_RECOVERY_REGEX = re.compile(
    r"(?: \([^)]*\)| \[[^\]]*\])*[.,]?\s*FUMBLES(?: \([^)]*\))?(?: \[[^\]]*\])*,"
    r"(?: touched at " + namedFieldSpot("touched") + r",)?"
    r" (?:(?P<fumblerRecovered>and recovers)|(?P<teammateRecovered>recovered by)|(?P<opponentRecovered>RECOVERED by)|(?P<outOfBounds>ball out of bounds))"
    r"(?: [A-Z]{2,3}-.+?)? at " + namedFieldSpot("recovered") + r"\b")
# The fumbler picking the ball back up and carrying on: ". T.Tremble to ATL 7 for 2 yards".
ADVANCE_AFTER_OWN_RECOVERY_REGEX = re.compile(r"\.\s*[A-Z][A-Za-z]?\.[A-Za-z'-]+ (?:to|ran ob at|pushed ob at) " + FIELD_SPOT_PATTERN + r" (?:for (-?\d+) yards?|for no gain)")

# ESPN types a play that ends in a fumble by the recovery - "Fumble Recovery
# (Opponent)", "Sack Opp Fumble Recovery" - whatever came before it.
FUMBLE_PLAY_TYPES = [17, 18, 19, 20]
SACKED_REGEX = re.compile(r"\bsacked\b")
COMPLETED_PASS_REGEX = re.compile(r"\bpass (?!incomplete).*?\bto\b.*?for (?:-?\d+ yards?|no gain)|\d+ Yd pass from\b|\bPass Complete for\b")
INCOMPLETE_PASS_REGEX = re.compile(r"\bpass incomplete\b")


def playTypeBeforeFumble(playType, playDescription):
    # The catch, carry or sack before a fumble still counts for whoever made
    # it, so read which one it was off the description. A fumbled snap the
    # quarterback picks up and throws away is an incompletion; anything else
    # that isn't a pass or a sack was a carry, aborted snaps included. An
    # interception the returner then fumbles is still just an interception.
    if playType not in FUMBLE_PLAY_TYPES:
        return playType
    description = playAsRuled(playDescription)
    if "INTERCEPTED" in description:
        return 15
    if SACKED_REGEX.search(description):
        return 4
    if COMPLETED_PASS_REGEX.search(description):
        return 2
    if INCOMPLETE_PASS_REGEX.search(description):
        return 3
    return 1


def passingYardsOnPlay(playType, playDescription, yardsFromEndzone = None):
    # Passer rows also exist for incompletions and sacks; only completions gain
    # yards. The receiver's yards stop where the ball is lateraled on, but the
    # passer is credited with the whole play.
    if playTypeBeforeFumble(playType, playDescription) != 2:
        return 0
    description = completedPassDescription(playDescription)

    yardsMatches = yardsMatchesThroughLaterals(description)
    if len(yardsMatches) < 2:
        return yardsGainedOnPlay(description, yardsFromEndzone)

    # Measured from the snap to where the last lateral ended, so a penalty
    # spot anywhere along the way still cuts it short.
    gain = sum(int(match.group(1)) if match.group(1) else 0 for match in yardsMatches)
    return yardsCreditedBeforePenaltySpot(description, yardsMatches[-1], gain, yardsFromEndzone)


def yardsMatchesThroughLaterals(description):
    # The catch's "for N yards", then each lateral's after it.
    yardsMatches = []
    yardsMatch = PLAY_YARDS_REGEX.search(description)
    while yardsMatch != None:
        yardsMatches.append(yardsMatch)
        lateralMatch = LATERAL_AFTER_GAIN_REGEX.match(description, yardsMatch.end())
        yardsMatch = PLAY_YARDS_REGEX.match(description, lateralMatch.end()) if lateralMatch != None else None
    return yardsMatches


def lateralRecipientStarts(description, yardsMatches):
    # Where each lateral's recipient is named, after "Lateral to ".
    return [description.find("Lateral to ", previousMatch.end(), yardsMatch.start()) + len("Lateral to ")
            for previousMatch, yardsMatch in zip(yardsMatches, yardsMatches[1:])]


def receivingYardsOnPlay(playDescription, yardsFromEndzone = None, playerRole = 3, playerName = None):
    # The catcher gets the yards up to the lateral; whoever takes a lateral
    # (ESPN credits them receiving yards but no reception) gets the yards they
    # carried it.
    if playerRole != LATERAL_RECEIVER_ROLE:
        return yardsGainedOnPlay(completedPassDescription(playDescription), yardsFromEndzone)
    nameRegex = descriptionNameRegex(playerName or "")
    if nameRegex == None:
        return 0
    description = completedPassDescription(playDescription)
    yardsMatches = yardsMatchesThroughLaterals(description)
    creditedYards = 0
    for recipientStart, yardsMatch in zip(lateralRecipientStarts(description, yardsMatches), yardsMatches[1:]):
        if nameRegex.match(description, recipientStart):
            creditedYards += int(yardsMatch.group(1)) if yardsMatch.group(1) else 0
    return creditedYards


def descriptionNameRegex(playerName):
    # How a play description names a player: first initial (sometimes two
    # letters) and last name - "R.Johnson", "Ty.Johnson", "A.St. Brown". The
    # initial matters here: Roschon and Jaylon Johnson can both be on a play.
    nameParts = [part for part in playerName.split() if part.rstrip('.') not in ("Jr", "Sr", "II", "III", "IV", "V")]
    if len(nameParts) < 2:
        return None
    return re.compile(re.escape(nameParts[0][0]) + r"[A-Za-z]*\." + re.escape(" ".join(nameParts[1:])) + r"\b")


def completedPassDescription(playDescription):
    # The catch is the description from the pass on. That's the whole play
    # unless the quarterback fumbled the snap first: "C.Humphrey to KC 16 for -4
    # yards. FUMBLES, recovered by KC-P.Mahomes at KC 16. P.Mahomes pass short
    # left to K.Walker pushed ob at KC 31 for 11 yards".
    description = playAsRuled(playDescription)
    passMatch = COMPLETED_PASS_REGEX.search(description)
    return description[passMatch.start():] if passMatch != None else description


def playAsRuled(playDescription):
    # A reversed two-point try after a touchdown leaves the play itself as it was.
    ruledParts = [part for part in REPLAY_REVERSED_REGEX.split(playDescription or "") if not part.startswith("TWO-POINT CONVERSION")]
    # Nothing left when the description is only a two-point try.
    return ruledParts[-1] if len(ruledParts) > 0 else (playDescription or "")


def yardsGainedOnPlay(playDescription, yardsFromEndzone = None):
    # The first "for N yards" in a description is the gain on the play itself;
    # anything after it belongs to a penalty, a fumble or a return.
    description = playAsRuled(playDescription)
    yardsMatch = PLAY_YARDS_REGEX.search(description)
    if yardsMatch != None:
        gain = int(yardsMatch.group(1)) if yardsMatch.group(1) else 0
        # An enforced penalty spot takes precedence over where a fumble went.
        fumbleMatch = FUMBLE_RECOVERY_REGEX.match(description, yardsMatch.end())
        if fumbleMatch != None and PENALTY_ENFORCED_SPOT_REGEX.search(description) == None:
            return yardsCreditedBeforeFumble(description, yardsMatch, fumbleMatch, gain, yardsFromEndzone)
        return yardsCreditedBeforePenaltySpot(description, yardsMatch, gain, yardsFromEndzone)

    scoringMatch = SCORING_PLAY_YARDS_REGEX.search(description)
    if scoringMatch != None:
        return int(scoringMatch.group(1))
    return 0


def fieldSideOfPlay(description, yardsMatch, gain, yardsFromEndzone):
    # Spots are written from either team's side, so pin down one team's
    # abbreviation and whether it's the defense, off the end-of-play spot placed
    # by where the play started and how far it went. (None, None) when the end
    # spot names no team (midfield, or no spot at all); None when it doesn't fit.
    endSpot = PLAY_END_SPOT_REGEX.search(description[:yardsMatch.start()])
    if endSpot == None or not endSpot.group(1):
        return (None, None)
    knownTeam, endSpotYardLine = endSpot.group(1), int(endSpot.group(2))
    endYardsFromEndzone = yardsFromEndzone - gain
    if endSpotYardLine == endYardsFromEndzone:
        return (knownTeam, True)
    if 100 - endSpotYardLine == endYardsFromEndzone:
        return (knownTeam, False)
    return None


def spotYardsFromEndzone(spotTeam, spotYardLine, knownTeam, knownTeamIsDefense):
    if not spotTeam or spotYardLine == 50:
        return spotYardLine
    return spotYardLine if (spotTeam == knownTeam) == knownTeamIsDefense else 100 - spotYardLine


def yardsCreditedBeforeFumble(description, yardsMatch, fumbleMatch, gain, yardsFromEndzone):
    # The ball carrier is credited up to where the fumble was first touched or
    # recovered, so a ball knocked backwards costs the yards it went back.
    # Someone else ending up with it further on doesn't add any; the fumbler
    # picking it back up does, along with any yards carried on from there.
    if yardsFromEndzone == None:
        return gain
    fieldSide = fieldSideOfPlay(description, yardsMatch, gain, yardsFromEndzone)
    if fieldSide == None:
        return gain
    knownTeam, knownTeamIsDefense = fieldSide

    spotName = "touched" if fumbleMatch.group("touchedLine") and not fumbleMatch.group("fumblerRecovered") else "recovered"
    spotTeam, spotYardLine = fumbleMatch.group(spotName + "Team"), int(fumbleMatch.group(spotName + "Line"))
    if spotTeam and knownTeam == None and spotYardLine != 50:
        return gain
    yardsToSpot = yardsFromEndzone - spotYardsFromEndzone(spotTeam, spotYardLine, knownTeam, knownTeamIsDefense)

    if fumbleMatch.group("fumblerRecovered"):
        advance = ADVANCE_AFTER_OWN_RECOVERY_REGEX.match(description, fumbleMatch.end())
        return yardsToSpot + (int(advance.group(3)) if advance != None and advance.group(3) else 0)
    return min(gain, yardsToSpot)


def yardsCreditedBeforePenaltySpot(description, yardsMatch, gain, yardsFromEndzone):
    # An accepted penalty enforced at a spot (offensive holding downfield, a
    # late hit at the end of the run) leaves the play standing, but the ball
    # carrier is only credited with the yards up to the enforcement spot. The
    # description still says the whole run, so measure line of scrimmage to
    # "enforced at" ourselves. Previous-spot enforcement is a "No Play", which
    # playWasNullified already drops.
    enforcedSpots = PENALTY_ENFORCED_SPOT_REGEX.findall(description)
    if len(enforcedSpots) == 0 or yardsFromEndzone == None:
        return gain

    fieldSide = fieldSideOfPlay(description, yardsMatch, gain, yardsFromEndzone)
    if fieldSide == None:
        return gain
    knownTeam, knownTeamIsDefense = fieldSide
    if knownTeam == None and "TOUCHDOWN NULLIFIED" in description and ENFORCED_PENALTY_TEAM_REGEX.search(description) != None:
        # "for 53 yards, TOUCHDOWN NULLIFIED by Penalty" has no end spot, but
        # only an offensive foul takes a touchdown away.
        knownTeam = ENFORCED_PENALTY_TEAM_REGEX.search(description).group(1)
        knownTeamIsDefense = False

    creditedYards = gain
    for spotTeam, spotYardLine in enforcedSpots:
        spotYardLine = int(spotYardLine)
        if spotTeam == "" or spotYardLine == 50 or knownTeam != None:
            enforcedYardsFromEndzone = spotYardsFromEndzone(spotTeam, spotYardLine, knownTeam, knownTeamIsDefense)
        else:
            # No side to go on (the play ended at midfield): take whichever
            # reading of the spot lands between the snap and the end of the play.
            possibleSpots = [yardLine for yardLine in [spotYardLine, 100 - spotYardLine]
                             if min(0, gain) <= yardsFromEndzone - yardLine <= max(0, gain)]
            if len(possibleSpots) != 1:
                return gain
            enforcedYardsFromEndzone = possibleSpots[0]

        # A spot behind the line of scrimmage credits nothing, and a spot past
        # the end of the play (a dead-ball foul after it) doesn't add any.
        yardsToSpot = yardsFromEndzone - enforcedYardsFromEndzone
        yardsToSpot = max(min(0, gain), min(max(0, gain), yardsToSpot))
        if abs(yardsToSpot) < abs(creditedYards):
            creditedYards = yardsToSpot
    return creditedYards


def playWasNullified(playDescription):
    # A penalty can wipe out a play entirely. ESPN still lists it, but none of
    # its yardage or attempts count towards anyone's stats.
    return "No Play" in (playDescription or "")


# What the yards column of a stat split holds: the yards the player is credited
# with on that one play, read the same way the pages read them, and nothing for a
# play a penalty wiped out - so a game's rows add up to the box score. ESPN's
# play participants have at times carried a "stats" list, but that is the
# player's total for the whole game, repeated on every play.
def passingYardsForSplit(play):
    if playWasNullified(play.playDescription):
        return 0
    return passingYardsOnPlay(play.playType, play.playDescription, play.yardsFromEndzone)


def rushingYardsForSplit(play):
    if playWasNullified(play.playDescription):
        return 0
    return yardsGainedOnPlay(play.playDescription, play.yardsFromEndzone)


def receivingYardsForSplit(play, playerRole = 3, playerName = None):
    if playWasNullified(play.playDescription):
        return 0
    return receivingYardsOnPlay(play.playDescription, play.yardsFromEndzone, playerRole, playerName)


INTERCEPTION_PLAY_TYPES = [15, 16]


def passWasIntercepted(play):
    # An interception the returner went on to fumble is typed by the recovery.
    return (playTypeBeforeFumble(play.playType, play.playDescription) in INTERCEPTION_PLAY_TYPES
            and not playWasNullified(play.playDescription))


def abbreviatedNamePattern(playerName):
    # Play descriptions name players as "P.Mahomes", occasionally "Mi.Wilson".
    nameParts = [part for part in playerName.split() if part.rstrip('.') not in ("Jr", "Sr", "II", "III", "IV", "V")]
    if len(nameParts) < 2:
        return None
    return r"[A-Z][A-Za-z]?\." + re.escape(nameParts[-1])


def getPlayerPerformancesForSeason(playerObj, team, seasonYear):
    seasonMatches = list(nflMatch.objects.filter(
        yearOfSeason = int(seasonYear),
    ).filter(
        Q(homeTeamEspnId = team.espnId) | Q(awayTeamEspnId = team.espnId)
    ).order_by('weekOfSeason'))

    if len(seasonMatches) == 0:
        return []

    playerStatsByMatchId = {}
    for seasonMatch in seasonMatches:
        playerStatsByMatchId[seasonMatch.id] = emptyPerformanceStats()

    addSplitPerformanceStats(playerStatsByMatchId, seasonMatches, playerObj)
    addDescriptionPerformanceStats(playerStatsByMatchId, seasonMatches, team, playerObj)
    teamStatsByMatchEspnId = getTeamPerformanceStats(seasonMatches, team)
    availabilityByWeek = getAvailabilityByWeek(playerObj, team, seasonYear, seasonMatches)

    performanceRows = []
    for seasonMatch in seasonMatches:
        opponentEspnId = seasonMatch.awayTeamEspnId if seasonMatch.homeTeamEspnId == team.espnId else seasonMatch.homeTeamEspnId
        opponent = nflTeam.objects.filter(espnId = opponentEspnId).first()

        matchPlayerStats = playerStatsByMatchId[seasonMatch.id]
        availability, availabilityLabel = availabilityByWeek.get(seasonMatch.weekOfSeason, ("unknown", ""))
        recordedAnything = any(matchPlayerStats[statKey] != 0 for statKey in matchPlayerStats)

        performanceRows.append({
            'week': seasonMatch.weekOfSeason,
            'opponentAbbreviation': opponent.abbreviation if opponent else "?",
            'awayGame': seasonMatch.awayTeamEspnId == team.espnId,
            'playerStats': matchPlayerStats,
            'teamStats': teamStatsByMatchEspnId.get(seasonMatch.espnId, {}),
            'availability': availability,
            'availabilityLabel': availabilityLabel,
            # Availability stands in for the stats only when there are no stats to
            # show; a week with recorded plays always shows them, whatever the
            # availability rows claim.
            'showAvailabilityInsteadOfStats': availability in ["out", "notInRoster"] and not recordedAnything,
        })

    return performanceRows


def getAvailabilityByWeek(playerObj, team, seasonYear, seasonMatches):
    # Says, per week, whether this player was on the roster and available. A week
    # nobody on the team has a status row for means availability was never pulled
    # for it, which is different from the player being absent - that stays
    # "unknown" so the stats show as normal.
    weekNumbers = [seasonMatch.weekOfSeason for seasonMatch in seasonMatches]

    weeksWithAvailabilityData = set(playerWeekStatus.objects.filter(
        team = team,
        yearOfSeason = int(seasonYear),
        weekOfSeason__in = weekNumbers,
    ).values_list('weekOfSeason', flat = True))

    playerStatusByWeek = {}
    # Later report dates overwrite earlier ones, leaving the status the week
    # ended on: the game day row when the game roster has been pulled.
    for weekStatus in playerWeekStatus.objects.filter(
        player = playerObj,
        team = team,
        yearOfSeason = int(seasonYear),
        weekOfSeason__in = weekNumbers,
    ).order_by('reportDate', 'id'):
        playerStatusByWeek[weekStatus.weekOfSeason] = weekStatus

    availabilityByWeek = {}
    for weekNumber in weekNumbers:
        if weekNumber not in weeksWithAvailabilityData:
            availabilityByWeek[weekNumber] = ("unknown", "")
        elif weekNumber in playerStatusByWeek:
            weekStatus = playerStatusByWeek[weekNumber]
            if weekStatus.isOut():
                availabilityByWeek[weekNumber] = ("out", weekStatus.get_playerStatus_display())
            else:
                availabilityByWeek[weekNumber] = ("available", weekStatus.get_playerStatus_display())
        else:
            availabilityByWeek[weekNumber] = ("notInRoster", "Not in Roster")

    return availabilityByWeek


def emptyPerformanceStats():
    emptyStats = {}
    for statKey in PERFORMANCE_STAT_LABELS:
        emptyStats[statKey] = 0
    return emptyStats


def addSplitPerformanceStats(statsByMatchId, seasonMatches, playerObj):
    # Re-pulling a game writes a second set of stat splits for it rather than
    # replacing the first, so a play can carry several identical rows for the
    # same player (the 2025 season has thousands). A player only ever throws,
    # carries or catches a ball once on a given play, so count each play once.
    countedPasserPlayIds = set()
    countedRusherPlayIds = set()
    countedReceiverPlayIds = set()

    for passerSplit in passerStatSplit.objects.filter(player = playerObj, play__nflMatch__in = seasonMatches).select_related('play'):
        if playWasNullified(passerSplit.play.playDescription) or passerSplit.play_id in countedPasserPlayIds:
            continue
        countedPasserPlayIds.add(passerSplit.play_id)
        matchStats = statsByMatchId[passerSplit.play.nflMatch_id]
        passerPlayType = playTypeBeforeFumble(passerSplit.play.playType, passerSplit.play.playDescription)
        if passerPlayType in [2, 3]:
            matchStats['passingAttempts'] += 1
        matchStats['passingYards'] += passingYardsOnPlay(passerSplit.play.playType, passerSplit.play.playDescription, passerSplit.play.yardsFromEndzone)
        if passerPlayType == 4:
            matchStats['sacks'] += 1
        if passerSplit.passingTdScored:
            matchStats['passingTds'] += 1

    for rusherSplit in rusherStatSplit.objects.filter(player = playerObj, play__nflMatch__in = seasonMatches).select_related('play'):
        if playWasNullified(rusherSplit.play.playDescription) or rusherSplit.play_id in countedRusherPlayIds:
            continue
        countedRusherPlayIds.add(rusherSplit.play_id)
        matchStats = statsByMatchId[rusherSplit.play.nflMatch_id]
        matchStats['rushingAttempts'] += 1
        matchStats['rushingYards'] += yardsGainedOnPlay(rusherSplit.play.playDescription, rusherSplit.play.yardsFromEndzone)
        if rusherSplit.rushingTdScored:
            matchStats['rushingTds'] += 1

    for receiverSplit in receiverStatSplit.objects.filter(player = playerObj, play__nflMatch__in = seasonMatches).select_related('play'):
        if playWasNullified(receiverSplit.play.playDescription) or receiverSplit.play_id in countedReceiverPlayIds:
            continue
        countedReceiverPlayIds.add(receiverSplit.play_id)
        matchStats = statsByMatchId[receiverSplit.play.nflMatch_id]
        # Taking a lateral isn't a catch, or a target.
        if receiverSplit.playerRole != LATERAL_RECEIVER_ROLE:
            matchStats['receptions'] += 1
            # A catch is a target as well; incompletions are added from the descriptions.
            matchStats['targets'] += 1
        matchStats['receivingYards'] += receivingYardsOnPlay(receiverSplit.play.playDescription, receiverSplit.play.yardsFromEndzone,
                                                             receiverSplit.playerRole, playerObj.name)
        if receiverSplit.receivingTdScored:
            matchStats['receivingTds'] += 1


def addDescriptionPerformanceStats(statsByMatchId, seasonMatches, team, playerObj):
    namePattern = abbreviatedNamePattern(playerObj.name)
    if namePattern == None:
        return

    targetedRegex = re.compile(r"(?:to|intended for)\s+" + namePattern)
    fumbledRegex = re.compile(namePattern + r"\s+FUMBLES")
    passerRegex = re.compile(namePattern + r"\s+pass")

    teamPlays = playByPlay.objects.filter(nflMatch__in = seasonMatches, teamOnOffense = team)
    for teamPlay in teamPlays:
        description = teamPlay.playDescription or ""
        if playWasNullified(description):
            continue
        matchStats = statsByMatchId[teamPlay.nflMatch_id]
        wasTargeted = targetedRegex.search(description) != None

        # Completions already counted as targets off the receiver splits.
        if wasTargeted and teamPlay.playType in [3, 15, 16]:
            matchStats['targets'] += 1
        if wasTargeted and "Dropped" in description:
            matchStats['drops'] += 1
        if "FUMBLES" in description and fumbledRegex.search(description) != None:
            matchStats['fumbles'] += 1
        if teamPlay.playType in [15, 16] and passerRegex.search(description) != None:
            matchStats['interceptions'] += 1


def getTeamPerformanceStats(seasonMatches, team):
    # nflMatch/team are many-to-many on teamMatchPerformance, so key off the
    # scalar espn ids it also carries.
    teamStatsByMatchEspnId = {}
    matchEspnIds = [seasonMatch.espnId for seasonMatch in seasonMatches]
    for teamPerformance in teamMatchPerformance.objects.filter(matchEspnId__in = matchEspnIds, teamEspnId = team.espnId):
        passingFumbles = teamPerformance.passingFumbles or 0
        rushingFumbles = teamPerformance.rushingFumbles or 0

        teamStatsByMatchEspnId[teamPerformance.matchEspnId] = {
            'passingYards': teamPerformance.totalPassingYards,
            'passingAttempts': teamPerformance.passingAttempts,
            'passingTds': teamPerformance.passingTouchdowns,
            'rushingYards': teamPerformance.rushingYards,
            'rushingAttempts': teamPerformance.rushingAttempts,
            'rushingTds': teamPerformance.rushingTouchdowns,
            'receivingYards': teamPerformance.totalReceivingYards,
            # Every completion is somebody's reception, every pass thrown somebody's target.
            'receptions': teamPerformance.passCompletions,
            'targets': teamPerformance.passingAttempts,
            'receivingTds': teamPerformance.passingTouchdowns,
            'interceptions': teamPerformance.interceptionsOnOffense,
            'fumbles': passingFumbles + rushingFumbles,
            'sacks': teamPerformance.sacksTaken,
            # ESPN doesn't publish team drops.
            'drops': None,
        }

    return teamStatsByMatchEspnId


def seasonHasStoredPlays(team, seasonYear):
    # Team totals come from teamMatchPerformance, which covers seasons whose
    # play-by-play was never pulled. Without plays every player column is zero,
    # which is worth saying out loud rather than showing as a real zero.
    return playByPlay.objects.filter(
        nflMatch__yearOfSeason = int(seasonYear),
        teamOnOffense = team,
    ).exists()


# Players page -> By Team tab: stat key -> (split model, what one play is worth).
TEAM_WEEKLY_STATS = {
    "passingYards": (passerStatSplit, lambda statSplit: passingYardsOnPlay(statSplit.play.playType, statSplit.play.playDescription, statSplit.play.yardsFromEndzone)),
    "rushingYards": (rusherStatSplit, lambda statSplit: yardsGainedOnPlay(statSplit.play.playDescription, statSplit.play.yardsFromEndzone)),
    # Each rusher row is one carry.
    "rushingAttempts": (rusherStatSplit, lambda statSplit: 1),
    "receivingYards": (receiverStatSplit, lambda statSplit: receivingYardsOnPlay(statSplit.play.playDescription, statSplit.play.yardsFromEndzone,
                                                                                 statSplit.playerRole, statSplit.player.name)),
    # Receiver rows are written for catches, so each one is a reception -
    # except a lateral taken after someone else's catch.
    "receptions": (receiverStatSplit, lambda statSplit: 0 if statSplit.playerRole == LATERAL_RECEIVER_ROLE else 1),
    "rushingTds": (rusherStatSplit, lambda statSplit: 1 if statSplit.rushingTdScored else 0),
    "receivingTds": (receiverStatSplit, lambda statSplit: 1 if statSplit.receivingTdScored else 0),
    # Matchup page -> Scoring: touches from the 20 or closer.
    "redZoneCarries": (rusherStatSplit, lambda statSplit: 1 if statSplit.play.yardsFromEndzone != None and statSplit.play.yardsFromEndzone <= 20 else 0),
    "redZoneReceptions": (receiverStatSplit, lambda statSplit: 1 if statSplit.playerRole != LATERAL_RECEIVER_ROLE and statSplit.play.yardsFromEndzone != None and statSplit.play.yardsFromEndzone <= 20 else 0),
    # Matchup page -> Special Teams: kickoff and punt return yards.
    "returnYards": (returnerStatSplit, lambda statSplit: yardsGainedOnPlay(statSplit.play.playDescription)),
    # Snap counts are stored per game, not per play: read from playerMatchUsage.
    "offenseSnaps": (playerMatchUsage, None),
}
TEAM_WEEKLY_TD_STATS = ["rushingTds", "receivingTds"]
# Linemen play every snap; the By Team tab is about who gets the ball.
TEAM_WEEKLY_SNAP_POSITIONS = [1, 2, 3, 4, 5]

# Which split rows belong to the team, where it isn't simply "the team was on
# offense". Kickoffs list the receiving team on offense but punts list the
# punting team, so a team's punt returns are the ones on its opponent's plays.
TEAM_WEEKLY_STAT_TEAM_FILTERS = {
    "returnYards": lambda team: (Q(returnType = 1) & Q(play__teamOnOffense = team)) | (Q(returnType = 2) & ~Q(play__teamOnOffense = team)),
}


def getTeamStatByWeek(team, seasonYear, statKey, throughWeek = None):
    # Players page -> By Team tab: every player with any of the chosen stat for
    # this team in the season, one cell per game, best season first, plus the
    # team's total for each game. throughWeek limits it to weeks 1..throughWeek
    # (the Matchup page only looks at games before the one being previewed).
    seasonMatches = nflMatch.objects.filter(
        yearOfSeason = int(seasonYear),
    ).filter(
        Q(homeTeamEspnId = team.espnId) | Q(awayTeamEspnId = team.espnId)
    )
    if throughWeek != None:
        seasonMatches = seasonMatches.filter(weekOfSeason__gte = 1, weekOfSeason__lte = int(throughWeek))
    seasonMatches = list(seasonMatches.order_by('weekOfSeason'))

    weekColumns = []
    for seasonMatch in seasonMatches:
        opponentEspnId = seasonMatch.awayTeamEspnId if seasonMatch.homeTeamEspnId == team.espnId else seasonMatch.homeTeamEspnId
        opponent = nflTeam.objects.filter(espnId = opponentEspnId).first()
        weekColumns.append({
            'week': seasonMatch.weekOfSeason,
            'opponentAbbreviation': opponent.abbreviation if opponent else "?",
            'awayGame': seasonMatch.awayTeamEspnId == team.espnId,
        })

    if len(seasonMatches) == 0:
        return weekColumns, [], None

    weekByMatchId = {seasonMatch.id: seasonMatch.weekOfSeason for seasonMatch in seasonMatches}

    # Same de-duplication as addSplitPerformanceStats: a re-pulled game leaves
    # repeat split rows, but a player only carries/catches once per play.
    countedPlays = set()
    valuesByPlayerId = {}
    playersById = {}
    # Only for snaps: the team's own offensive snaps in each game, from whoever
    # played the most of them (the percentages are rounded, so a 1-snap "1.0%"
    # would make it a 100-snap game).
    teamSnapsByWeek = {}
    mostSnapsByWeek = {}
    if statKey == "offenseSnaps":
        for usage in playerMatchUsage.objects.filter(
            team = team,
            nflMatch__in = seasonMatches,
            offenseSnaps__gt = 0,
        ).select_related('player'):
            weekNumber = weekByMatchId[usage.nflMatch_id]
            if usage.offenseSnapPct and usage.offenseSnaps > mostSnapsByWeek.get(weekNumber, 0):
                mostSnapsByWeek[weekNumber] = usage.offenseSnaps
                teamSnapsByWeek[weekNumber] = round(usage.offenseSnaps * 100 / usage.offenseSnapPct)
            if usage.player.playerPosition not in TEAM_WEEKLY_SNAP_POSITIONS:
                continue
            playersById[usage.player_id] = usage.player
            valuesByPlayerId.setdefault(usage.player_id, {})[weekNumber] = usage.offenseSnaps
    else:
        splitModel, playValue = TEAM_WEEKLY_STATS[statKey]
        teamFilter = TEAM_WEEKLY_STAT_TEAM_FILTERS[statKey](team) if statKey in TEAM_WEEKLY_STAT_TEAM_FILTERS else Q(play__teamOnOffense = team)
        splitRows = splitModel.objects.filter(
            play__nflMatch__in = seasonMatches,
        ).filter(teamFilter).select_related('play', 'player')
        for statSplit in splitRows:
            if (statSplit.player_id, statSplit.play_id) in countedPlays or playWasNullified(statSplit.play.playDescription):
                continue
            countedPlays.add((statSplit.player_id, statSplit.play_id))
            playersById[statSplit.player_id] = statSplit.player
            playerWeeks = valuesByPlayerId.setdefault(statSplit.player_id, {})
            weekNumber = weekByMatchId[statSplit.play.nflMatch_id]
            playerWeeks[weekNumber] = playerWeeks.get(weekNumber, 0) + playValue(statSplit)

    # Out/not-on-roster only means something for weeks availability was pulled.
    weekNumbers = [weekColumn['week'] for weekColumn in weekColumns]
    weeksWithAvailabilityData = set()
    statusByPlayerWeek = {}
    # Ordered so later report dates overwrite earlier ones, as above.
    for playerId, weekNumber, playerStatus in playerWeekStatus.objects.filter(
        team = team,
        yearOfSeason = int(seasonYear),
        weekOfSeason__in = weekNumbers,
    ).order_by('reportDate', 'id').values_list('player_id', 'weekOfSeason', 'playerStatus'):
        weeksWithAvailabilityData.add(weekNumber)
        statusByPlayerWeek[(playerId, weekNumber)] = playerStatus

    statusLabels = dict(playerWeekStatus.playerStatuses)
    teamRows = []
    for playerId, playerWeeks in valuesByPlayerId.items():
        seasonTotal = sum(playerWeeks.values())
        # Everyone who touched the ball has a touchdown count, mostly zero; only
        # list the players who actually scored.
        if statKey in TEAM_WEEKLY_TD_STATS and seasonTotal == 0:
            continue
        weekCells = []
        for weekNumber in weekNumbers:
            # Recorded plays always win over whatever the availability rows claim.
            if weekNumber in playerWeeks:
                weekCells.append({'state': 'value', 'value': playerWeeks[weekNumber]})
            elif weekNumber not in weeksWithAvailabilityData:
                weekCells.append({'state': 'unknown'})
            elif (playerId, weekNumber) not in statusByPlayerWeek:
                weekCells.append({'state': 'notInRoster', 'label': "Not in Roster"})
            elif statusByPlayerWeek[(playerId, weekNumber)] in playerWeekStatus.outStatuses:
                weekCells.append({'state': 'out', 'label': statusLabels.get(statusByPlayerWeek[(playerId, weekNumber)], "Out")})
            else:
                weekCells.append({'state': 'value', 'value': 0})

        teamRows.append({
            'player': playersById[playerId],
            'seasonTotal': seasonTotal,
            'weekCells': weekCells,
        })

    teamRows.sort(key = lambda teamRow: (-teamRow['seasonTotal'], teamRow['player'].name))

    if statKey == "offenseSnaps":
        # Adding up everyone's snaps would count each snap eleven times over.
        weekTotals = [teamSnapsByWeek.get(weekNumber, 0) for weekNumber in weekNumbers]
    else:
        weekTotals = [sum(playerWeeks.get(weekNumber, 0) for playerWeeks in valuesByPlayerId.values()) for weekNumber in weekNumbers]
    teamTotalRow = {
        'label': "Team Snaps" if statKey == "offenseSnaps" else "Total",
        'seasonTotal': sum(weekTotals),
        'weekTotals': weekTotals,
    }
    return weekColumns, teamRows, teamTotalRow


# Teams page -> Charts tab: what can be charted. unit is (one, several); roles are the
# spokes every chart of that stat has, in order. Everyone else follows them.
TEAM_CHART_RECEIVING_ROLES = ["WR1", "WR2", "TE1", "RB1", "RB2"]
TEAM_CHART_RUSHING_ROLES = ["RB1", "RB2", "QB1"]
TEAM_CHART_STATS = {
    "receivingYards": {"label": "Receiving yards", "unit": ("yard", "yards"), "roles": TEAM_CHART_RECEIVING_ROLES},
    "receptions": {"label": "Receptions", "unit": ("reception", "receptions"), "roles": TEAM_CHART_RECEIVING_ROLES},
    "rushingYards": {"label": "Rush yards", "unit": ("yard", "yards"), "roles": TEAM_CHART_RUSHING_ROLES},
    "rushingAttempts": {"label": "Rush attempts", "unit": ("attempt", "attempts"), "roles": TEAM_CHART_RUSHING_ROLES},
}
# The roles a depth chart fills, as (playerPosition, label, how many).
DEPTH_CHART_ROLES = [(2, "WR", 2), (3, "TE", 1), (4, "RB", 2)]


def depthChartRolePlayers(team, seasonYear):
    # {week: {"WR1": player, ...}} from the depth chart stored for each of the team's
    # games (see depthCharts.py). Games without one are left out.
    roleNames = {(positionLabel, roleIndex + 1): positionLabel + str(roleIndex + 1)
        for playerPosition, positionLabel, roleCount in DEPTH_CHART_ROLES for roleIndex in range(roleCount)}
    rolePlayersByWeek = {}
    for entry in matchDepthChartEntry.objects.filter(team = team, nflMatch__yearOfSeason = int(seasonYear)).select_related('player', 'nflMatch'):
        weekRoles = rolePlayersByWeek.setdefault(entry.nflMatch.weekOfSeason, {})
        if (entry.position, entry.rank) in roleNames:
            weekRoles[roleNames[(entry.position, entry.rank)]] = entry.player
    return rolePlayersByWeek


def yardageRolePlayers(receivingRows, rushingRows):
    # {role: player} for games with no depth chart, from getTeamStatByWeek's season
    # receiving and rushing yards. Wide receivers and tight ends rank by receiving
    # yards; running backs by both together, or a third-down back would come out as
    # RB1 ahead of the starter. Roles nobody fills are left out.
    rolePlayers = {}
    for playerPosition, positionLabel, roleCount in DEPTH_CHART_ROLES:
        playersById = {}
        totalsById = {}
        for teamRow in receivingRows + (rushingRows if positionLabel == "RB" else []):
            if teamRow['player'].playerPosition != playerPosition:
                continue
            playerId = teamRow['player'].id
            playersById[playerId] = teamRow['player']
            totalsById[playerId] = totalsById.get(playerId, 0) + teamRow['seasonTotal']
        rankedIds = sorted(totalsById, key = lambda playerId: -totalsById[playerId])
        for roleIndex, playerId in enumerate(rankedIds[:roleCount]):
            rolePlayers[positionLabel + str(roleIndex + 1)] = playersById[playerId]
    return rolePlayers


def leadPasserByWeek(team, seasonYear):
    # {week: player}: the quarterback who threw the most in each of the team's games.
    # Depth charts are only stored for receivers and backs.
    throwCounts = passerStatSplit.objects.filter(
        play__nflMatch__yearOfSeason = int(seasonYear),
        play__teamOnOffense = team,
        player__playerPosition = 1,
    ).values_list('play__nflMatch__weekOfSeason', 'player_id').annotate(throws = Count('play', distinct = True)).order_by('throws', 'player_id')
    # Ordered so whoever threw the most is written last.
    passerIds = {weekNumber: playerId for weekNumber, playerId, throws in throwCounts}
    passers = player.objects.in_bulk(set(passerIds.values()))
    return {weekNumber: passers[playerId] for weekNumber, playerId in passerIds.items()}


def emptyChartRows(team, seasonYear, weekNumbers, rolePlayers):
    # {player id: row like getTeamStatByWeek's} for players who hold a role but never
    # had any of the stat all season: zeros, or why he wasn't playing.
    if len(rolePlayers) == 0:
        return {}
    weeksWithAvailabilityData = set()
    statusByPlayerWeek = {}
    for playerId, weekNumber, playerStatus in playerWeekStatus.objects.filter(
        team = team,
        yearOfSeason = int(seasonYear),
    ).order_by('reportDate', 'id').values_list('player_id', 'weekOfSeason', 'playerStatus'):
        weeksWithAvailabilityData.add(weekNumber)
        statusByPlayerWeek[(playerId, weekNumber)] = playerStatus

    statusLabels = dict(playerWeekStatus.playerStatuses)
    emptyRows = {}
    for rolePlayer in rolePlayers:
        weekCells = []
        for weekNumber in weekNumbers:
            playerStatus = statusByPlayerWeek.get((rolePlayer.id, weekNumber))
            if playerStatus in playerWeekStatus.outStatuses:
                weekCells.append({'state': 'out', 'label': statusLabels.get(playerStatus, "Out")})
            elif playerStatus == None and weekNumber in weeksWithAvailabilityData:
                weekCells.append({'state': 'notInRoster', 'label': "Not in Roster"})
            else:
                weekCells.append({'state': 'value', 'value': 0})
        emptyRows[rolePlayer.id] = {'player': rolePlayer, 'seasonTotal': 0, 'weekCells': weekCells}
    return emptyRows


def teamChartSpoke(role, teamRow, weekIndex):
    if teamRow == None:
        return {'role': role, 'name': None, 'value': 0, 'note': None}
    weekCell = teamRow['weekCells'][weekIndex]
    return {
        'role': role,
        'name': teamRow['player'].name,
        'value': weekCell.get('value', 0),
        # "Out", "IR", "Not in Roster": why there's nothing, where that's known.
        'note': weekCell.get('label'),
    }


def getTeamStatCharts(team, seasonYear, statKey, startWeek, endWeek, allowed = False):
    # Teams page -> Charts tab: one chart per game the team has played in weeks
    # startWeek..endWeek, each with a spoke per player and the game's total. statKey is
    # one of TEAM_CHART_STATS; its roles come first, then everyone else.
    #
    # A game's roles come from the depth chart just before it, so they can change
    # hands during the season; games without one use the season's yards.
    #
    # allowed = False: the team's own players. Everyone with a catch in the period is
    # on every chart, whether or not he had one that week. Rushing charts only add
    # that game's rushers: a season's one-carry players would flatten every shape.
    # allowed = True: the players the team's defense faced: the opponent's roles, then
    # its other players with any of the stat in that game.
    lastWeek = 22
    chartRoles = TEAM_CHART_STATS[statKey]["roles"]
    teamsByAbbreviation = {nflTeamObj.abbreviation: nflTeamObj for nflTeamObj in nflTeam.objects.all()}
    statsByAbbreviation = {}

    def chartStats(statTeam):
        if statTeam.abbreviation in statsByAbbreviation:
            return statsByAbbreviation[statTeam.abbreviation]
        weekColumns, teamRows, teamTotalRow = getTeamStatByWeek(statTeam, seasonYear, statKey, lastWeek)
        weekNumbers = [weekColumn['week'] for weekColumn in weekColumns]
        rolesByWeek = depthChartRolePlayers(statTeam, seasonYear)
        depthChartWeeks = set(rolesByWeek)
        if any(weekNumber not in depthChartWeeks for weekNumber in weekNumbers):
            receivingRows, rushingRows = [teamRows if yardsKey == statKey else getTeamStatByWeek(statTeam, seasonYear, yardsKey, lastWeek)[1]
                for yardsKey in ("receivingYards", "rushingYards")]
            seasonRoles = yardageRolePlayers(receivingRows, rushingRows)
            for weekNumber in weekNumbers:
                rolesByWeek.setdefault(weekNumber, dict(seasonRoles))
        if "QB1" in chartRoles:
            for weekNumber, passer in leadPasserByWeek(statTeam, seasonYear).items():
                rolesByWeek.setdefault(weekNumber, {})["QB1"] = passer

        rowsByPlayerId = {teamRow['player'].id: teamRow for teamRow in teamRows}
        missingPlayers = {weekRoles[role].id: weekRoles[role] for weekRoles in rolesByWeek.values()
            for role in chartRoles if role in weekRoles and weekRoles[role].id not in rowsByPlayerId}
        rowsByPlayerId.update(emptyChartRows(statTeam, seasonYear, weekNumbers, missingPlayers.values()))
        statsByAbbreviation[statTeam.abbreviation] = (weekNumbers, weekColumns, teamRows, teamTotalRow, rolesByWeek, depthChartWeeks, rowsByPlayerId)
        return statsByAbbreviation[statTeam.abbreviation]

    charts = []
    for weekColumn in chartStats(team)[1]:
        weekNumber = weekColumn['week']
        if not startWeek <= weekNumber <= endWeek:
            continue
        chartTeam = teamsByAbbreviation.get(weekColumn['opponentAbbreviation']) if allowed else team
        if chartTeam == None:
            continue
        chartWeeks, chartColumns, chartRows, chartTotals, rolesByWeek, depthChartWeeks, rowsByPlayerId = chartStats(chartTeam)
        chartIndex = chartWeeks.index(weekNumber)

        # Nobody with any means the game hasn't been played or pulled yet.
        if not any(teamRow['weekCells'][chartIndex].get('value', 0) for teamRow in chartRows):
            continue

        weekRoles = rolesByWeek[weekNumber]
        roleByPlayerId = {rolePlayer.id: role for role, rolePlayer in weekRoles.items()}
        shownIds = {weekRoles[role].id for role in chartRoles if role in weekRoles}
        countedIndexes = [chartIndex] if allowed or chartRoles == TEAM_CHART_RUSHING_ROLES else [weekIndex for weekIndex, week in enumerate(chartWeeks) if startWeek <= week <= endWeek]
        otherRows = []
        for teamRow in chartRows:
            values = [teamRow['weekCells'][weekIndex].get('value', 0) for weekIndex in countedIndexes]
            if teamRow['player'].id not in shownIds and any(values):
                otherRows.append((sum(values), teamRow))
        otherRows.sort(key = lambda otherRow: -otherRow[0])
        charts.append({
            'week': weekNumber,
            'opponent': ("@ " if weekColumn['awayGame'] else "vs ") + weekColumn['opponentAbbreviation'],
            'total': chartTotals['weekTotals'][chartIndex],
            'hasDepthChart': weekNumber in depthChartWeeks,
            'spokes': [teamChartSpoke(role, rowsByPlayerId[weekRoles[role].id] if role in weekRoles else None, chartIndex) for role in chartRoles]
                # A receiver with a carry is still that week's WR1.
                + [teamChartSpoke(roleByPlayerId.get(teamRow['player'].id, teamRow['player'].get_playerPosition_display()), teamRow, chartIndex)
                    for periodTotal, teamRow in otherRows],
        })
    return charts


# Matchup page -> defense tables: hovering a week of these shows the opposing
# players behind the yards allowed. columns are (TEAM_WEEKLY_STATS key, header)
# pairs off the same split model; players are listed most statKey first.
MATCHUP_ALLOWED_PLAYER_STATS = {
    "totalRushYardsAllowed": {"title": "Rushers", "statKey": "rushingYards", "columns": [("rushingYards", "Rush Yds")]},
    "totalPassYardsAllowed": {"title": "Receivers", "statKey": "receivingYards",
        "columns": [("receptions", "Recs"), ("receivingYards", "Rec Yds")]},
}


def getPlayerYardsAllowedByWeek(team, seasonYear, statKeys, sortStatKey, weekNumbers):
    # {week: {'opponent': "@DAL", 'players': [{'player', 'statValues'}, ...]}} for each
    # of the team's games in weekNumbers: the opponent's players' statKeys against
    # this defense (statValues in the same order), most sortStatKey first. statKeys
    # must share a split model. Counted like getTeamStatByWeek (one play per
    # player, nothing on a nullified play); weeks without play-by-play are left out.
    seasonMatches = list(nflMatch.objects.filter(
        yearOfSeason = int(seasonYear),
        weekOfSeason__in = list(weekNumbers),
    ).filter(
        Q(homeTeamEspnId = team.espnId) | Q(awayTeamEspnId = team.espnId)
    ))
    if len(seasonMatches) == 0:
        return {}

    abbreviationsByEspnId = dict(nflTeam.objects.values_list('espnId', 'abbreviation'))
    opponentByMatchId = {}
    for seasonMatch in seasonMatches:
        if seasonMatch.awayTeamEspnId == team.espnId:
            opponentByMatchId[seasonMatch.id] = "@" + abbreviationsByEspnId.get(seasonMatch.homeTeamEspnId, "?")
        else:
            opponentByMatchId[seasonMatch.id] = abbreviationsByEspnId.get(seasonMatch.awayTeamEspnId, "?")
    weekByMatchId = {seasonMatch.id: seasonMatch.weekOfSeason for seasonMatch in seasonMatches}

    splitModel = TEAM_WEEKLY_STATS[statKeys[0]][0]
    playValues = [TEAM_WEEKLY_STATS[statKey][1] for statKey in statKeys]
    countedPlays = set()
    playersById = {}
    valuesByMatchPlayer = {}
    for statSplit in splitModel.objects.filter(
        play__nflMatch__in = seasonMatches,
    ).exclude(play__teamOnOffense = team).select_related('play', 'player'):
        if (statSplit.player_id, statSplit.play_id) in countedPlays or playWasNullified(statSplit.play.playDescription):
            continue
        countedPlays.add((statSplit.player_id, statSplit.play_id))
        playersById[statSplit.player_id] = statSplit.player
        matchKey = (statSplit.play.nflMatch_id, statSplit.player_id)
        playerValues = valuesByMatchPlayer.setdefault(matchKey, [0] * len(statKeys))
        for valueIndex, playValue in enumerate(playValues):
            playerValues[valueIndex] += playValue(statSplit)

    playersByWeek = {}
    sortIndex = statKeys.index(sortStatKey)
    for (matchId, playerId), playerValues in valuesByMatchPlayer.items():
        weekEntry = playersByWeek.setdefault(weekByMatchId[matchId], {'opponent': opponentByMatchId[matchId], 'players': []})
        weekEntry['players'].append({'player': playersById[playerId], 'statValues': playerValues})
    for weekEntry in playersByWeek.values():
        weekEntry['players'].sort(key = lambda playerEntry: (-playerEntry['statValues'][sortIndex], playerEntry['player'].name))
    return playersByWeek


def getPlayersForPerformanceFilters(seasonYear, team, playerPosition):
    # Feeds the Performances tab's player dropdown: who was on this team, at this
    # position, in this season. Deliberately never falls back to player.team -
    # that field holds whichever squad the player was last pulled with, so a
    # season with no data of its own used to list every player currently sitting
    # on the team, dragging in people who never played for them.
    seasonPlayerIds = set(playerWeekStatus.objects.filter(
        yearOfSeason = int(seasonYear),
        team = team,
    ).values_list('player', flat = True).distinct())

    # Snaps taken for this team count too, so a player ESPN left out of the game
    # roster feed still shows up.
    for splitModel in [passerStatSplit, rusherStatSplit, receiverStatSplit]:
        seasonPlayerIds.update(splitModel.objects.filter(
            play__nflMatch__yearOfSeason = int(seasonYear),
            play__teamOnOffense = team,
        ).values_list('player', flat = True).distinct())

    if len(seasonPlayerIds) == 0:
        return []

    return list(player.objects.filter(
        id__in = list(seasonPlayerIds),
        playerPosition = playerPosition,
    ).order_by('name'))


def getStartOfSeasonRoster(team, seasonYear):
    # "The roster at the start of the year" is the week 1 game roster, which the
    # availability pulls already store as playerWeekStatus rows. A season we
    # haven't reached (or pulled) yet has none, so fall back to the team's
    # current roster from ESPN and report which one the caller got.
    weekOneStatuses = playerWeekStatus.objects.filter(
        team = team,
        yearOfSeason = int(seasonYear),
        weekOfSeason = 1,
    ).select_related('player')

    if len(weekOneStatuses) > 0:
        # A player can hold several rows for one week (the injury pull records one
        # per report date), so list each of them once.
        rosterByPlayerId = {}
        for weekOneStatus in weekOneStatuses:
            rosterByPlayerId[weekOneStatus.player_id] = weekOneStatus.player
        roster = sorted(rosterByPlayerId.values(), key = lambda p: (p.playerPosition, p.name))
        return roster, "week1"

    roster = pullTeamRosterFromApi(team)
    if len(roster) == 0:
        return [], "none"

    return roster, "current"


def getPlayersByPositionForSeason(playerPosition, seasonYear):
    # A player counts as part of a season if they turned up on a game roster that
    # year, which is what the playerWeekStatus rows record. They also carry the
    # team the player was with, so the list can show that rather than whichever
    # team the player sits on today.
    seasonStatuses = playerWeekStatus.objects.filter(
        yearOfSeason = int(seasonYear),
    ).select_related('team').order_by('weekOfSeason')

    teamThatSeasonByPlayerId = {}
    for status in seasonStatuses:
        # Later weeks overwrite earlier ones, so a player who was traded mid-season
        # is listed under the team they finished it with.
        teamThatSeasonByPlayerId[status.player_id] = status.team

    # No week data stored for that season (one we haven't reached or pulled yet):
    # fall back to everyone at the position so the tab still lists something.
    if len(teamThatSeasonByPlayerId) == 0:
        playersAtPosition = list(player.objects.filter(playerPosition = playerPosition).select_related('team'))
        for playerObj in playersAtPosition:
            playerObj.seasonTeam = playerObj.team
        return sortPlayersByTeamThenName(playersAtPosition), "allSeasons"

    playersAtPosition = list(player.objects.filter(
        playerPosition = playerPosition,
        id__in = list(teamThatSeasonByPlayerId.keys()),
    ))
    for playerObj in playersAtPosition:
        playerObj.seasonTeam = teamThatSeasonByPlayerId[playerObj.id]

    return sortPlayersByTeamThenName(playersAtPosition), "season"


def sortPlayersByTeamThenName(playersToSort):
    return sorted(playersToSort, key = lambda p: (p.seasonTeam.abbreviation if p.seasonTeam else "", p.name))


def pullTeamRosterFromApi(team):
    roster, movedPlayers = refreshTeamRosterFromApi(team)
    return roster


def refreshTeamRosterFromApi(team):
    # ESPN's team roster endpoint only ever serves the CURRENT roster. It accepts
    # a ?season= parameter and echoes it back, but the athlete list comes back
    # empty for any past season, so there is no year to pass in here.
    #
    # Storing it is what moves player.team on to the player's current team, and
    # that foreign key is the "Team" every other page shows. Returns the roster
    # plus who it moved: [{name, position, fromTeam, toTeam}, ...].
    teamRosterUrl = 'https://site.api.espn.com/apis/site/v2/sports/football/nfl/teams/' + str(team.espnId) + '/roster'
    try:
        rosterSubsections = requests.get(teamRosterUrl, timeout = 30).json()['athletes']
    except Exception as e:
        print("Team roster request failed for " + teamRosterUrl + ": " + str(e))
        return [], []

    rosteredEspnIds = []
    for subsection in rosterSubsections:
        for athlete in subsection['items']:
            rosteredEspnIds.append(int(athlete['id']))

    # Note each player's team before the update so the caller can say who moved.
    previousTeamByEspnId = {}
    for espnId, previousTeamAbbreviation in player.objects.filter(espnId__in = rosteredEspnIds).values_list('espnId', 'team__abbreviation'):
        previousTeamByEspnId[espnId] = previousTeamAbbreviation

    for subsection in rosterSubsections:
        players.updatePlayerAthletesFromTeamRoster(subsection, team.espnId)

    # Filter on the ids ESPN just listed rather than player.team: that foreign
    # key accumulates everyone who has ever been assigned to the team.
    roster = sorted(player.objects.filter(espnId__in = rosteredEspnIds), key = lambda p: (p.playerPosition, p.name))

    movedPlayers = []
    for rosteredPlayer in roster:
        # Not in the database before this pull means a new player, not a move.
        if rosteredPlayer.espnId in previousTeamByEspnId and previousTeamByEspnId[rosteredPlayer.espnId] != team.abbreviation:
            movedPlayers.append({
                'name': rosteredPlayer.name,
                'position': rosteredPlayer.get_playerPosition_display(),
                'fromTeam': previousTeamByEspnId[rosteredPlayer.espnId] or "none",
                'toTeam': team.abbreviation,
            })

    return roster, movedPlayers


def fetchGameRoster(matchId, teamId):
    # ESPN only publishes a game roster once the game is close to (or past)
    # kickoff; before that it answers 404 with an error payload. Return None in
    # that case so callers can say "not available yet" instead of blowing up on
    # a missing 'entries' key.
    gameRosterUrl = 'http://sports.core.api.espn.com/v2/sports/football/leagues/nfl/events/' + str(matchId) + '/competitions/' + str(matchId) + '/competitors/' + str(teamId) + '/roster'
    try:
        # Timeout so one hung ESPN request can't stall a background pull forever.
        rosterData = requests.get(gameRosterUrl, timeout = 30).json()
    except Exception as e:
        print("Game roster request failed for " + gameRosterUrl + ": " + str(e))
        return None

    if not isinstance(rosterData, dict) or 'entries' not in rosterData:
        print("No game roster published yet at " + gameRosterUrl)
        return None

    return rosterData


def getMatchDateForTeamWeek(team, seasonYear, seasonWeek):
    # Availability rows describe how a team went into a given game, so that
    # game's date is what they get stamped with. Kickoff is stored in UTC, and a
    # Sunday night game is already Monday there, so read it in US Central first.
    seasonMatch = nflMatch.objects.filter(
        yearOfSeason = int(seasonYear),
        weekOfSeason = int(seasonWeek),
    ).filter(
        Q(homeTeamEspnId = team.espnId) | Q(awayTeamEspnId = team.espnId)
    ).first()

    if seasonMatch == None or seasonMatch.datePlayed == None:
        return None

    return seasonMatch.datePlayed.astimezone(ZoneInfo('America/Chicago')).date()


def processGameRosterForAvailability(rosterData, team, seasonYear, seasonWeek):
    athletesAndAvailability = []
    print(seasonWeek)
    matchDate = getMatchDateForTeamWeek(team, seasonYear, seasonWeek)
    # ESPN publishes the game roster before kickoff with every player at valid:
    # false - it only marks who got on the field once the game is played - and
    # the inactives flagged with didNotPlay. Until anyone on the roster is valid,
    # valid says nothing, so only didNotPlay counts; reading it as Out showed the
    # whole team Out minutes before kickoff.
    participationPublished = any(athlete.get('valid') == True for athlete in rosterData['entries'])
    for athlete in rosterData['entries']:

        playerObj = None
        try:
            playerObj = player.objects.get(espnId = athlete['playerId'])
        except:
                pass
        if playerObj == None:
            playerObj = players.createPlayerAthletesFromGameRoster(athlete, team.espnId)

        gameDayStatus = 4 if athlete['didNotPlay'] == True or (participationPublished and athlete['valid'] == False) else 1
        playerWeekStatusObj = setGameDayStatus(playerObj, team, seasonYear, seasonWeek, matchDate, gameDayStatus)

        athletesAndAvailability.append([playerObj, playerWeekStatusObj])

    athletesAndAvailability = addGameParticipantsToAvailability(athletesAndAvailability, team, seasonYear, seasonWeek)
    athletesAndAvailability = sorted(athletesAndAvailability, key = lambda x: x[0].playerPosition)
    return athletesAndAvailability


def setGameDayStatus(playerObj, team, seasonYear, seasonWeek, matchDate, gameDayStatus):
    # The game roster is the final word on whether a player was available for the
    # game, so it owns the row dated on game day and overwrites it on every pull.
    # The injury pull's rows from the days before are left alone as the history of
    # the week. Reusing whatever row the week already held instead kept the injury
    # pull's status: a receiver reported Out on Friday still showed Out after
    # playing on Sunday, and no fresh pull could change it.
    gameDayRows = playerWeekStatus.objects.filter(
        player = playerObj, team = team, yearOfSeason = seasonYear, weekOfSeason = seasonWeek, reportDate = matchDate,
    )
    # Older pulls left some weeks with the same row several times over, so every
    # one of them gets the status rather than just the first.
    gameDayRows.exclude(playerStatus = gameDayStatus).update(playerStatus = gameDayStatus)

    gameDayRow = gameDayRows.order_by('id').first()
    if gameDayRow == None:
        gameDayRow = playerWeekStatus.objects.create(
            player = playerObj,
            team = team,
            weekOfSeason = seasonWeek,
            yearOfSeason = seasonYear,
            reportDate = matchDate,
            playerStatus = gameDayStatus,
        )
    return gameDayRow


def addGameParticipantsToAvailability(athletesAndAvailability, team, seasonYear, seasonWeek):
    # ESPN's game roster feed is not always complete: it lists LAR by last name
    # for every 2025 week and never includes Davante Adams, even in games where
    # he caught a touchdown. Anyone our own play data has on the field for that
    # game was plainly available, so fill those gaps in from the stat splits.
    seasonMatch = nflMatch.objects.filter(
        yearOfSeason = int(seasonYear),
        weekOfSeason = int(seasonWeek),
    ).filter(
        Q(homeTeamEspnId = team.espnId) | Q(awayTeamEspnId = team.espnId)
    ).first()

    if seasonMatch == None:
        return athletesAndAvailability

    alreadyListedPlayerIds = set()
    for athleteRow in athletesAndAvailability:
        alreadyListedPlayerIds.add(athleteRow[0].id)

    # Only the offensive splits identify a player's own team: the passer, rusher
    # and receiver on a play are always the team on offense. Returners are not -
    # a punt or kickoff is returned by the side that is NOT on offense, so
    # including them here credited every returner to their opponent.
    participantPlayerIds = set()
    for splitModel in [passerStatSplit, rusherStatSplit, receiverStatSplit]:
        participantPlayerIds.update(splitModel.objects.filter(
            play__nflMatch = seasonMatch,
            play__teamOnOffense = team,
        ).values_list('player', flat = True).distinct())

    missingPlayerIds = participantPlayerIds - alreadyListedPlayerIds
    if len(missingPlayerIds) == 0:
        return athletesAndAvailability

    matchDate = getMatchDateForTeamWeek(team, seasonYear, seasonWeek)
    for playerObj in player.objects.filter(id__in = list(missingPlayerIds)):
        # They took a snap, so they were available whatever the feed left out.
        playerWeekStatusObj = setGameDayStatus(playerObj, team, seasonYear, seasonWeek, matchDate, 1)
        print("Availability recovered from play data for " + playerObj.name + " (week " + str(seasonWeek) + ")")
        athletesAndAvailability.append([playerObj, playerWeekStatusObj])

    return athletesAndAvailability


# ---------------------------------------------------------------------------
# Game data pulls (Pull Data -> Game Data)
#
# Each game is ten-odd ESPN requests (status, odds, scores, stats, drives and
# every page of plays), so even one week runs past what one web request can
# take. Like the availability pull below, the Pull Data page drives it: for each
# week in the range it asks gameIdsForWeek for the week's games, then calls
# pullGameData for each game through a short ajax request.
# ---------------------------------------------------------------------------

# The page waits this long between games.
GAME_PULL_DELAY_SECONDS = 1

# Weeks 19-22 on the page are the playoffs, which ESPN files as season type 3
# with its own week numbers. Its week 4 is the Pro Bowl, so the Super Bowl is 5.
PLAYOFF_ESPN_WEEKS = {19: 1, 20: 2, 21: 3, 22: 5}


def gameIdsForWeek(seasonYear, weekOfSeason):
    seasonType, espnWeek = (3, PLAYOFF_ESPN_WEEKS[weekOfSeason]) if weekOfSeason in PLAYOFF_ESPN_WEEKS else (2, weekOfSeason)
    weekUrl = 'https://sports.core.api.espn.com/v2/sports/football/leagues/nfl/seasons/' + str(seasonYear) + '/types/' + str(seasonType) + '/weeks/' + str(espnWeek) + '/events'
    weekData = requests.get(weekUrl, timeout = 30).json()
    return [re.search(r'/events/(\d+)', link['$ref']).group(1) for link in weekData['items']]


def _gameDataProblems(exception):
    # processGameData raises Exception([[heading, detail, data, id], ...]) for
    # the parts of a game it couldn't store. Anything else is a plain crash.
    if not exception.args or not isinstance(exception.args[0], list):
        return [{"heading": str(exception), "detail": "", "data": ""}]

    problems = []
    for problem in exception.args[0]:
        if isinstance(problem, str):
            problems.append({"heading": problem, "detail": "", "data": ""})
            continue
        data = problem[2] if len(problem) > 2 else ""
        problems.append({
            "heading": str(problem[0]),
            "detail": str(problem[1]) if len(problem) > 1 else "",
            "data": data if isinstance(data, str) else json.dumps(data, indent = 1, default = str),
        })
    return problems


def pullGameData(seasonYear, weekOfSeason, gameEspnId):
    # One step of a pull: the game's match, both team performances and its plays.
    gameUrl = 'http://sports.core.api.espn.com/v2/sports/football/leagues/nfl/events/' + str(gameEspnId) + '?lang=en&region=us'
    gameData = requests.get(gameUrl, timeout = 30).json()
    competitors = gameData['competitions'][0]['competitors']
    label = nflTeam.objects.get(espnId = competitors[0]['id']).abbreviation + " vs. " + nflTeam.objects.get(espnId = competitors[1]['id']).abbreviation

    try:
        processGameData(gameData, weekOfSeason, seasonYear)
    except Exception as e:
        traceback.print_exc()
        return {"status": "error", "label": label, "problems": _gameDataProblems(e)}
    return {"status": "pulled", "label": label}


# ---------------------------------------------------------------------------
# Player-availability pulls across every team and/or the whole season
#
# These are one ESPN roster request per team-week - minutes of work, far past
# what one web request can take - and PythonAnywhere doesn't run threads started
# from a web app. So the players page drives the pull itself: getPlayers hands
# it availabilityPullSteps, it calls pullTeamWeekAvailability for each step
# through a short ajax request, pausing between them, and then reads what was
# stored back with buildAvailabilityFromDatabase.
# ---------------------------------------------------------------------------

# Paced so the host's proxy is less likely to rate limit us: the page waits
# this long between ESPN roster requests.
AVAILABILITY_REQUEST_DELAY_SECONDS = 6


def _availabilityStatusEntry(status):
    # status is either a playerWeekStatus row or one of the "Bye"/"Not in Roster"
    # marker strings produced while walking the season. The date rides along so
    # the page can show when a status was reported.
    if isinstance(status, str):
        return {"token": status, "label": status, "date": ""}

    return {
        "token": "out" if status.isOut() else "available",
        "label": status.get_playerStatus_display(),
        "date": status.reportDate.strftime("%b %-d") if status.reportDate else "",
    }


def _serializeAvailabilityRow(playerObj, team, statusList):
    # The team is the one whose roster the row was stored under, not player.team:
    # that is where the player is today, which for a past season (or a stale
    # record) is not where they were that week.
    return {
        "espnId": playerObj.espnId,
        "name": playerObj.name,
        "team": team.abbreviation,
        "position": playerObj.get_playerPosition_display(),
        "isStarter": playerObj.isStarter,
        "starPlayer": playerObj.starPlayer,
        "statuses": [_availabilityStatusEntry(s) for s in statusList],
    }


def _teamsForAvailability(teamAbbreviation):
    if teamAbbreviation == "ALL":
        return list(nflTeam.objects.all().order_by("abbreviation"))
    return [nflTeam.objects.get(abbreviation = teamAbbreviation)]


def _availabilityWeekNumbers(seasonYear, weekRaw):
    # Week "100" is the dropdown's ALL: the whole regular season.
    if str(weekRaw) == "100":
        endRangeWeek = 12 if int(seasonYear) == 2024 else 19
        return list(range(1, endRangeWeek))
    return [int(weekRaw)]


def _matchesForTeam(team, seasonYear, weekNumbers):
    return nflMatch.objects.filter(
        yearOfSeason = int(seasonYear),
        weekOfSeason__in = weekNumbers,
    ).filter(
        Q(homeTeamEspnId = team.espnId) | Q(awayTeamEspnId = team.espnId)
    )


def availabilityPullSteps(seasonYear, weekRaw, teamAbbreviation):
    # [[team abbreviation, week], ...] for every team-week the pull covers, in
    # order. Bye weeks are left out so every step is one ESPN request.
    weekNumbers = _availabilityWeekNumbers(seasonYear, weekRaw)
    steps = []
    for s_team in _teamsForAvailability(teamAbbreviation):
        playedWeeks = set(_matchesForTeam(s_team, seasonYear, weekNumbers).values_list('weekOfSeason', flat = True))
        for weekNumber in weekNumbers:
            if weekNumber in playedWeeks:
                steps.append([s_team.abbreviation, weekNumber])
    return steps


def pullTeamWeekAvailability(seasonYear, weekOfSeason, team):
    # One step of a pull: the team's game roster for that week, stored as
    # playerWeekStatus rows. "notPublished" means ESPN has no roster for the
    # game yet (it publishes them around kickoff).
    selectedMatch = _matchesForTeam(team, seasonYear, [weekOfSeason]).first()
    if selectedMatch == None:
        return {"status": "bye", "players": 0}

    gameRosterData = fetchGameRoster(selectedMatch.espnId, team.espnId)
    if gameRosterData is None:
        return {"status": "notPublished", "players": 0}

    weekAvailability = processGameRosterForAvailability(gameRosterData, team, seasonYear, weekOfSeason)
    return {"status": "pulled", "players": len(weekAvailability)}


# ---------------------------------------------------------------------------
# Database cleanup (Pull Data -> Database Cleanup)
#
# Two problems that re-pulling data can leave behind:
#   * duplicate rows. Re-running a match pull writes a second set of stat splits
#     for every play, and the availability pull used to add another
#     playerWeekStatus row each time it ran.
#   * players credited to the wrong team. An earlier version of the availability
#     recovery read returner splits as well as offensive ones, but a punt or
#     kickoff is returned by the side that is NOT on offense, so every returner
#     was also written in under their opponent.
# Both are found and removed here rather than by hand. Everything runs as a dry
# run first so the page can say what it would delete before anything goes.
# ---------------------------------------------------------------------------

STAT_SPLIT_MODELS_TO_DEDUPLICATE = [passerStatSplit, rusherStatSplit, receiverStatSplit, returnerStatSplit]

# Play types whose return is always made by the team without the ball: punts and
# their muffed variants, interception returns, and defensive fumble recoveries.
# Kickoffs are left out on purpose - they are logged with the receiving team on
# offence about as often as not, so they prove nothing.
RETURN_TYPES_BY_TEAM_NOT_ON_OFFENSE = [24, 25, 26, 27, 15, 16, 19, 20]

DELETE_CHUNK_SIZE = 500


def findDuplicateWeekStatusIds():
    # Only rows that are the same record twice over: same player, team, week,
    # status AND report date. The injury pull deliberately writes a row per
    # report date so a status can be traced through the week, and every one of
    # those dates is kept - a player who was Out on Thursday and Out again on
    # Saturday keeps both rows. What goes is the identical, same-day repeats the
    # availability pull used to add on every run.
    seenRecords = set()
    duplicateIds = []
    for rowId, playerId, teamId, seasonYear, weekOfSeason, playerStatus, reportDate in playerWeekStatus.objects.order_by('id').values_list(
        'id', 'player_id', 'team_id', 'yearOfSeason', 'weekOfSeason', 'playerStatus', 'reportDate'
    ):
        recordKey = (playerId, teamId, seasonYear, weekOfSeason, playerStatus, reportDate)
        if recordKey in seenRecords:
            duplicateIds.append(rowId)
        else:
            seenRecords.add(recordKey)

    return duplicateIds


def findWrongTeamWeekStatusIds():
    # Which team a player took an offensive snap for is proof of the side they
    # were on: the passer, rusher and receiver on a play are always the team with
    # the ball. Returners are not, which is what caused these rows.
    offensiveTeamsByPlayerWeek = {}
    offensiveTeamsByPlayerSeason = {}
    for splitModel in [passerStatSplit, rusherStatSplit, receiverStatSplit]:
        for playerId, teamOnOffenseId, seasonYear, weekOfSeason in splitModel.objects.values_list(
            'player_id', 'play__teamOnOffense_id', 'play__nflMatch__yearOfSeason', 'play__nflMatch__weekOfSeason'
        ):
            offensiveTeamsByPlayerWeek.setdefault((playerId, seasonYear, weekOfSeason), set()).add(teamOnOffenseId)
            offensiveTeamsByPlayerSeason.setdefault((playerId, seasonYear), set()).add(teamOnOffenseId)

    # Who took the field in each game, so a player who only returned a kick can
    # still be tied to the match they appeared in.
    returnerEvidenceByPlayerWeek = {}
    for playerId, playType, teamOnOffenseId, seasonYear, weekOfSeason in returnerStatSplit.objects.values_list(
        'player_id', 'play__playType', 'play__teamOnOffense_id', 'play__nflMatch__yearOfSeason', 'play__nflMatch__weekOfSeason'
    ):
        returnerEvidenceByPlayerWeek.setdefault((playerId, seasonYear, weekOfSeason), []).append((playType, teamOnOffenseId))

    playersInMatch = {}
    for splitModel in [passerStatSplit, rusherStatSplit, receiverStatSplit, returnerStatSplit]:
        for playerId, seasonYear, weekOfSeason in splitModel.objects.values_list(
            'player_id', 'play__nflMatch__yearOfSeason', 'play__nflMatch__weekOfSeason'
        ):
            playersInMatch.setdefault((playerId, seasonYear, weekOfSeason), True)

    opponentByTeamWeek = {}
    for homeEspnId, awayEspnId, seasonYear, weekOfSeason in nflMatch.objects.values_list(
        'homeTeamEspnId', 'awayTeamEspnId', 'yearOfSeason', 'weekOfSeason'
    ):
        opponentByTeamWeek[(homeEspnId, seasonYear, weekOfSeason)] = awayEspnId
        opponentByTeamWeek[(awayEspnId, seasonYear, weekOfSeason)] = homeEspnId

    teamIdByEspnId = {}
    espnIdByTeamId = {}
    for teamId, espnId in nflTeam.objects.values_list('id', 'espnId'):
        teamIdByEspnId[espnId] = teamId
        espnIdByTeamId[teamId] = espnId

    wrongTeamIds = []
    for rowId, playerId, teamId, seasonYear, weekOfSeason in playerWeekStatus.objects.filter(
        team__isnull = False
    ).values_list('id', 'player_id', 'team_id', 'yearOfSeason', 'weekOfSeason'):
        weekKey = (playerId, seasonYear, weekOfSeason)
        offensiveTeamsThisWeek = offensiveTeamsByPlayerWeek.get(weekKey, set())

        # Took an offensive snap that week, but for somebody else. Nobody plays
        # offence for a team they are not on, so this row cannot be right.
        if offensiveTeamsThisWeek and teamId not in offensiveTeamsThisWeek:
            wrongTeamIds.append(rowId)
            continue

        # No offensive snap that week to judge by - a returner, say. Romeo Doubs
        # returned Bears punts in week 14 and caught nothing, so the test above
        # stays silent while he sits in Chicago's dropdown. Strike the row only on
        # three-way evidence: he never played offence for this team all season, he
        # did play offence for the team they faced that week, and he was actually
        # on the field in that game.
        if offensiveTeamsThisWeek or teamId in offensiveTeamsByPlayerSeason.get((playerId, seasonYear), set()):
            continue

        opponentEspnId = opponentByTeamWeek.get((espnIdByTeamId.get(teamId, None), seasonYear, weekOfSeason), None)
        opponentTeamId = teamIdByEspnId.get(opponentEspnId, None)

        if weekKey in playersInMatch and opponentTeamId != None and opponentTeamId in offensiveTeamsByPlayerSeason.get((playerId, seasonYear), set()):
            wrongTeamIds.append(rowId)
            continue

        # Still nothing? Then it is a pure returner, who never takes an offensive
        # snap all year - Myles Price returns kicks for Minnesota and catches
        # nothing. A punt or a turnover return is always made by the side that is
        # NOT on offence (5714 of 5840 punt returns in this database), so those
        # plays place the returner on the opposite team from the one with the
        # ball. Kickoffs are logged inconsistently and are ignored here.
        impliedTeamIds = set()
        for playType, teamOnOffenseId in returnerEvidenceByPlayerWeek.get(weekKey, []):
            if playType in RETURN_TYPES_BY_TEAM_NOT_ON_OFFENSE:
                offenseEspnId = espnIdByTeamId.get(teamOnOffenseId, None)
                returningEspnId = opponentByTeamWeek.get((offenseEspnId, seasonYear, weekOfSeason), None)
                returningTeamId = teamIdByEspnId.get(returningEspnId, None)
                if returningTeamId != None:
                    impliedTeamIds.add(returningTeamId)

        if len(impliedTeamIds) > 0 and teamId not in impliedTeamIds:
            wrongTeamIds.append(rowId)

    return wrongTeamIds


def duplicateStatSplitRows(splitModel, seasonYear = None):
    # A player throws, carries, catches or returns the ball at most once on a
    # given play, so every row but one for a play is a re-pull. The newest row
    # is the one kept: where the copies differ it is the newest that has the
    # touchdown flag and the tenure the older ones were written without.
    # Returns (row id, season) for each row to go.
    splitRows = splitModel.objects.all()
    if seasonYear != None:
        splitRows = splitRows.filter(play__nflMatch__yearOfSeason = int(seasonYear))

    seenPlays = set()
    duplicateRows = []
    for rowId, playerId, playId, rowSeason in splitRows.order_by('-id').values_list('id', 'player_id', 'play_id', 'play__nflMatch__yearOfSeason'):
        playKey = (playerId, playId)
        if playKey in seenPlays:
            duplicateRows.append((rowId, rowSeason))
        else:
            seenPlays.add(playKey)

    return duplicateRows


def findDuplicateStatSplitIds(splitModel):
    return [rowId for rowId, rowSeason in duplicateStatSplitRows(splitModel)]


def describeWeekStatusRows(rowIds, sampleSize = 8):
    samples = []
    for weekStatus in playerWeekStatus.objects.filter(id__in = rowIds[:sampleSize]).select_related('player', 'team', 'player__team'):
        samples.append({
            'name': weekStatus.player.name,
            'listedTeam': weekStatus.team.abbreviation if weekStatus.team else "?",
            'rosterTeam': weekStatus.player.team.abbreviation if weekStatus.player.team else "?",
            'season': weekStatus.yearOfSeason,
            'week': weekStatus.weekOfSeason,
        })
    return samples


def findUndatedWeekStatusRows():
    # Rows the availability pull wrote before it stamped a date. Grouped by the
    # game they belong to so each group needs only one schedule lookup.
    undatedRowIdsByMatchKey = {}
    for rowId, teamId, seasonYear, weekOfSeason in playerWeekStatus.objects.filter(
        reportDate__isnull = True,
        team__isnull = False,
    ).values_list('id', 'team_id', 'yearOfSeason', 'weekOfSeason'):
        undatedRowIdsByMatchKey.setdefault((teamId, seasonYear, weekOfSeason), []).append(rowId)

    return undatedRowIdsByMatchKey


def backfillWeekStatusDates(applyChanges = False):
    undatedRowIdsByMatchKey = findUndatedWeekStatusRows()

    teamsById = {}
    for team in nflTeam.objects.all():
        teamsById[team.id] = team

    datedRowCount = 0
    undatableRowCount = 0
    for (teamId, seasonYear, weekOfSeason), rowIds in undatedRowIdsByMatchKey.items():
        team = teamsById.get(teamId, None)
        matchDate = getMatchDateForTeamWeek(team, seasonYear, weekOfSeason) if team else None
        if matchDate == None:
            # No match on file for that team and week, so there is no date to give.
            undatableRowCount += len(rowIds)
            continue

        datedRowCount += len(rowIds)
        if applyChanges:
            for chunkStart in range(0, len(rowIds), DELETE_CHUNK_SIZE):
                playerWeekStatus.objects.filter(
                    id__in = rowIds[chunkStart:chunkStart + DELETE_CHUNK_SIZE]
                ).update(reportDate = matchDate)

    return {'applied': applyChanges, 'datedRowCount': datedRowCount, 'undatableRowCount': undatableRowCount}


def runPlayerDataCleanup(applyChanges = False):
    # Always works out what is wrong first; only deletes when asked to.
    duplicateWeekStatusIds = findDuplicateWeekStatusIds()
    wrongTeamWeekStatusIds = findWrongTeamWeekStatusIds()

    # A row can be both a duplicate and wrongly attributed; count it once.
    duplicateWeekStatusIdSet = set(duplicateWeekStatusIds)
    wrongTeamWeekStatusIds = [rowId for rowId in wrongTeamWeekStatusIds if rowId not in duplicateWeekStatusIdSet]

    splitDuplicates = []
    for splitModel in STAT_SPLIT_MODELS_TO_DEDUPLICATE:
        splitDuplicates.append({
            'model': splitModel,
            'label': splitModel.__name__,
            'ids': findDuplicateStatSplitIds(splitModel),
        })

    cleanupReport = {
        'applied': applyChanges,
        'duplicateWeekStatusCount': len(duplicateWeekStatusIds),
        'wrongTeamWeekStatusCount': len(wrongTeamWeekStatusIds),
        'wrongTeamSamples': describeWeekStatusRows(wrongTeamWeekStatusIds),
        'duplicateSplitCounts': [{'label': entry['label'], 'count': len(entry['ids'])} for entry in splitDuplicates],
        'duplicateSplitTotal': sum(len(entry['ids']) for entry in splitDuplicates),
    }
    cleanupReport['totalRows'] = (
        cleanupReport['duplicateWeekStatusCount']
        + cleanupReport['wrongTeamWeekStatusCount']
        + cleanupReport['duplicateSplitTotal']
    )

    if not applyChanges:
        return cleanupReport

    deleteRowsInChunks(playerWeekStatus, duplicateWeekStatusIds)
    deleteRowsInChunks(playerWeekStatus, wrongTeamWeekStatusIds)
    for entry in splitDuplicates:
        deleteRowsInChunks(entry['model'], entry['ids'])

    return cleanupReport


def deleteRowsInChunks(rowModel, rowIds):
    # Chunked so the delete doesn't build one enormous IN (...) clause.
    for chunkStart in range(0, len(rowIds), DELETE_CHUNK_SIZE):
        rowModel.objects.filter(id__in = rowIds[chunkStart:chunkStart + DELETE_CHUNK_SIZE]).delete()


# ---------------------------------------------------------------------------
# Stat split repair (manage.py repairPlayStatSplitsCommand)
#
# Three things were wrong with the stored passer, rusher and receiver rows:
#   * repeat rows. Splits were first written when the Plays page was opened,
#     behind a check-then-write that a second request could get past while the
#     first was still asking ESPN for the play, so the weeks stored back then
#     (2025 weeks 1-4 mostly) hold up to 35 copies of a row.
#   * the yards column. ESPN's play participants used to carry a "stats" list,
#     which is the player's total for the whole game, and that was stored on
#     every one of that player's plays (2023, 2024, 2025 weeks 1-5). Rows written since
#     ESPN dropped the list hold the play's statYardage, which counts penalty
#     yards and still doesn't add up to the box score.
#   * interceptions had no passer row at all: the writer only took completions,
#     incompletions and sacks.
# The writers are fixed; this brings the rows already stored into line with
# what they write now. Like the cleanup above it works out what it would change
# first and only touches the database when asked to.
# ---------------------------------------------------------------------------

# Enough of a play for the ...YardsForSplit functions, without loading the row.
storedPlay = namedtuple('storedPlay', ['playType', 'playDescription', 'yardsFromEndzone'])

STAT_SPLIT_YARDS_COLUMNS = [
    (passerStatSplit, 'passingYards', lambda play, playerRole, playerName: passingYardsForSplit(play)),
    (rusherStatSplit, 'rushingYards', lambda play, playerRole, playerName: rushingYardsForSplit(play)),
    (receiverStatSplit, 'receivingYards', lambda play, playerRole, playerName: receivingYardsForSplit(play, playerRole, playerName)),
]

# Where the passer is named on an interception: "J.Allen pass deep middle
# intended for D.Harty INTERCEPTED by J.Whitehead at NYJ 4". Anything after
# INTERCEPTED is the return, or a two-point try by the other team's passer.
INTERCEPTED_REGEX = re.compile(r"\bINTERCEPTED\b")
REPAIR_SAMPLE_SIZE = 6
BOX_SCORE_YARDS_TOLERANCE = 3


def reviewStatSplitYards(splitModel, yardsField, creditedYards, duplicateIds, seasonYear = None):
    # Every row that will be kept, against what its play credits the player.
    # Returns the rows to correct as (row id, season, stored, credited), and
    # what each team's rows in each game will add up to afterwards.
    splitRows = splitModel.objects.all()
    if seasonYear != None:
        splitRows = splitRows.filter(play__nflMatch__yearOfSeason = int(seasonYear))

    corrections = []
    yardsByTeamGame = {}
    for rowId, storedYards, rowSeason, matchEspnId, teamEspnId, playType, playDescription, yardsFromEndzone, playerRole, playerName in splitRows.values_list(
        'id', yardsField, 'play__nflMatch__yearOfSeason', 'play__nflMatch__espnId', 'play__teamOnOffense__espnId',
        'play__playType', 'play__playDescription', 'play__yardsFromEndzone', 'playerRole', 'player__name',
    ).iterator():
        if rowId in duplicateIds:
            continue
        credited = creditedYards(storedPlay(playType, playDescription, yardsFromEndzone), playerRole, playerName)
        yardsByTeamGame[(matchEspnId, teamEspnId)] = yardsByTeamGame.get((matchEspnId, teamEspnId), 0) + credited
        if storedYards != credited:
            corrections.append((rowId, rowSeason, storedYards, credited))

    return corrections, yardsByTeamGame


def updateStatSplitYards(splitModel, yardsField, corrections):
    # One UPDATE per value rather than per row: a play gains somewhere between
    # -20 and 99 yards, so there are only so many.
    rowIdsByYards = {}
    for rowId, rowSeason, storedYards, credited in corrections:
        rowIdsByYards.setdefault(credited, []).append(rowId)

    for credited, rowIds in rowIdsByYards.items():
        for chunkStart in range(0, len(rowIds), DELETE_CHUNK_SIZE):
            splitModel.objects.filter(id__in = rowIds[chunkStart:chunkStart + DELETE_CHUNK_SIZE]).update(**{yardsField: credited})


def findInterceptionPassers(seasonYear = None):
    # Interception plays with no passer row, and who threw each one where the
    # description names somebody known to be on the offense: a player who threw
    # the team's other passes in that game, or failing that one on its weekly
    # rosters that season. Pick-sixes in ESPN's summary wording ("Tyrann Mathieu
    # 34 Yd Interception Return") name no passer, and are left for
    # backfillPlayStatSplitsCommand to fetch.
    interceptionPlays = playByPlay.objects.filter(playType__in = INTERCEPTION_PLAY_TYPES + FUMBLE_PLAY_TYPES)
    passerRows = passerStatSplit.objects.all()
    if seasonYear != None:
        interceptionPlays = interceptionPlays.filter(nflMatch__yearOfSeason = int(seasonYear))
        passerRows = passerRows.filter(play__nflMatch__yearOfSeason = int(seasonYear))

    playIdsWithPasser = set(passerRows.filter(
        play__playType__in = INTERCEPTION_PLAY_TYPES + FUMBLE_PLAY_TYPES,
    ).values_list('play_id', flat = True))

    # Some plays are stored under the wrong team, so a passer belongs to
    # whichever team most of their passes in the game were for.
    passPlaysByMatchPlayer = {}
    for matchId, teamId, playerId, passPlays in passerRows.values_list(
        'play__nflMatch_id', 'play__teamOnOffense_id', 'player_id',
    ).annotate(passPlays = Count('play', distinct = True)):
        passPlaysByMatchPlayer.setdefault((matchId, playerId), {})[teamId] = passPlays

    passerTeamByMatchPlayer = {}
    passerIdsByMatchTeam = {}
    for (matchId, playerId), passPlaysByTeam in passPlaysByMatchPlayer.items():
        teamId = max(passPlaysByTeam, key = passPlaysByTeam.get)
        passerTeamByMatchPlayer[(matchId, playerId)] = teamId
        passerIdsByMatchTeam.setdefault((matchId, teamId), set()).add(playerId)

    rosterIdsByTeamSeason = {}

    def rosterIds(teamId, rowSeason):
        if (teamId, rowSeason) not in rosterIdsByTeamSeason:
            rosterIdsByTeamSeason[(teamId, rowSeason)] = set(playerWeekStatus.objects.filter(
                team_id = teamId, yearOfSeason = rowSeason,
            ).values_list('player_id', flat = True))
        return rosterIdsByTeamSeason[(teamId, rowSeason)]

    playerNamesById = {}
    passerRegexByPlayerId = {}

    def playersNamedAsPasser(playerIds, description):
        unnamedIds = [playerId for playerId in playerIds if playerId not in playerNamesById]
        for playerId, playerName in player.objects.filter(id__in = unnamedIds).values_list('id', 'name'):
            playerNamesById[playerId] = playerName
        named = []
        for playerId in playerIds:
            if playerId not in passerRegexByPlayerId:
                nameRegex = descriptionNameRegex(playerNamesById.get(playerId, ""))
                passerRegexByPlayerId[playerId] = re.compile(nameRegex.pattern + r"\s+pass\b") if nameRegex != None else None
            if passerRegexByPlayerId[playerId] != None and passerRegexByPlayerId[playerId].search(description) != None:
                named.append(playerId)
        return named

    passersFound = []
    playsWithoutPasser = []
    for playId, playType, playDescription, matchId, teamId, rowSeason in interceptionPlays.order_by('id').values_list(
        'id', 'playType', 'playDescription', 'nflMatch_id', 'teamOnOffense_id', 'nflMatch__yearOfSeason',
    ).iterator():
        if playId in playIdsWithPasser or playTypeBeforeFumble(playType, playDescription) not in INTERCEPTION_PLAY_TYPES:
            continue

        description = playAsRuled(playDescription)
        interceptedMatch = INTERCEPTED_REGEX.search(description)
        named = []
        if interceptedMatch != None:
            description = description[:interceptedMatch.start()]
            named = playersNamedAsPasser(passerIdsByMatchTeam.get((matchId, teamId), set()), description)
            if len(named) == 0:
                # Not somebody who passed for the other team in this game.
                onRoster = [playerId for playerId in rosterIds(teamId, rowSeason)
                            if passerTeamByMatchPlayer.get((matchId, playerId), teamId) == teamId]
                named = playersNamedAsPasser(onRoster, description)

        # Two teammates who'd be written the same way: can't tell which.
        if len(named) == 1:
            passersFound.append({'playId': playId, 'playerId': named[0], 'teamId': teamId, 'season': rowSeason,
                                 'interception': not playWasNullified(playDescription)})
        else:
            playsWithoutPasser.append((playId, rowSeason))

    return passersFound, playsWithoutPasser


def createInterceptionPasserRows(passersFound):
    tenureIdByPlayerTeam = {}
    for tenureId, playerId, teamId in playerTeamTenure.objects.filter(
        player_id__in = set(found['playerId'] for found in passersFound),
    ).order_by('-id').values_list('id', 'player_id', 'team_id'):
        # Newest first, so the oldest tenure with the team is the one left standing.
        tenureIdByPlayerTeam[(playerId, teamId)] = tenureId

    passerStatSplit.objects.bulk_create([
        passerStatSplit(
            play_id = found['playId'],
            player_id = found['playerId'],
            currentTenure_id = tenureIdByPlayerTeam.get((found['playerId'], found['teamId'])),
            playerRole = 1,
            playerPosition = 1,
            passingYards = 0,
            interception = found['interception'],
        ) for found in passersFound
    ], batch_size = DELETE_CHUNK_SIZE)


def countBySeason(seasons):
    seasonCounts = {}
    for rowSeason in seasons:
        seasonCounts[rowSeason] = seasonCounts.get(rowSeason, 0) + 1
    return seasonCounts


def firstOfEachSeason(rows, seasonOf, sampleSize = REPAIR_SAMPLE_SIZE):
    # A few rows for the report, spread over the seasons rather than all from the first.
    rowsBySeason = {}
    for row in rows:
        rowsBySeason.setdefault(seasonOf(row), []).append(row)

    samples = []
    depth = 0
    while len(samples) < sampleSize and any(depth < len(seasonRows) for seasonRows in rowsBySeason.values()):
        for rowSeason in sorted(rowsBySeason):
            if depth < len(rowsBySeason[rowSeason]) and len(samples) < sampleSize:
                samples.append(rowsBySeason[rowSeason][depth])
        depth += 1
    return samples


def describeSplitRows(splitModel, rowIds):
    described = {}
    for rowId, rowSeason, weekOfSeason, playerName, playDescription in splitModel.objects.filter(id__in = rowIds).values_list(
        'id', 'play__nflMatch__yearOfSeason', 'play__nflMatch__weekOfSeason', 'player__name', 'play__playDescription',
    ):
        described[rowId] = {'season': rowSeason, 'week': weekOfSeason, 'player': playerName, 'play': playDescription or ""}
    return described


def boxScorePassingCheck(passingYardsByTeamGame, seasonYear = None):
    # How the passer rows will add up against ESPN's own passing yards for the
    # team in each game, season by season.
    teamPerformances = teamMatchPerformance.objects.all()
    if seasonYear != None:
        teamPerformances = teamPerformances.filter(yearOfSeason = int(seasonYear))

    checkBySeason = {}
    for matchEspnId, teamEspnId, rowSeason, boxScoreYards in teamPerformances.values_list('matchEspnId', 'teamEspnId', 'yearOfSeason', 'totalPassingYards'):
        if boxScoreYards == None or (matchEspnId, teamEspnId) not in passingYardsByTeamGame:
            continue
        gap = abs(passingYardsByTeamGame[(matchEspnId, teamEspnId)] - boxScoreYards)
        seasonCheck = checkBySeason.setdefault(rowSeason, {'season': rowSeason, 'teamGames': 0, 'exact': 0, 'close': 0, 'largestGap': 0})
        seasonCheck['teamGames'] += 1
        seasonCheck['exact'] += 1 if gap == 0 else 0
        seasonCheck['close'] += 1 if gap <= BOX_SCORE_YARDS_TOLERANCE else 0
        seasonCheck['largestGap'] = max(seasonCheck['largestGap'], gap)

    return [checkBySeason[rowSeason] for rowSeason in sorted(checkBySeason)]


def runStatSplitRepair(applyChanges = False, seasonYear = None):
    # Always works out what is wrong first; only changes anything when asked to.
    duplicates = []
    duplicateIdsByModel = {}
    for splitModel in STAT_SPLIT_MODELS_TO_DEDUPLICATE:
        duplicateRows = duplicateStatSplitRows(splitModel, seasonYear)
        duplicateIdsByModel[splitModel] = [rowId for rowId, rowSeason in duplicateRows]
        sampleRows = firstOfEachSeason(duplicateRows, lambda row: row[1])
        described = describeSplitRows(splitModel, [rowId for rowId, rowSeason in sampleRows])
        duplicates.append({
            'model': splitModel,
            'label': splitModel.__name__,
            'total': len(duplicateRows),
            'bySeason': countBySeason(rowSeason for rowId, rowSeason in duplicateRows),
            'samples': [described[rowId] for rowId, rowSeason in sampleRows if rowId in described],
        })

    yards = []
    passingYardsByTeamGame = {}
    for splitModel, yardsField, creditedYards in STAT_SPLIT_YARDS_COLUMNS:
        corrections, yardsByTeamGame = reviewStatSplitYards(splitModel, yardsField, creditedYards, set(duplicateIdsByModel[splitModel]), seasonYear)
        if splitModel == passerStatSplit:
            passingYardsByTeamGame = yardsByTeamGame
        sampleRows = firstOfEachSeason(corrections, lambda row: row[1])
        described = describeSplitRows(splitModel, [row[0] for row in sampleRows])
        yards.append({
            'model': splitModel,
            'label': splitModel.__name__ + "." + yardsField,
            'field': yardsField,
            'corrections': corrections,
            'total': len(corrections),
            'bySeason': countBySeason(row[1] for row in corrections),
            'samples': [dict(described[rowId], stored = storedYards, credited = credited)
                        for rowId, rowSeason, storedYards, credited in sampleRows if rowId in described],
        })

    passersFound, playsWithoutPasser = findInterceptionPassers(seasonYear)
    sampleFound = firstOfEachSeason(passersFound, lambda found: found['season'])
    sampleWithout = firstOfEachSeason(playsWithoutPasser, lambda row: row[1])
    playsById = {}
    for playId, weekOfSeason, playDescription in playByPlay.objects.filter(
        id__in = [found['playId'] for found in sampleFound] + [playId for playId, rowSeason in sampleWithout],
    ).values_list('id', 'nflMatch__weekOfSeason', 'playDescription'):
        playsById[playId] = (weekOfSeason, playDescription or "")
    samplePlayerNames = dict(player.objects.filter(id__in = [found['playerId'] for found in sampleFound]).values_list('id', 'name'))

    repairReport = {
        'applied': applyChanges,
        'duplicates': duplicates,
        'yards': yards,
        'interceptions': {
            'total': len(passersFound),
            'bySeason': countBySeason(found['season'] for found in passersFound),
            'samples': [{'season': found['season'], 'week': playsById[found['playId']][0], 'player': samplePlayerNames.get(found['playerId'], "?"),
                         'play': playsById[found['playId']][1]} for found in sampleFound],
            'withoutPasserTotal': len(playsWithoutPasser),
            'withoutPasserBySeason': countBySeason(rowSeason for playId, rowSeason in playsWithoutPasser),
            'withoutPasserSamples': [{'season': rowSeason, 'week': playsById[playId][0], 'play': playsById[playId][1]} for playId, rowSeason in sampleWithout],
        },
        'boxScoreCheck': boxScorePassingCheck(passingYardsByTeamGame, seasonYear),
    }
    repairReport['totalChanges'] = (sum(entry['total'] for entry in duplicates) + sum(entry['total'] for entry in yards) + len(passersFound))

    if not applyChanges:
        return repairReport

    # All of it or none of it.
    with transaction.atomic():
        for entry in duplicates:
            deleteRowsInChunks(entry['model'], duplicateIdsByModel[entry['model']])
        for entry in yards:
            updateStatSplitYards(entry['model'], entry['field'], entry['corrections'])
        createInterceptionPasserRows(passersFound)

    return repairReport


def buildAvailabilityFromDatabase(seasonYear, weekRaw, teamAbbreviation):
    # The "Pull Fresh" box unticked: answer entirely from stored playerWeekStatus
    # rows and make no ESPN requests at all. A pull of every team or the whole
    # season also ends here, once the page has stored each team-week.
    teams = _teamsForAvailability(teamAbbreviation)
    if str(weekRaw) == "100":
        return _seasonAvailabilityFromDatabase(seasonYear, teams)
    return _weekAvailabilityFromDatabase(seasonYear, int(weekRaw), teams)


def _weekAvailabilityFromDatabase(seasonYear, weekOfSeason, teams):
    rows = []
    for s_team in teams:
        storedStatuses = playerWeekStatus.objects.filter(
            yearOfSeason = int(seasonYear),
            weekOfSeason = weekOfSeason,
            team = s_team,
        ).select_related('player')

        # One row per player, carrying every status reported that week in order,
        # so the page can show how it changed rather than just where it ended up.
        statusesByPlayerId = {}
        playersById = {}
        for storedStatus in storedStatuses.order_by('reportDate', 'id'):
            statusesByPlayerId.setdefault(storedStatus.player_id, []).append(storedStatus)
            playersById[storedStatus.player_id] = storedStatus.player

        for playerObj in sorted(playersById.values(), key = lambda p: (p.playerPosition, p.name)):
            rows.append(_serializeAvailabilityRow(playerObj, s_team, statusesByPlayerId[playerObj.id]))

    return {
        "type": "week",
        "season": seasonYear,
        "weekLabels": [str(weekOfSeason)],
        "rows": rows,
    }


def _seasonAvailabilityFromDatabase(seasonYear, teams):
    endRangeWeek = 12 if int(seasonYear) == 2024 else 19
    seasonWeekNumbers = list(range(1, endRangeWeek))
    teamData = []

    for s_team in teams:
        # Weeks with no match are bye weeks; weeks that were played but hold no
        # row for the player mean they weren't on that roster.
        playedWeeks = set(nflMatch.objects.filter(
            yearOfSeason = int(seasonYear),
        ).filter(
            Q(homeTeamEspnId = s_team.espnId) | Q(awayTeamEspnId = s_team.espnId)
        ).values_list('weekOfSeason', flat = True))

        playersById = {}
        statusesByPlayerId = {}
        for storedStatus in playerWeekStatus.objects.filter(
            yearOfSeason = int(seasonYear),
            weekOfSeason__in = seasonWeekNumbers,
            team = s_team,
        ).select_related('player').order_by('reportDate', 'id'):
            playersById[storedStatus.player_id] = storedStatus.player
            # Later report dates overwrite earlier ones, leaving the status the
            # week ended on.
            statusesByPlayerId.setdefault(storedStatus.player_id, {})[storedStatus.weekOfSeason] = storedStatus

        teamData.append((s_team, playedWeeks, playersById, statusesByPlayerId))

    # Only weeks with availability stored for at least one of the teams get a
    # column. A bye has nothing stored by nature, so it keeps its column when it
    # falls between the first and last week that do.
    weeksWithData = set()
    byeWeeks = set()
    for s_team, playedWeeks, playersById, statusesByPlayerId in teamData:
        for playerStatuses in statusesByPlayerId.values():
            weeksWithData.update(playerStatuses.keys())
        byeWeeks.update(w for w in seasonWeekNumbers if w not in playedWeeks)
    firstDataWeek = min(weeksWithData, default = 0)
    lastDataWeek = max(weeksWithData, default = 0)
    weekNumbers = [
        w for w in seasonWeekNumbers
        if w in weeksWithData or (w in byeWeeks and firstDataWeek < w < lastDataWeek)
    ]

    rows = []
    for s_team, playedWeeks, playersById, statusesByPlayerId in teamData:
        for playerObj in sorted(playersById.values(), key = lambda p: (p.playerPosition, p.name)):
            statusList = []
            for weekNumber in weekNumbers:
                if weekNumber not in playedWeeks:
                    statusList.append("Bye")
                elif weekNumber in statusesByPlayerId[playerObj.id]:
                    statusList.append(statusesByPlayerId[playerObj.id][weekNumber])
                else:
                    statusList.append("Not in Roster")
            rows.append(_serializeAvailabilityRow(playerObj, s_team, statusList))

    return {
        "type": "season",
        "season": seasonYear,
        "weekLabels": [str(w) for w in weekNumbers],
        "rows": rows,
    }


def scheduledScorePull():
    thisDayUTC = datetime.now()
    
    utc_zone = ZoneInfo('UTC')
    central_zone = ZoneInfo('America/Chicago')  

    thisDayUTC = thisDayUTC.replace(tzinfo = utc_zone)

    thisDay = thisDayUTC.astimezone(central_zone)

    yesterday = thisDay + timedelta(days=-1)

    daysToCheck = [0, 3, 4, 5, 6]

    yearOfSeason = thisDay.year if thisDay.month > 4 else thisDay.year - 1 
    weekOfSeason = 1
    
    print("today.weekday() = " + str(thisDay.weekday()))
    print()
    print("Step1: ")
    print(str(thisDay.date()))
    print("Step 2: ")
    print()

    if thisDay.weekday() in daysToCheck:

        print("today is " + thisDay.strftime('%A') + ".")

        #gamesPlayedToday = nflMatch.objects.filter(completed = False).filter(datePlayed = thisDay.date())

        gamesPlayedToday = nflMatch.objects.filter(completed = False).filter(datePlayed__lt =  thisDay).filter(datePlayed__gt = yesterday)

        print(" and there are " + str(len(gamesPlayedToday)) + " finished games at the moment.")        
        

        if len(list(gamesPlayedToday)) > 0:
            print("Today is " + thisDay.strftime('%A') + " " + str(thisDay.date()) + " and " + str(len(list(gamesPlayedToday))) + " are played today.")
            weekOfSeason = gamesPlayedToday[0].weekOfSeason

            if (thisDay.weekday() == 0 or thisDay.weekday() == 3) and thisDay.time() > time(hour = 22, minute = 30, second = 00, microsecond = 0, tzinfo = central_zone):
                #find Monday or Thursday games and get scores
                print("Looking for Monday and Thursday games")
                for unfinishedGame in gamesPlayedToday:
                    matchId = unfinishedGame.espnId
                    matchURL = "http://sports.core.api.espn.com/v2/sports/football/leagues/nfl/events/" + str(matchId) + "?lang=en&region=us"
                    gameDataResponse = requests.get(matchURL)
                    gameData=gameDataResponse.json()

                    processGameData(gameData, weekOfSeason, yearOfSeason)
                
                if thisDay.weekday() == 0:
                    # Has to be filtered to this season as well. On an unfiltered lookup this
                    # picks up next week's number from every season on record, and re-processing
                    # those finished games restamps their team performances onto the current
                    # season and week, which both invents figures for games that have not been
                    # played and empties the week they really belong to.
                    gamesNextWeek = nflMatch.objects.filter(yearOfSeason = yearOfSeason, weekOfSeason = weekOfSeason+1)
                    for game in gamesNextWeek:
                        matchURL = "http://sports.core.api.espn.com/v2/sports/football/leagues/nfl/events/" + str(game.espnId) + "?lang=en&region=us"
                        matchDataResponse = requests.get(matchURL)
                        matchData = matchDataResponse.json()

                        processGameData(matchData, weekOfSeason+1, yearOfSeason)
                
                #nextWeekUrl = ('https://sports.core.api.espn.com/v2/sports/football/leagues/nfl/seasons/'+str(yearOfSeason)+'/types/2/weeks/'+str(weekOfSeason)+'/events')
                return    
                        
            elif thisDay.weekday() == 4 and thisDay.time() > time(hour = 18, minute = 30, second = 00, microsecond = 0, tzinfo = central_zone):
                
                for fridayGame in gamesPlayedToday:
                    matchId = fridayGame.espnId
                    matchURL = "http://sports.core.api.espn.com/v2/sports/football/leagues/nfl/events/" + str(matchId) + "?lang=en&region=us"
                    gameDataResponse = requests.get(matchURL)
                    gameData=gameDataResponse.json()

                    processGameData(gameData, weekOfSeason, yearOfSeason)
                
                return     
            
            else:                
                for sundayGame in gamesPlayedToday:
                    matchId = sundayGame.espnId
                    matchURL = "http://sports.core.api.espn.com/v2/sports/football/leagues/nfl/events/" + str(matchId) + "?lang=en&region=us"
                    gameDataResponse = requests.get(matchURL)
                    gameData=gameDataResponse.json()
        
                    processGameData(gameData, weekOfSeason, yearOfSeason)
                
                if thisDay.time() > time(hour = 22, minute = 30, second = 00, microsecond = 0, tzinfo = central_zone):
                    # Has to be filtered to this season as well. On an unfiltered lookup this
                    # picks up next week's number from every season on record, and re-processing
                    # those finished games restamps their team performances onto the current
                    # season and week, which both invents figures for games that have not been
                    # played and empties the week they really belong to.
                    gamesNextWeek = nflMatch.objects.filter(yearOfSeason = yearOfSeason, weekOfSeason = weekOfSeason+1)
                    for game in gamesNextWeek:
                        matchURL = "http://sports.core.api.espn.com/v2/sports/football/leagues/nfl/events/" + str(game.espnId) + "?lang=en&region=us"
                        matchDataResponse = requests.get(matchURL)
                        matchData = matchDataResponse.json()

                        processGameData(matchData, weekOfSeason+1, yearOfSeason)

                return       
        else: 
            print("Today is " + thisDay.strftime('%A') + " " + str(thisDay.date()) + " and no games were updated at " + thisDay.strftime('%H:%M:%S'))
            return

    else:
        print("Today is " + thisDay.strftime('%A') + " " + str(thisDay.date()) + " and we did not check for games.")
        return

def isGameDay(day = None):
    # Whether a stored match kicks off on this date in Central time, so a Thursday
    # night game at 00:15 UTC Friday counts for Thursday. The scheduled pulls run once
    # a day and use this to return early when there is nothing to do.
    central_zone = ZoneInfo('America/Chicago')
    if day == None:
        day = datetime.now(central_zone).date()
    dayStart = datetime.combine(day, time(0, 0), tzinfo = central_zone)
    return nflMatch.objects.filter(datePlayed__gte = dayStart, datePlayed__lt = dayStart + timedelta(days = 1)).exists()


def scheduledInjuryPull(force = False):
    # force skips the time-of-day and game-day checks (the season check still applies).
    thisDayUTC = datetime.now()
    
    if thisDayUTC.month >= 8 or thisDayUTC.month <= 2:
        utc_zone = ZoneInfo('UTC')
        central_zone = ZoneInfo('America/Chicago')  

        thisDayUTC = thisDayUTC.replace(tzinfo = utc_zone)

        thisDay = thisDayUTC.astimezone(central_zone)

        if not force and not isGameDay(thisDay.date()):
            print("Today is " + thisDay.strftime('%A') + " " + str(thisDay.date()) + ", not a game day, so the injuries were not pulled.")
            return

        if force or (thisDay.weekday() == 6 and (thisDay.hour == 12 or thisDay.hour == 15 or thisDay.hour == 19)) or thisDayUTC.hour == 16:
            activeTeams = nflTeam.objects.all()
            # One team's bad roster shouldn't cost the other 31 their statuses,
            # or the injury reports pulled after them.
            for team in activeTeams:
                try:
                    getCurrentWeekAthletesStatus(team.espnId)
                except Exception:
                    print("Status pull failed for " + team.abbreviation + ":")
                    traceback.print_exc()
            pullInjuryReports()
        else:
            print("Ran at " + str(thisDay.hour) + ":" + str(thisDay.minute) + " and did not pull the injuries as it was not the right time.")
    else:
        pass 
    

def currentSeasonYear(today = None):
    # A season is named for the year it kicks off in, so games in January and
    # February still belong to the year before.
    if today == None:
        today = date.today()
    return today.year - 1 if today.month <= 2 else today.year


def getCurrentWeekForTeam(teamId, seasonYear):
    # The week of the team's next game, which is the week a report published
    # today is for (a bye week's reports count toward the game after it). 0 once
    # the team's regular season is over.
    #
    # A game is behind the team once it kicks off, not once the scores pull marks
    # it completed. Anything reported after kickoff is about the next game, and
    # the morning after a Sunday night game (before the scores pull caught up)
    # those reports were filed under the week just played, on top of how the
    # players actually went into it.
    teamMatchesInSeason = nflMatch.objects.filter(yearOfSeason = seasonYear).filter(
        Q(homeTeamEspnId = teamId) | Q(awayTeamEspnId = teamId)
    )
    sortedMatchesInSeason = sorted(teamMatchesInSeason, key = lambda x: x.datePlayed)

    now = djangoTimezone.now()
    def kickedOff(seasonMatch):
        return seasonMatch.completed == True or seasonMatch.datePlayed <= now

    startedGames = list(filter(kickedOff, sortedMatchesInSeason))
    if len(startedGames) == 0:
        return 1

    if startedGames[-1].weekOfSeason >= 18:
        return 0

    upcomingGames = list(filter(lambda x: not kickedOff(x), sortedMatchesInSeason))
    if len(upcomingGames) == 0:
        return 0
    return upcomingGames[0].weekOfSeason


def getCurrentWeekAthletesStatus(teamId):
    
    print("Running at " + str(datetime.now()))
    #print("Get here")
    url = ('https://site.api.espn.com/apis/site/v2/sports/football/nfl/teams/' + str(teamId) + '/roster')
    response = requests.get(url)
    responseData = response.json()
    rosterData = responseData['athletes']

    currentDate = date.today()
    currentYear = currentSeasonYear(currentDate)
    currentWeekOfSeason = getCurrentWeekForTeam(teamId, currentYear)

    if currentWeekOfSeason == 0:
        print("No upcoming regular season game for team " + str(teamId) + ", so no statuses were stored.")
        return

    countOfPlayers = 0

    thisPlayerWeekStatus = None

    for subsection in rosterData:
        #crudLogic.createPlayerAthletes(subsection, teamId)
        for athlete in subsection['items']:
            playerObj = None
            thisPlayerWeekStatus = None
            alreadyCapturedPlayerWeekStatus = None

            try:
                playerObj = player.objects.get(espnId = athlete['id'])
                countOfPlayers += 1
            except:
                pass
            if playerObj != None:
                try:
                    thisPlayerWeekStatus = playerWeekStatus.objects.get(player = playerObj, weekOfSeason = currentWeekOfSeason, yearOfSeason = currentYear, reportDate = currentDate)
                    
                except Exception as e: 
                    print("No player status for today yet.")

                try:
                    alreadyCapturedPlayerWeekStatus = playerWeekStatus.objects.get(player = playerObj, weekOfSeason = currentWeekOfSeason, yearOfSeason = currentYear, reportDate = (currentDate - timedelta(days=1)))
                except Exception as e:
                    pass
                
                thisPlayerWeekStatusDict = {}
                if thisPlayerWeekStatus == None:
                    # thisPlayerWeekStatus = playerWeekStatus.objects.create(
                    #     player = playerObj,
                    #     weekOfSeason = currentWeekOfSeason,
                    #     yearOfSeason = currentYear
                    # )
                    # thisPlayerWeekStatus.team = nflTeam.objects.get(espnId = teamId)
                    # thisPlayerWeekStatus.reportDate = currentDate

                    thisPlayerWeekStatusDict['player'] = playerObj
                    thisPlayerWeekStatusDict['weekOfSeason'] = currentWeekOfSeason
                    thisPlayerWeekStatusDict['yearOfSeason'] = currentYear
                    thisPlayerWeekStatusDict['team'] = nflTeam.objects.get(espnId = teamId)
                    thisPlayerWeekStatusDict['reportDate'] = currentDate
                        
                if 'injuries' in athlete:
                    if len(athlete['injuries']) != 0:
                        if 'status' in athlete['injuries'][0]:
                            if athlete['injuries'][0]['status'] == "Injured Reserve":
                                # thisPlayerWeekStatus.playerStatus = 6
                                thisPlayerWeekStatusDict['playerStatus'] = 6
                            elif athlete['injuries'][0]['status'] == "Out":
                                # thisPlayerWeekStatus.playerStatus = 4
                                thisPlayerWeekStatusDict['playerStatus'] = 4
                            elif athlete['injuries'][0]['status'] == "Questionable":
                                # thisPlayerWeekStatus.playerStatus = 2
                                thisPlayerWeekStatusDict['playerStatus'] = 2
                            elif athlete['injuries'][0]['status'] == "Doubtful":
                                # thisPlayerWeekStatus.playerStatus = 3
                                thisPlayerWeekStatusDict['playerStatus'] = 3
                    else:
                        if 'status' in athlete:
                            if athlete['status']['id'] == '1':
                                # thisPlayerWeekStatus.playerStatus = 1
                                thisPlayerWeekStatusDict['playerStatus'] = 1
                            else:
                                print("Player w/ ID: " + str(playerObj.espnId) + " has an unexpected status. Status ID: " + str(athlete['status']['id']) + "  Status Name: " + athlete['status']['name'])
                                athleteJSON = athlete
                                athleteJSON['links'] = ""
                                print(athleteJSON)
                else:
                    if 'status' in athlete:
                            if athlete['status']['id'] == '1':
                                # thisPlayerWeekStatus.playerStatus = 1
                                thisPlayerWeekStatusDict['playerStatus'] = 1

                # A status with no mapping (practice squad, suspended, ...) has
                # nothing to store. A player already recorded today keeps that row,
                # moved to the latest status if it has changed since. Both used to
                # raise a KeyError below and end the whole pull.
                if 'playerStatus' not in thisPlayerWeekStatusDict:
                    continue
                if thisPlayerWeekStatus != None:
                    if thisPlayerWeekStatus.playerStatus != thisPlayerWeekStatusDict['playerStatus']:
                        thisPlayerWeekStatus.playerStatus = thisPlayerWeekStatusDict['playerStatus']
                        thisPlayerWeekStatus.save()
                    continue

                if alreadyCapturedPlayerWeekStatus != None:
                    if alreadyCapturedPlayerWeekStatus.playerStatus != thisPlayerWeekStatusDict['playerStatus']:
                        thisPlayerWeekStatus = playerWeekStatus.objects.create(
                            player = thisPlayerWeekStatusDict['player'],
                            weekOfSeason = thisPlayerWeekStatusDict['weekOfSeason'],
                            yearOfSeason = thisPlayerWeekStatusDict['yearOfSeason'],
                            team = thisPlayerWeekStatusDict['team'],
                            reportDate = currentDate,
                            playerStatus = thisPlayerWeekStatusDict['playerStatus']
                        )
                        thisPlayerWeekStatus.save()
                        
                else:
                    thisPlayerWeekStatus = playerWeekStatus.objects.create(
                            player = thisPlayerWeekStatusDict['player'],
                            weekOfSeason = thisPlayerWeekStatusDict['weekOfSeason'],
                            yearOfSeason = thisPlayerWeekStatusDict['yearOfSeason'],
                            team = thisPlayerWeekStatusDict['team'],
                            reportDate = currentDate,
                            playerStatus = thisPlayerWeekStatusDict['playerStatus']
                        )
                    thisPlayerWeekStatus.save()



            else:
                print("PlayerObj not found in system. Player ID: " + str(athlete['id']) + " Details: ")
                athleteJSON = athlete
                athleteJSON['links'] = ""
                print(athleteJSON)
    
# ---------------------------------------------------------------------------
# Injury reports (Players -> Injury Status)
#
# The roster feed getCurrentWeekAthletesStatus reads only says whether a player
# is Questionable/Out/etc. ESPN's league-wide injuries feed also says what the
# injury is, when the player is expected back and what the beat reporters
# wrote, all 32 teams in one request. pullInjuryReports stores that as
# playerInjuryReport rows for each team's upcoming week.
# ---------------------------------------------------------------------------

ESPN_INJURIES_URL = 'https://site.api.espn.com/apis/site/v2/sports/football/nfl/injuries'

# How the Injury Status tab orders a team's report: the players who won't play
# this week first, long-term absences after them, cleared players last.
INJURY_STATUS_ORDER = ["Out", "Doubtful", "Questionable", "Injured Reserve"]


def _athleteEspnIdFromInjury(injury):
    # The feed doesn't give the athlete's id as a field, only inside the links
    # to their ESPN pages (".../player/_/id/3918331/andrew-wingard").
    for link in injury.get('athlete', {}).get('links', []):
        idMatch = re.search(r'/id/(\d+)', link.get('href', ''))
        if idMatch:
            return int(idMatch.group(1))
    return None


def _parseEspnDateTime(value):
    # ESPN writes "2026-10-09T22:16Z", which fromisoformat only reads from 3.11.
    if not value:
        return None
    for dateFormat in ("%Y-%m-%dT%H:%MZ", "%Y-%m-%dT%H:%M:%SZ"):
        try:
            return datetime.strptime(value, dateFormat).replace(tzinfo = timezone.utc)
        except ValueError:
            pass
    return None


def _parseEspnDate(value):
    try:
        return date.fromisoformat(value) if value else None
    except ValueError:
        return None


def pullInjuryReports():
    response = requests.get(ESPN_INJURIES_URL)
    teamReports = response.json().get('injuries', [])

    seasonYear = currentSeasonYear()
    storedCount = 0
    unknownPlayerCount = 0

    for teamReport in teamReports:
        team = nflTeam.objects.filter(espnId = teamReport.get('id')).first()
        if team == None:
            print("Injury report for an unknown team: " + str(teamReport.get('displayName')))
            continue

        weekOfSeason = getCurrentWeekForTeam(team.espnId, seasonYear)
        if weekOfSeason == 0:
            continue

        for injury in teamReport.get('injuries', []):
            athleteEspnId = _athleteEspnIdFromInjury(injury)
            playerObj = player.objects.filter(espnId = athleteEspnId).first() if athleteEspnId else None
            if playerObj == None:
                unknownPlayerCount += 1
                continue

            injuryReport = playerInjuryReport.objects.filter(
                player = playerObj, yearOfSeason = seasonYear, weekOfSeason = weekOfSeason,
            ).first()

            # The feed also lists hundreds of "Active" players whose injuries have
            # cleared. That is only worth recording for someone who was on this
            # week's report, as the news that they were cleared.
            espnStatus = injury.get('status', '')
            if espnStatus == "Active" and injuryReport == None:
                continue

            if injuryReport == None:
                injuryReport = playerInjuryReport(player = playerObj, yearOfSeason = seasonYear, weekOfSeason = weekOfSeason)

            injuryReport.team = team
            injuryReport.status = espnStatus
            injuryReport.espnInjuryId = str(injury.get('id', ''))
            injuryReport.reportedAt = _parseEspnDateTime(injury.get('date'))

            # A cleared player comes back without details or comments, so keep
            # what the earlier report said the injury was.
            if 'details' in injury:
                details = injury['details']
                injuryReport.injuryType = details.get('type', '')
                injuryReport.injuryLocation = details.get('location', '')
                injuryReport.injuryDetail = details.get('detail', '')
                injuryReport.injurySide = details.get('side', '')
                injuryReport.returnDate = _parseEspnDate(details.get('returnDate'))
            if injury.get('shortComment'):
                injuryReport.shortComment = injury['shortComment']
            if injury.get('longComment'):
                injuryReport.longComment = injury['longComment']

            injuryReport.save()
            storedCount += 1

    print("Stored " + str(storedCount) + " injury reports. " + str(unknownPlayerCount) + " players on the report aren't in the database.")
    return storedCount


def getInjuryReport(team, seasonYear, weekOfSeason):
    injuryReports = list(playerInjuryReport.objects.filter(
        team = team, yearOfSeason = int(seasonYear), weekOfSeason = int(weekOfSeason),
    ).select_related('player'))

    def statusRank(injuryReport):
        if injuryReport.status in INJURY_STATUS_ORDER:
            return INJURY_STATUS_ORDER.index(injuryReport.status)
        # Anything else ESPN uses (Suspension, PUP, ...) before the cleared players.
        return len(INJURY_STATUS_ORDER) + (1 if injuryReport.status == "Active" else 0)

    return sorted(injuryReports, key = lambda r: (statusRank(r), r.player.playerPosition, r.player.name))


def currentInjuryReportWeek():
    # [season, week] of the next game on the schedule, which is the week the
    # injury pull is filling in for every team not on a bye, so the Injury Status
    # tab opens on it. None outside the regular season.
    seasonYear = currentSeasonYear()
    nextMatch = nflMatch.objects.filter(yearOfSeason = seasonYear, completed = False).order_by('datePlayed').first()
    if nextMatch == None or nextMatch.weekOfSeason > 18:
        return None
    return [seasonYear, nextMatch.weekOfSeason]


def resetAllMatchAssociationsForClearing():
    for match in models.nflMatch.objects.all():
        match.homeTeam.clear()
        match.awayTeam.clear()
    
    for teamPerf in models.teamMatchPerformance.objects.all():
        teamPerf.nflMatch.clear()
        teamPerf.team.clear()
        teamPerf.opponent.clear()

    deleteMatchMessage = models.nflMatch.objects.all().delete()
    deletePerfMessage = models.teamMatchPerformance.objects.all().delete()

    return ('Objects deleted. Matches - ', deleteMatchMessage, '; Performances - ', deletePerfMessage)

def resetAllPerformanceAssociationsForClearing():
    for teamPerf in models.teamMatchPerformance.objects.all():
        teamPerf.nflMatch.clear()
        teamPerf.team.clear()
        teamPerf.opponent.clear()
    
    deletePerfMessage = models.teamMatchPerformance.objects.all().delete()

    return('Performances deleted - ', deletePerfMessage)

# def updateNflMatch():
#     pass

# def updateNflMatchOdds():
#     pass

# def deleteNflMatchesId(matchId):
#     pass

# def deleteNflMatchesByWeek(yearOfSeason, weekOfSeason):
#     pass

# def deleteNflMatchesByYear(yearOfSeason):
#     pass

# def updateNflMatch():
#     pass

# def updateNflMatchOdds():
#     pass

# def deleteNflMatchesId(matchId):
#     pass

# def deleteNflMatchesByWeek(yearOfSeason, weekOfSeason):
#     pass

# def deleteNflMatchesByYear(yearOfSeason):
#     pass

# def updatePlayByPlay ():
#     pass

# def deletePlayByPlay ():
#     pass

def createOrUpdateFinishedNflMatch_old(nflMatchObject, gameData, gameCompleted, gameOvertime, homeTeamScore, homeTeamStats, awayTeamScore, awayTeamStats, oddsData, playsData, drivesData, weekOfSeason, seasonYear):
    
    exceptionThrown = False
    exceptions = []

    mappedHomeTeamStats = teamStatsJsonMap(homeTeamStats)
    mappedAwayTeamStats = teamStatsJsonMap(awayTeamStats)

    homeTeamAbrv = nflTeam.objects.get(espnId = gameData['competitions'][0]['competitors'][0]['id']).abbreviation
    awayTeamAbrv = nflTeam.objects.get(espnId = gameData['competitions'][0]['competitors'][1]['id']).abbreviation

    if nflMatchObject == None:
        matchData = nflMatch.objects.create(
                        espnId = gameData['id'],
                        datePlayed = gameData['date'],
                        homeTeamEspnId = gameData['competitions'][0]['competitors'][0]['id'],
                        awayTeamEspnId = gameData['competitions'][0]['competitors'][1]['id'],
                        completed = gameCompleted,
                        weekOfSeason = weekOfSeason,
                        yearOfSeason = seasonYear,
                        neutralStadium = gameData['competitions'][0]['neutralSite'],
                        playoffs = False,
                        indoorStadium = gameData['competitions'][0]['venue']['indoor'],
                        
                        overtime = gameOvertime,
                        
                        preseason= True if int(weekOfSeason) < 0 else False,
                        
                        #-----homeTeam Stats
                        homeTeamPoints                  = homeTeamScore['value'],
                        homeTeamPointsAllowed           = awayTeamScore['value'],
                        homeTeamTotalYards              = mappedHomeTeamStats['passing']['totalYards'],
                        homeTeamYardsAllowed            = mappedAwayTeamStats['passing']['totalYards'],
                        homeTeamRushingYards            = mappedHomeTeamStats['rushing']['rushingYards'],
                        homeTeamRushYardsAllowed        = mappedAwayTeamStats['rushing']['rushingYards'],
                        homeTeamReceivingYards          = mappedHomeTeamStats['receiving']['receivingYards'],
                        homeTeamReceivingYardsAllowed   = mappedAwayTeamStats['receiving']['receivingYards'],
                        homeTeamGiveaways               = mappedHomeTeamStats['passing']['interceptions'] + mappedHomeTeamStats['general']['fumblesLost'], 
                        homeTeamTakeaways               = mappedAwayTeamStats['passing']['interceptions'] + mappedHomeTeamStats['general']['fumblesLost'], 
                        homeTeamRushingTDScored         = mappedHomeTeamStats['scoring']['rushingTouchdowns'],
                        homeTeamRushingTDAllowed        = mappedAwayTeamStats['scoring']['rushingTouchdowns'],
                        homeTeamReceivingTDScored       = mappedHomeTeamStats['scoring']['receivingTouchdowns'],
                        homeTeamReceivingTDAllowed      = mappedAwayTeamStats['scoring']['receivingTouchdowns'],
                        homeTeamFGScored                = mappedHomeTeamStats['scoring']['fieldGoals'],
                        homeTeamFGAllowed               = mappedAwayTeamStats['scoring']['fieldGoals'],
                        homeTeamSpecialTeamsPointsScored    = mappedHomeTeamStats['scoring']['kickExtraPoints'],
                        homeTeamDefensePointsScored         = int((mappedHomeTeamStats['defensiveInterceptions']['interceptionTouchdowns']+mappedHomeTeamStats['general']['defensiveFumblesTouchdowns'])*6),
                        
                        #-----awayTeam stuff
                        awayTeamPoints                  = awayTeamScore['value'],
                        awayTeamPointsAllowed           = homeTeamScore['value'],
                        awayTeamTotalYards              = mappedAwayTeamStats['passing']['totalYards'],
                        awayTeamYardsAllowed            = mappedHomeTeamStats['passing']['totalYards'],
                        awayTeamRushingYards            = mappedAwayTeamStats['rushing']['rushingYards'],
                        awayTeamRushYardsAllowed        = mappedHomeTeamStats['rushing']['rushingYards'],
                        awayTeamReceivingYards          = mappedAwayTeamStats['receiving']['receivingYards'],
                        awayTeamReceivingYardsAllowed   = mappedHomeTeamStats['receiving']['receivingYards'],
                        awayTeamGiveaways               = mappedAwayTeamStats['passing']['interceptions'] + mappedAwayTeamStats['general']['fumblesLost'], 
                        awayTeamTakeaways               = mappedHomeTeamStats['passing']['interceptions'] + mappedHomeTeamStats['general']['fumblesLost'], 
                        awayTeamRushingTDScored         = mappedAwayTeamStats['scoring']['rushingTouchdowns'],
                        awayTeamRushingTDAllowed        = mappedHomeTeamStats['scoring']['rushingTouchdowns'],
                        awayTeamReceivingTDScored       = mappedAwayTeamStats['scoring']['receivingTouchdowns'],
                        awayTeamReceivingTDAllowed      = mappedHomeTeamStats['scoring']['receivingTouchdowns'],
                        awayTeamFGScored                = mappedAwayTeamStats['scoring']['fieldGoals'],
                        awayTeamFGAllowed               = mappedHomeTeamStats['scoring']['fieldGoals'],
                        awayTeamSpecialTeamsPointsScored    = mappedAwayTeamStats['scoring']['kickExtraPoints'],
                        awayTeamDefensePointsScored         = int((mappedAwayTeamStats['defensiveInterceptions']['interceptionTouchdowns']+mappedAwayTeamStats['general']['defensiveFumblesTouchdowns'])*6),                        
                    )

        homeTeamEspnId = gameData['competitions'][0]['competitors'][0]['id']
        awayTeamEspnId = gameData['competitions'][0]['competitors'][1]['id']
        matchData.homeTeam.add(models.nflTeam.objects.get(espnId=homeTeamEspnId))
        matchData.awayTeam.add(models.nflTeam.objects.get(espnId=awayTeamEspnId))

        try:
            matchData.temperature = gameData['competitions'][0]['weather']['temperature']
            matchData.precipitation = gameData['competitions'][0]['weather']['precipitation']
            matchData.windSpeed = gameData['competitions'][0]['weather']['windSpeed']
        except Exception as e:
            tback = traceback.extract_tb(e.__traceback__)
            problem_text = "Line " + str(tback[-1].lineno) + ":" + tback[-1].line
            exceptionThrown = True
            exceptions.append([problem_text, gameData])
        
        if len(oddsData['items']) >= 1:
            if seasonYear == 2024:
                for i in range(1, len(oddsData['items'])):
                    if oddsData[i]['provider']['name'] == "ESPN BET":
                        if 'spread' in oddsData['items'][i]:
                            matchData.matchLineHomeTeam = oddsData['items'][i]['spread']
                        else:
                            print("No Spread Data found for ESPN BET for " + homeTeamAbrv + " vs. " +awayTeamAbrv)
                        
                        if 'overUnder' in oddsData['items'][i]:
                            matchData.overUnderLine = oddsData['items'][i]['overUnder']
                        else:
                            print("No O/U Data found for ESPN BET for " + homeTeamAbrv + " vs. " +awayTeamAbrv)
                        
                        if 'homeTeamOdds' in oddsData['items'][i]:
                            matchData.homeTeamMoneyLine = oddsData['items'][i]['homeTeamOdds']['moneyLine']
                        
                        if 'awayTeamOdds' in oddsData['items'][0]:
                            matchData.awayTeamMoneyLine = oddsData['items'][i]['awayTeamOdds']['moneyLine']
            else:
                try:
                    spreadSet = False
                    overUnderSet = False
                    homeTeamMLSet = False
                    awayTeamMLSet = False
                    if 'spread' in oddsData['items'][0]:
                        matchData.matchLineHomeTeam = oddsData['items'][0]['spread']
                    else:
                        for i in range(1, len(oddsData['items'])):
                            if 'spread' in oddsData['items'][i]:
                                matchData.matchLineHomeTeam = oddsData['items'][i]['spread']
                                spreadSet = True
                                break
                            else:
                                pass 
                        if not spreadSet:
                            print("No Spread Data Found at all for " + homeTeamAbrv + " vs. " +awayTeamAbrv)
                            raise Exception("No spread data?")
                    
                    if 'overUnder' in oddsData['items'][0]:
                        matchData.overUnderLine = oddsData['items'][0]['overUnder']
                    else:
                        for i in range(1, len(oddsData['items'])):
                            if 'overUnder' in oddsData['items'][i]:
                                matchData.overUnderLine = oddsData['items'][i]['overUnder']
                                overUnderSet = True
                                break
                            else: 
                                pass
                        if not overUnderSet:
                            print("No Over/Under Data Found at all for " + homeTeamAbrv + " vs. " +awayTeamAbrv)
                            raise Exception("No over/under data?")

                    if 'homeTeamOdds' in oddsData['items'][0]:
                        matchData.homeTeamMoneyLine = oddsData['items'][0]['homeTeamOdds']['moneyLine']
                    else:
                        for i in range(1, len(oddsData['items'])):
                            if 'homeTeamOdds' in oddsData['items'][i]:
                                matchData.homeTeamMoneyLine = oddsData['items'][i]['homeTeamOdds']['moneyLine']
                                homeTeamMLSet = True
                                break
                            else: 
                                pass
                        if not homeTeamMLSet:
                            print("No Home Team Odds Data Found at all for " + homeTeamAbrv + " vs. " +awayTeamAbrv)
                            raise Exception("No home team ML data?")
                    
                    if 'awayTeamOdds' in oddsData['items'][0]:
                        matchData.awayTeamMoneyLine = oddsData['items'][0]['awayTeamOdds']['moneyLine']
                    else:
                        for i in range(1, len(oddsData['items'])):
                            if 'awayTeamOdds' in oddsData['items'][i]:
                                matchData.awayTeamMoneyLine = oddsData['items'][i]['awayTeamOdds']['moneyLine']
                                awayTeamMLSet = True
                                break
                            else: 
                                pass
                        if not awayTeamMLSet:
                            print("No Away Team Odds Data Found at all for " + homeTeamAbrv + " vs. " +awayTeamAbrv)
                            raise Exception("No away team ML data?")
                        
                    
                except Exception as e:
                    tback = traceback.extract_tb(e.__traceback__)
                    problem_text = "Line " + str(tback[-1].lineno) + ":" + tback[-1].line
                    exceptionThrown = True
                    exceptions.append([problem_text, oddsData])

        
        
    else:
        matchData = nflMatchObject
        
        matchData.completed = gameCompleted
        matchData.overtime = gameOvertime
        matchData.homeTeamPoints                = homeTeamScore['value']
        matchData.homeTeamPointsAllowed         = awayTeamScore['value']
        matchData.homeTeamTotalYards            = mappedHomeTeamStats['passing']['totalYards']
        matchData.homeTeamYardsAllowed          = mappedAwayTeamStats['passing']['totalYards']
        matchData.homeTeamRushingYards          = mappedHomeTeamStats['rushing']['rushingYards']
        matchData.homeTeamRushYardsAllowed      = mappedAwayTeamStats['rushing']['rushingYards']
        matchData.homeTeamReceivingYards        = mappedHomeTeamStats['receiving']['receivingYards']
        matchData.homeTeamReceivingYardsAllowed = mappedAwayTeamStats['receiving']['receivingYards']
        matchData.homeTeamGiveaways             = mappedHomeTeamStats['passing']['interceptions'] + mappedHomeTeamStats['general']['fumblesLost']
        matchData.homeTeamTakeaways             = mappedAwayTeamStats['passing']['interceptions'] + mappedHomeTeamStats['general']['fumblesLost']
        matchData.homeTeamRushingTDScored       = mappedHomeTeamStats['scoring']['rushingTouchdowns']
        matchData.homeTeamRushingTDAllowed      = mappedAwayTeamStats['scoring']['rushingTouchdowns']
        matchData.homeTeamReceivingTDScored     = mappedHomeTeamStats['scoring']['receivingTouchdowns']
        matchData.homeTeamReceivingTDAllowed    = mappedAwayTeamStats['scoring']['receivingTouchdowns']
        matchData.homeTeamFGScored              = mappedHomeTeamStats['scoring']['fieldGoals']
        matchData.homeTeamFGAllowed             = mappedAwayTeamStats['scoring']['fieldGoals']
        matchData.homeTeamSpecialTeamsPointsScored  = mappedHomeTeamStats['scoring']['kickExtraPoints']
        matchData.homeTeamDefensePointsScored       = int((mappedHomeTeamStats['defensiveInterceptions']['interceptionTouchdowns']+mappedHomeTeamStats['general']['defensiveFumblesTouchdowns'])*6)
        #awayTeam stuff
        matchData.awayTeamPoints                = awayTeamScore['value']
        matchData.awayTeamPointsAllowed         = homeTeamScore['value']
        matchData.awayTeamTotalYards            = mappedAwayTeamStats['passing']['totalYards']
        matchData.awayTeamYardsAllowed          = mappedHomeTeamStats['passing']['totalYards']
        matchData.awayTeamRushingYards          = mappedAwayTeamStats['rushing']['rushingYards']
        matchData.awayTeamRushYardsAllowed      = mappedHomeTeamStats['rushing']['rushingYards']
        matchData.awayTeamReceivingYards        = mappedAwayTeamStats['receiving']['receivingYards']
        matchData.awayTeamReceivingYardsAllowed = mappedHomeTeamStats['receiving']['receivingYards']
        matchData.awayTeamGiveaways             = mappedAwayTeamStats['passing']['interceptions'] + mappedHomeTeamStats['general']['fumblesLost']
        matchData.awayTeamTakeaways             = mappedHomeTeamStats['passing']['interceptions'] + mappedHomeTeamStats['general']['fumblesLost']
        matchData.awayTeamRushingTDScored       = mappedAwayTeamStats['scoring']['rushingTouchdowns']
        matchData.awayTeamRushingTDAllowed      = mappedHomeTeamStats['scoring']['rushingTouchdowns']
        matchData.awayTeamReceivingTDScored     = mappedAwayTeamStats['scoring']['receivingTouchdowns']
        matchData.awayTeamReceivingTDAllowed    = mappedHomeTeamStats['scoring']['receivingTouchdowns']
        matchData.awayTeamFGScored              = mappedAwayTeamStats['scoring']['fieldGoals']
        matchData.awayTeamFGAllowed             = mappedHomeTeamStats['scoring']['fieldGoals']
        matchData.awayTeamSpecialTeamsPointsScored  = mappedAwayTeamStats['scoring']['kickExtraPoints']
        matchData.awayTeamDefensePointsScored       = int((mappedAwayTeamStats['defensiveInterceptions']['interceptionTouchdowns']+mappedAwayTeamStats['general']['defensiveFumblesTouchdowns'])*6)
        
        homeTeamEspnId = gameData['competitions'][0]['competitors'][0]['id']
        awayTeamEspnId = gameData['competitions'][0]['competitors'][1]['id']

        theHomeTeam = models.nflTeam.objects.get(espnId=homeTeamEspnId)
        matchData.homeTeam.add(theHomeTeam)

        theAwayTeam = models.nflTeam.objects.get(espnId=awayTeamEspnId)
        matchData.awayTeam.add(theAwayTeam)


        #print("Oddsdata items count:" + str(len(oddsData['items'])))
        if len(oddsData['items']) > 2:
            if seasonYear == 2024:
                pass
                # for i in range(1, len(oddsData['items'])):
                #     if oddsData[i]['provider']['name'] == "ESPN BET":
                #         if 'spread' in oddsData['items'][i]:
                #             matchData.matchLineHomeTeam = oddsData['items'][i]['spread']
                #         else:
                #             print("No Spread Data found for ESPN BET for " + homeTeamAbrv + " vs. " +awayTeamAbrv)
                        
                #         if 'overUnder' in oddsData['items'][i]:
                #             matchData.overUnderLine = oddsData['items'][i]['overUnder']
                #         else:
                #             print("No O/U Data found for ESPN BET for " + homeTeamAbrv + " vs. " +awayTeamAbrv)
                        
                #         if 'homeTeamOdds' in oddsData['items'][i]:
                #             matchData.homeTeamMoneyLine = oddsData['items'][i]['homeTeamOdds']['moneyLine']
                        
                #         if 'awayTeamOdds' in oddsData['items'][0]:
                #             matchData.awayTeamMoneyLine = oddsData['items'][i]['awayTeamOdds']['moneyLine']
            else:
                try:
                    spreadSet = False
                    overUnderSet = False
                    homeTeamMLSet = False
                    awayTeamMLSet = False
                    if 'spread' in oddsData['items'][0]:
                        matchData.matchLineHomeTeam = oddsData['items'][0]['spread']
                    else:
                        for i in range(1, len(oddsData['items'])):
                            if 'spread' in oddsData['items'][i]:
                                matchData.matchLineHomeTeam = oddsData['items'][i]['spread']
                                spreadSet = True
                                break
                            else: 
                                pass
                        if not spreadSet:
                            print("No Spread Data Found at all for " + homeTeamAbrv + " vs. " +awayTeamAbrv)
                            raise Exception("No spread data?")
                    
                    if 'overUnder' in oddsData['items'][0]:
                        matchData.overUnderLine = oddsData['items'][0]['overUnder']
                    else:
                        for i in range(1, len(oddsData['items'])):
                            if 'overUnder' in oddsData['items'][i]:
                                matchData.overUnderLine = oddsData['items'][i]['overUnder']
                                overUnderSet = True
                                break
                            else: 
                                pass
                        if not overUnderSet:
                            print("No Over/Under Data Found at all for " + homeTeamAbrv + " vs. " +awayTeamAbrv)
                            raise Exception("No over/under data?")
                        
                    if 'homeTeamOdds' in oddsData['items'][0]:
                        matchData.homeTeamMoneyLine = oddsData['items'][0]['homeTeamOdds']['moneyLine']
                    else:
                        for i in range(1, len(oddsData['items'])):
                            if 'homeTeamOdds' in oddsData['items'][i]:
                                matchData.homeTeamMoneyLine = oddsData['items'][i]['homeTeamOdds']['moneyLine']
                                homeTeamMLSet = True
                                break
                            else: 
                                pass
                        if not homeTeamMLSet:
                            print("No Home Team Odds Data Found at all for " + homeTeamAbrv + " vs. " +awayTeamAbrv)
                            raise Exception("No home team ML data?")
                    
                    if 'awayTeamOdds' in oddsData['items'][0]:
                        matchData.awayTeamMoneyLine = oddsData['items'][0]['awayTeamOdds']['moneyLine']
                    else:
                        for i in range(1, len(oddsData['items'])):
                            if 'awayTeamOdds' in oddsData['items'][i]:
                                matchData.awayTeamMoneyLine = oddsData['items'][i]['awayTeamOdds']['moneyLine']
                                awayTeamMLSet = True
                                break
                            else: 
                                pass
                        if not awayTeamMLSet:
                            print("No Away Team Odds Data Found at all for " + homeTeamAbrv + " vs. " +awayTeamAbrv)
                            raise Exception("No away team ML data?")

                except Exception as e:
                    tback = traceback.extract_tb(e.__traceback__)
                    problem_text = "Line " + str(tback[-1].lineno) + ":" + tback[-1].line
                    exceptionThrown = True
                    exceptions.append([problem_text, oddsData])
                    print(e)
                    matchData.matchLineHomeTeam = 0
                    matchData.overUnderLine = 0
                    matchData.homeTeamMoneyLine = 0
                    matchData.awayTeamMoneyLine = 0


    
    
    try:
        for individualDrive in drivesData['items']: 
            createDriveOfPlay(individualDrive, matchData)
    except Exception as e:
        tback = traceback.extract_tb(e.__traceback__)
        problem_text = "Line " + str(tback[-1].lineno) + ":" + tback[-1].line
        exceptions.append([problem_text, drivesData])
        exceptionThrown = True

    
    if exceptionThrown:
        raise Exception(exceptions)

    # homeTeamExplosivePlays = getExplosivePlays(playsData, matchData.homeTeamEspnId)
    # awayTeamExplosivePlays = getExplosivePlays(playsData, matchData.awayTeamEspnId)

    # matchData.homeTeamExplosivePlays = homeTeamExplosivePlays
    # matchData.awayTeamExplosivePlays = awayTeamExplosivePlays

    matchData.save()    

    return matchData

# ==================== PLAY PROCESSING FUNCTIONS ====================
# These functions process plays after they're created to add stat splits and correct scoring info

def processPlayAfterCreation(play, match_espn_id):
    """
    Process a play immediately after it's created to:
    1. Correct offenseScored flag for scoring plays
    2. Create stat splits for players
    """
    # Update scoring flag
    if play.scoringPlay:
        updatePlayScoringFlag(play)
    
    # Populate stat splits
    populatePlayStatSplits(play, match_espn_id)

def updatePlayScoringFlag(play):
    """
    Update the offenseScored flag for scoring plays to correctly identify
    whether the offense or defense scored
    """
    try:
        playtypes = dict(play.playTypes)
        
        # Defensive/Special teams scoring play types
        defensive_scoring_plays = [16, 19, 20, 21, 23, 24, 25, 27, 41]
        
        if play.playType in defensive_scoring_plays:
            # This is a defensive/special teams TD
            play.offenseScored = False
        else:
            # Regular offensive score
            play.offenseScored = True
        
        play.save()
        
    except Exception as e:
        print(f"Error updating scoring flag for play {play.id}: {e}")

def populatePlayStatSplits(play, playJson, match_espn_id, reprocess=False):
    """
    Populate stat split models for a given play by fetching participant data from ESPN API
    """
    try:
        # Skip if already populated
        existing_splits = (
            rusherStatSplit.objects.filter(play=play).exists() or
            passerStatSplit.objects.filter(play=play).exists() or
            receiverStatSplit.objects.filter(play=play).exists() or
            returnerStatSplit.objects.filter(play=play).exists()
        )
        
        if existing_splits:
            return
        
        # Fetch play participant data from ESPN API
        if play.espnId:
            if reprocess:
                play_url = f'http://sports.core.api.espn.com/v2/sports/football/leagues/nfl/events/{match_espn_id}/competitions/{match_espn_id}/plays/{play.espnId}?lang=en&region=us'
            
                try:
                    response = requests.get(play_url)
                    if response.status_code == 200:
                        play_data = response.json()
                        
                        if 'participants' in play_data:
                            if len(play_data['participants']) == 0:
                                if 'type' in play_data:
                                    if int(play_data['type']['id']) not in [2, 8, 21, 65, 66, 74, 75]:
                                        print("UH-OHH X_X")
                                        print(f"⚠️ Play {play.espnId}: API returned empty participants array")
                                else:
                                    
                                    print(f"⚠️ Weird Play {play.espnId}: API returned empty participants array - Review.")
                            processPlayParticipants(play, play_data['participants'])
                        else:
                            if 'type' in play_data:
                                if int(play_data['type']['id']) not in [2, 8, 21, 65, 66, 74, 75]:
                                    print("UH-OHH X_X")
                                    print(f"⚠️ Play {play.espnId}: No 'participants' field in API response - falling back to description parsing")
                                    if play.playDescription:
                                        parsePlayDescription(play)
                            else: 
                                print(play_data)
                                print(f"⚠️ Weird Play {play.espnId}: API returned empty participants array - Review.")
                except Exception as e:
                    print(f"Error fetching play data for play {play.espnId}: {e}")
                    if play.playDescription:
                        parsePlayDescription(play)
                    else:
                        print("UH-OHH X_X")
                        print(f"❌ Play {play.espnId}: No play description available for parsing")
            else:
                play_data = playJson

                if 'participants' in play_data:
                    
                    if len(play_data['participants']) == 0:
                        if 'type' in play_data:
                            if int(play_data['type']['id']) not in [2, 8, 21, 65, 66, 74, 75]:
                                print("UH-OHH X_X")
                                print(f"⚠️ Play {play.espnId}: API returned empty participants array")
                        else:
                            
                            print(f"⚠️ Weird Play {play.espnId}: API returned empty participants array - Review.")
                    processPlayParticipants(play, play_data['participants'])
                else:
                    if 'type' in play_data:
                        if int(play_data['type']['id']) not in [2, 8, 21, 65, 66, 74, 75]:
                            print("UH-OHH X_X")
                            print(f"⚠️ Play {play.espnId}: No 'participants' field in API response - falling back to description parsing")
                            if play.playDescription:
                                parsePlayDescription(play)
                    else: 
                        print(play_data)
                        print(f"⚠️ Weird Play {play.espnId}: API returned empty participants array - Review.")
        elif play.playDescription:
            parsePlayDescription(play)
            
            
    except Exception as e:
        print(f"Error populating stat splits for play {play.id}: {e}")

def processPlayParticipants(play, participants_data):
    """
    Process participant data from ESPN API and create stat split records
    """
    # Check if this is a defensive/special teams TD
    is_defensive_score = play.scoringPlay and not play.offenseScored
    
    for participant in participants_data:
        try:
            participant_type = participant.get('type', '').lower()
            
            # For defensive TDs, the scorer/recoverer gets the return. The
            # offensive players still get the catch or carry before the turnover.
            if is_defensive_score and participant_type in ['scorer', 'recoverer', 'returner']:
                # Only process the defensive player who scored
                if participant_type in ['scorer', 'recoverer', 'returner']:
                    athlete_ref = participant.get('athlete', {}).get('$ref', '')
                    athlete_id = extractAthleteIdFromRef(athlete_ref)
                    
                    if not athlete_id:
                        continue
                    
                    # Get or create player
                    try:
                        player_obj = player.objects.get(espnId=athlete_id)
                    except player.DoesNotExist:
                        player_obj = createPlayerFromAthleteRef(athlete_ref, play.teamOnOffense)
                        if not player_obj:
                            continue
                    
                    # Get player tenure - for defensive TD, they're on the OTHER team
                    # Figure out which team the scorer is on
                    scorer_team = None
                    match = play.nflMatch
                    if play.teamOnOffense.espnId == match.homeTeamEspnId:
                        scorer_team = nflTeam.objects.get(espnId=match.awayTeamEspnId)
                    else:
                        scorer_team = nflTeam.objects.get(espnId=match.homeTeamEspnId)
                    
                    tenure = playerTeamTenure.objects.filter(
                        player=player_obj,
                        team=scorer_team
                    ).first()
                    
                    # Create returner stat split for defensive TD
                    createReturnerStatSplit(play, player_obj, tenure)
                    
            else:
                # Offensive players, on any play
                if participant_type in ['rusher', 'passer', 'receiver', 'returner']:
                    athlete_ref = participant.get('athlete', {}).get('$ref', '')
                    athlete_id = extractAthleteIdFromRef(athlete_ref)
                    
                    if not athlete_id:
                        continue
                    
                    # Get or create player
                    try:
                        player_obj = player.objects.get(espnId=athlete_id)
                    except player.DoesNotExist:
                        player_obj = createPlayerFromAthleteRef(athlete_ref, play.teamOnOffense)
                        if not player_obj:
                            continue
                    
                    # Get player tenure
                    tenure = playerTeamTenure.objects.filter(
                        player=player_obj,
                        team=play.teamOnOffense
                    ).first()
                    
                    # Create appropriate stat split. The participant's own
                    # "stats" are game totals, not this play's, so they're left alone.
                    if participant_type == 'passer':
                        createPasserStatSplit(play, player_obj, tenure)
                    elif participant_type == 'rusher':
                        createRusherStatSplit(play, player_obj, tenure)
                    elif participant_type == 'receiver':
                        createReceiverStatSplit(play, player_obj, tenure)
                    elif participant_type == 'returner':
                        createReturnerStatSplit(play, player_obj, tenure)
                
        except Exception as e:
            print(f"Error processing participant for play {play.id}: {e}")

    try:
        creditLateralReceivers(play, participants_data)
    except Exception as e:
        print(f"Error crediting lateral receivers for play {play.id}: {e}")

def creditLateralReceivers(play, participants_data):
    """
    A catch that's lateraled on: the catcher keeps the reception and the yards
    up to the lateral, each player who takes a lateral gets receiver credit for
    the yards they carried it (no reception), and the touchdown, if any, goes
    to whoever scored. ESPN lists the lateral takers as "other" participants,
    as the receiver in place of the catcher now and then, or (in older games)
    not at all - so go by the names in the description, looking past the
    participants to the rest of the team when it has to.
    """
    if playTypeBeforeFumble(play.playType, play.playDescription) != 2:
        return
    description = completedPassDescription(play.playDescription)
    yardsMatches = yardsMatchesThroughLaterals(description)
    if len(yardsMatches) < 2:
        return
    catcherName = CATCHER_NAME_REGEX.search(description, 0, yardsMatches[0].start())
    recipientStarts = lateralRecipientStarts(description, yardsMatches)

    athleteIds = [extractAthleteIdFromRef(participant.get('athlete', {}).get('$ref', '')) for participant in participants_data]
    # Only players already on file: an unknown "other" may well be a defender.
    participantPlayers = list(player.objects.filter(espnId__in = [athleteId for athleteId in athleteIds if athleteId]))
    teamPlayers = []

    def playerNamedAt(nameStart):
        named = [playerObj for playerObj in participantPlayers if nameMatchesAt(playerObj, description, nameStart)]
        if len(named) == 0:
            if len(teamPlayers) == 0:
                teamPlayers.extend(playersOnTeamInSeason(play.teamOnOffense, play.nflMatch.yearOfSeason))
            named = [playerObj for playerObj in teamPlayers if nameMatchesAt(playerObj, description, nameStart)]
        # Two teammates who'd be written the same way: can't tell which.
        return named[0] if len(named) == 1 else None

    catcher = playerNamedAt(catcherName.end()) if catcherName != None else None
    recipients = [playerNamedAt(recipientStart) for recipientStart in recipientStarts]
    offenseScored = play.scoringPlay and play.offenseScored

    for playerObj in set([catcher] + recipients) - {None}:
        role = 3 if playerObj == catcher else LATERAL_RECEIVER_ROLE
        tdScored = bool(offenseScored and recipients[-1] == playerObj)
        # Re-pulled games can carry repeat rows for a play; keep them in step.
        receivingYards = receivingYardsForSplit(play, role, playerObj.name)
        existingRows = receiverStatSplit.objects.filter(play = play, player = playerObj)
        if existingRows.exists():
            existingRows.update(playerRole = role, receivingTdScored = tdScored, receivingYards = receivingYards)
        else:
            receiverStatSplit.objects.create(
                play = play,
                player = playerObj,
                currentTenure = playerTeamTenure.objects.filter(player = playerObj, team = play.teamOnOffense).first(),
                playerRole = role,
                playerPosition = 3,
                receivingYards = receivingYards,
                receivingTdScored = tdScored,
            )

def nameMatchesAt(playerObj, description, nameStart):
    nameRegex = descriptionNameRegex(playerObj.name)
    return nameRegex != None and nameRegex.match(description, nameStart) != None

def playersOnTeamInSeason(team, seasonYear):
    # Whoever was on the team's weekly rosters that season, or has stat rows
    # for it - player.team only says where someone was last pulled with.
    playerIds = set(playerWeekStatus.objects.filter(team = team, yearOfSeason = seasonYear).values_list('player_id', flat = True))
    for splitModel in [passerStatSplit, rusherStatSplit, receiverStatSplit]:
        playerIds.update(splitModel.objects.filter(
            play__teamOnOffense = team, play__nflMatch__yearOfSeason = seasonYear,
        ).values_list('player_id', flat = True))
    return list(player.objects.filter(id__in = playerIds))

def extractAthleteIdFromRef(ref_url):
    """Extract athlete ID from ESPN API reference URL"""
    try:
        if '/athletes/' in ref_url:
            parts = ref_url.split('/athletes/')
            if len(parts) > 1:
                athlete_id = parts[1].split('?')[0]
                return int(athlete_id)
    except Exception as e:
        print(f"Error extracting athlete ID from {ref_url}: {e}")
    return None

def createPlayerFromAthleteRef(athlete_ref, team):
    """Fetch athlete data from ESPN API and create player record"""
    try:
        response = requests.get(athlete_ref)
        if response.status_code == 200:
            athlete_data = response.json()
            
            espn_id = athlete_data.get('id')
            name = athlete_data.get('displayName', athlete_data.get('fullName', 'Unknown'))
            
            if not espn_id:
                return None
            
            # Get position information
            position_info = athlete_data.get('position', {})
            position_abbr = position_info.get('abbreviation', '')
            
            position_map = {
                'QB': 1, 'WR': 2, 'TE': 3, 'RB': 4, 'FB': 5,
                'C': 6, 'G': 6, 'T': 6, 'OL': 6,
                'DE': 7, 'DT': 7, 'NT': 7, 'DL': 7,
                'LB': 8, 'ILB': 8, 'OLB': 8,
                'CB': 9, 'DB': 9,
                'S': 10, 'SS': 10, 'FS': 10,
                'K': 11, 'P': 12
            }
            
            position = position_map.get(position_abbr, 13)
            
            # Determine side of ball
            if position in [1, 2, 3, 4, 5, 6]:
                side_of_ball = 1  # Offense
            elif position in [7, 8, 9, 10]:
                side_of_ball = 2  # Defense
            elif position in [11, 12]:
                side_of_ball = 3  # Special Teams
            else:
                side_of_ball = 4  # Undefined
            
            height = athlete_data.get('height', 72)
            weight = athlete_data.get('weight', 200)
            
            player_obj = player.objects.create(
                espnId=espn_id,
                name=name,
                team=team,
                playerPosition=position,
                sideOfBall=side_of_ball,
                playerHeightInches=height,
                playerWeightPounds=weight,
                firstSeason=datetime.now().year
            )
            
            # Create tenure
            playerTeamTenure.objects.create(
                player=player_obj,
                team=team,
                startDate=datetime.now()
            )
            
            return player_obj
            
    except Exception as e:
        print(f"Error creating player from athlete ref {athlete_ref}: {e}")
    return None

def createPasserStatSplit(play, player_obj, tenure):
    """Create passer stat split record"""
    try:
        # COMPLETED PASS, INCOMPLETE PASS, SACK, INTERCEPTION - including ones that ended in a fumble
        if playTypeBeforeFumble(play.playType, play.playDescription) not in [2, 3, 4] + INTERCEPTION_PLAY_TYPES:
            return None
            
        # get_or_create so re-pulling a match updates its splits instead of
        # writing a duplicate set of them.
        passer_split, splitCreated = passerStatSplit.objects.get_or_create(
            play=play,
            player=player_obj,
            defaults=dict(
            currentTenure=tenure,
            playerRole=1,
            playerPosition=1,
            passingYards=passingYardsForSplit(play),
            interception=passWasIntercepted(play),
            fumble=(play.playType in [21, 22]),
            fumbleLost=(play.playType == 21),
            passingTdScored=(play.scoringPlay and play.playType == 2 and play.offenseScored)
        ))
        return passer_split
    except Exception as e:
        print(f"Error creating passer stat split: {e}")
        return None

def createRusherStatSplit(play, player_obj, tenure):
    """Create rusher stat split record"""
    try:
        if playTypeBeforeFumble(play.playType, play.playDescription) != 1:  # Only for RUSH plays, fumbled ones included
            return None
            
        # get_or_create so re-pulling a match updates its splits instead of
        # writing a duplicate set of them.
        rusher_split, splitCreated = rusherStatSplit.objects.get_or_create(
            play=play,
            player=player_obj,
            defaults=dict(
            currentTenure=tenure,
            playerRole=2,
            playerPosition=2,
            rushingYards=rushingYardsForSplit(play),
            fumble=(play.playType in [17, 18, 19, 20]),
            fumbleLost=(play.playType in [19, 20]),
            rushingTdScored=(play.scoringPlay and play.playType == 1 and play.offenseScored)
        ))
        return rusher_split
    except Exception as e:
        print(f"Error creating rusher stat split: {e}")
        return None

def createReceiverStatSplit(play, player_obj, tenure):
    """Create receiver stat split record"""
    try:
        if playTypeBeforeFumble(play.playType, play.playDescription) != 2:  # Only for COMPLETED PASS plays, fumbled ones included
            return None
            
        # get_or_create so re-pulling a match updates its splits instead of
        # writing a duplicate set of them.
        receiver_split, splitCreated = receiverStatSplit.objects.get_or_create(
            play=play,
            player=player_obj,
            defaults=dict(
            currentTenure=tenure,
            playerRole=3,
            playerPosition=3,
            receivingYards=receivingYardsForSplit(play, 3, player_obj.name),
            yardsAfterCatch=0,
            fumble=(play.playType in [17, 18, 19, 20]),
            fumbleLost=(play.playType in [19, 20]),
            receivingTdScored=(play.scoringPlay and play.playType == 2 and play.offenseScored)
        ))
        return receiver_split
    except Exception as e:
        print(f"Error creating receiver stat split: {e}")
        return None

def createReturnerStatSplit(play, player_obj, tenure):
    """Create returner stat split record for punt/kick returns"""
    try:
        return_type_map = {
            24: 2,  # PUNT
            28: 1,  # KICKOFF
            15: 4,  # INTERCEPTION
            16: 4,  # INTERCEPTION RETURN TOUCHDOWN
            19: 5,  # DEFENSIVE FUMBLE RECOVERY
            20: 5,  # DEFENSIVE FUMBLE RECOVERY TOUCHDOWN
        }
        
        return_type = return_type_map.get(play.playType, 1)
        
        # get_or_create so re-pulling a match updates its splits instead of
        # writing a duplicate set of them.
        returner_split, splitCreated = returnerStatSplit.objects.get_or_create(
            play=play,
            player=player_obj,
            defaults=dict(
            currentTenure=tenure,
            playerRole=4,
            playerPosition=4,
            returnYards=play.yardsOnPlay if play.yardsOnPlay else 0,
            fumble=False,
            fumbleLost=False,
            returnType=return_type
        ))
        
        return returner_split
    except Exception as e:
        print(f"Error creating returner stat split: {e}")
        return None

def parsePlayDescription(play):
    """Fallback method to parse play description and extract player names"""
    import re
    
    if not play.playDescription:
        return
    
    description = play.playDescription
    team = play.teamOnOffense
    
    try:
        if play.playType in [2, 3]:  # COMPLETED PASS, INCOMPLETE PASS
            pass_pattern = r'([A-Z]\.\w+)\s+pass.*?to\s+([A-Z]\.\w+)'
            match = re.search(pass_pattern, description)
            
            if match:
                passer_name = match.group(1).strip()
                receiver_name = match.group(2).strip()
                
                passer = player.objects.filter(
                    name__icontains=passer_name.split('.')[-1],
                    team=team,
                    playerPosition=1
                ).first()
                
                if passer:
                    tenure = playerTeamTenure.objects.filter(player=passer, team=team).first()
                    passerStatSplit.objects.get_or_create(
                        play=play,
                        player=passer,
                        defaults=dict(
                            currentTenure=tenure,
                            playerRole=1,
                            playerPosition=1,
                            passingYards=passingYardsForSplit(play),
                            interception=False,
                            fumble=False,
                            fumbleLost=False,
                            passingTdScored=(play.scoringPlay and play.offenseScored),
                        ),
                    )
                
                if play.playType == 2:
                    receiver = player.objects.filter(
                        name__icontains=receiver_name.split('.')[-1],
                        team=team,
                        playerPosition__in=[2, 3, 4]
                    ).first()
                    
                    if receiver:
                        tenure = playerTeamTenure.objects.filter(player=receiver, team=team).first()
                        receiverStatSplit.objects.get_or_create(
                            play=play,
                            player=receiver,
                            defaults=dict(
                                currentTenure=tenure,
                                playerRole=3,
                                playerPosition=3,
                                receivingYards=receivingYardsForSplit(play, 3, receiver.name),
                                yardsAfterCatch=0,
                                fumble=False,
                                fumbleLost=False,
                                receivingTdScored=(play.scoringPlay and play.offenseScored),
                            ),
                        )

        
        elif play.playType == 1:  # RUSH
            rush_pattern = r'([A-Z]\.\w+)\s+(?:left|right|up)'
            match = re.search(rush_pattern, description)
            
            if match:
                rusher_name = match.group(1).strip()
                rusher = player.objects.filter(
                    name__icontains=rusher_name.split('.')[-1],
                    team=team,
                    playerPosition__in=[4, 5]
                ).first()
                
                if rusher:
                    tenure = playerTeamTenure.objects.filter(player=rusher, team=team).first()
                    rusherStatSplit.objects.get_or_create(
                        play=play,
                        player=rusher,
                        defaults=dict(
                            currentTenure=tenure,
                            playerRole=2,
                            playerPosition=2,
                            rushingYards=rushingYardsForSplit(play),
                            fumble=False,
                            fumbleLost=False,
                            rushingTdScored=(play.scoringPlay and play.offenseScored),
                        ),
                    )
                    
    except Exception as e:
        print(f"Error parsing play description for play {play.id}: {e}")

# ---------------------------------------------------------------------------
# Teams page -> Rankings tab
# ---------------------------------------------------------------------------

# Stats where a smaller number is the better result, so the rankings put the
# lowest total on top instead of the highest.
TEAM_RANKING_LOWER_IS_BETTER = {
    "totalPointsAllowed", "totalPointsAllowedByDefense", "totalYardsAllowedByDefense",
    "totalPassYardsAllowed", "totalRushYardsAllowed",
    "totalPenalties", "totalPenaltyYards", "totalOffensePenalties", "totalOffensePenaltyYards",
    "totalDefensePenalties", "totalDefensePenaltyYards", "specialTeamsPenalties",
    "specialTeamsPenaltyYards", "firstDownsByPenaltyGiven",
    "totalGiveaways", "interceptionsOnOffense", "passingFumbles", "passingFumblesLost",
    "rushingFumbles", "rushingFumblesLost", "redZoneFumbles", "redZoneFumblesLost",
    "redZoneInterceptions", "sacksTaken", "sackYardsLost", "qbHitsTaken",
    "stuffsTaken", "stuffYardsLost", "drivePinnedInsideTen", "drivePinnedInsideFive",
    "totalPunts",
}


def teamStatIsAveraged(statField):
    # Percentages are per-game rates, so a period's figure is their average
    # rather than their sum.
    return "Pct" in statField


def regularSeasonWeekCount(seasonYear):
    # The season went from 17 games to 18 weeks in 2021.
    return 18 if int(seasonYear) >= 2021 else 17


def getTeamRankings(seasonYear, statField, startWeek, endWeek):
    # Teams page -> Rankings tab: every team's week-by-week figure for one stat
    # over a span of regular season weeks, best total first.
    weekNumbers = list(range(int(startWeek), int(endWeek) + 1))

    performanceValues = {}
    matchIdsByTeamWeek = {}
    for teamEspnId, weekOfSeason, matchEspnId, statValue in teamMatchPerformance.objects.filter(
        yearOfSeason = int(seasonYear),
        weekOfSeason__in = weekNumbers,
    ).values_list('teamEspnId', 'weekOfSeason', 'matchEspnId', statField):
        if statValue == None:
            continue
        # A re-pull can leave more than one row for a team's week; they carry the
        # same figures, so the last one read stands rather than double counting.
        performanceValues[(teamEspnId, weekOfSeason)] = float(statValue)
        matchIdsByTeamWeek[(teamEspnId, weekOfSeason)] = matchEspnId

    # Each week's opponent for the cell's hover text: "LV" at home, "@KC" away.
    abbreviationsByEspnId = dict(nflTeam.objects.values_list('espnId', 'abbreviation'))
    homeAwayByMatchId = {
        matchEspnId: (homeTeamEspnId, awayTeamEspnId)
        for matchEspnId, homeTeamEspnId, awayTeamEspnId in nflMatch.objects.filter(
            espnId__in = set(matchIdsByTeamWeek.values()),
        ).values_list('espnId', 'homeTeamEspnId', 'awayTeamEspnId')
    }

    def opponentLabel(teamEspnId, weekNumber):
        homeTeamEspnId, awayTeamEspnId = homeAwayByMatchId.get(matchIdsByTeamWeek[(teamEspnId, weekNumber)], (None, None))
        if teamEspnId == homeTeamEspnId:
            return abbreviationsByEspnId.get(awayTeamEspnId, "")
        if teamEspnId == awayTeamEspnId:
            return "@" + abbreviationsByEspnId.get(homeTeamEspnId, "")
        return ""

    isAveraged = teamStatIsAveraged(statField)
    rankingRows = []
    for team in nflTeam.objects.all():
        weekCells = []
        playedValues = []
        for weekNumber in weekNumbers:
            statValue = performanceValues.get((team.espnId, weekNumber))
            if statValue == None:
                # No row for that week: the team was on its bye, or the week has
                # not been played or pulled yet.
                weekCells.append({'played': False})
            else:
                playedValues.append(statValue)
                weekCells.append({'played': True, 'value': statValue, 'opponent': opponentLabel(team.espnId, weekNumber)})

        if len(playedValues) == 0:
            continue

        seasonTotal = sum(playedValues) / len(playedValues) if isAveraged else sum(playedValues)
        rankingRows.append({
            'team': team,
            'seasonTotal': seasonTotal,
            'gamesPlayed': len(playedValues),
            'weekCells': weekCells,
        })

    lowerIsBetter = statField in TEAM_RANKING_LOWER_IS_BETTER
    rankingRows.sort(key = lambda rankingRow: (
        rankingRow['seasonTotal'] if lowerIsBetter else -rankingRow['seasonTotal'],
        rankingRow['team'].abbreviation,
    ))
    for rankIndex, rankingRow in enumerate(rankingRows):
        rankingRow['rank'] = rankIndex + 1

    return weekNumbers, rankingRows, lowerIsBetter, isAveraged


# ---------------------------------------------------------------------------
# Players page -> Rankings tab
#
# League-wide version of the By Team table: one stat, every player at a
# position, ranked. Only stats that come off the stat splits are on offer -
# targets, drops, fumbles and interceptions are read out of play descriptions
# one team at a time, which is far too slow to run for the whole league.
# ---------------------------------------------------------------------------

PLAYER_RANKING_STATS = {
    "passingYards": (passerStatSplit, "passingTdScored"),
    "passingAttempts": (passerStatSplit, "passingTdScored"),
    "passingTds": (passerStatSplit, "passingTdScored"),
    "sacks": (passerStatSplit, "passingTdScored"),
    "rushingYards": (rusherStatSplit, "rushingTdScored"),
    "rushingAttempts": (rusherStatSplit, "rushingTdScored"),
    "rushingTds": (rusherStatSplit, "rushingTdScored"),
    "receivingYards": (receiverStatSplit, "receivingTdScored"),
    "receptions": (receiverStatSplit, "receivingTdScored"),
    "receivingTds": (receiverStatSplit, "receivingTdScored"),
}

PLAYER_RANKING_STATS_BY_POSITION = {
    1: ["passingYards", "passingAttempts", "passingTds", "rushingYards", "rushingAttempts", "rushingTds", "sacks"],
    4: ["rushingYards", "rushingAttempts", "rushingTds", "receivingYards", "receptions", "receivingTds"],
    2: ["receivingYards", "receptions", "receivingTds", "rushingYards", "rushingAttempts", "rushingTds"],
    3: ["receivingYards", "receptions", "receivingTds", "rushingYards", "rushingAttempts", "rushingTds"],
}


def playRankingValue(statKey, playType, playDescription, yardsFromEndzone, tdScored, playerRole = 3, playerName = None):
    # What one play is worth for the chosen stat, matching how the Performances
    # tab counts the same thing.
    if statKey == "passingYards":
        return passingYardsOnPlay(playType, playDescription, yardsFromEndzone)
    if statKey == "passingAttempts":
        return 1 if playTypeBeforeFumble(playType, playDescription) in [2, 3] else 0
    if statKey == "sacks":
        return 1 if playTypeBeforeFumble(playType, playDescription) == 4 else 0
    if statKey in ["passingTds", "rushingTds", "receivingTds"]:
        return 1 if tdScored else 0
    if statKey == "rushingYards":
        return yardsGainedOnPlay(playDescription, yardsFromEndzone)
    if statKey == "receivingYards":
        return receivingYardsOnPlay(playDescription, yardsFromEndzone, playerRole, playerName)
    if statKey == "receptions":
        return 0 if playerRole == LATERAL_RECEIVER_ROLE else 1
    if statKey == "rushingAttempts":
        return 1
    return 0


def getPlayerRankings(seasonYear, playerPosition, statKey, weekParam):
    # weekParam is a week number, or "ALL" for the whole regular season.
    if str(weekParam).strip().upper() == "ALL":
        weekNumbers = list(range(1, regularSeasonWeekCount(seasonYear) + 1))
    else:
        weekNumbers = [int(weekParam)]

    splitModel, tdFieldName = PLAYER_RANKING_STATS[statKey]

    countedPlays = set()
    valuesByPlayerId = {}
    teamPlayCountsByPlayerId = {}
    for playerId, playId, weekOfSeason, teamOnOffenseId, playType, playDescription, yardsFromEndzone, tdScored, playerRole, playerName in splitModel.objects.filter(
        player__playerPosition = int(playerPosition),
        play__nflMatch__yearOfSeason = int(seasonYear),
        play__nflMatch__weekOfSeason__in = weekNumbers,
    ).values_list(
        'player_id', 'play_id', 'play__nflMatch__weekOfSeason', 'play__teamOnOffense_id',
        'play__playType', 'play__playDescription', 'play__yardsFromEndzone', tdFieldName, 'playerRole', 'player__name',
    ):
        if playWasNullified(playDescription) or (playerId, playId) in countedPlays:
            continue
        countedPlays.add((playerId, playId))

        # A player traded mid-season shows up under whichever team they took the
        # most snaps for in the period.
        teamCounts = teamPlayCountsByPlayerId.setdefault(playerId, {})
        teamCounts[teamOnOffenseId] = teamCounts.get(teamOnOffenseId, 0) + 1

        playerWeeks = valuesByPlayerId.setdefault(playerId, {})
        playerWeeks[weekOfSeason] = playerWeeks.get(weekOfSeason, 0) + playRankingValue(statKey, playType, playDescription, yardsFromEndzone, tdScored, playerRole, playerName)

    if len(valuesByPlayerId) == 0:
        return weekNumbers, []

    playersById = {playerObj.id: playerObj for playerObj in player.objects.filter(id__in = list(valuesByPlayerId))}
    teamsById = {team.id: team for team in nflTeam.objects.all()}

    rankingRows = []
    for playerId, playerWeeks in valuesByPlayerId.items():
        seasonTotal = sum(playerWeeks.values())
        if seasonTotal == 0:
            continue

        weekCells = []
        for weekNumber in weekNumbers:
            if weekNumber in playerWeeks:
                weekCells.append({'played': True, 'value': playerWeeks[weekNumber]})
            else:
                weekCells.append({'played': False})

        teamCounts = teamPlayCountsByPlayerId[playerId]
        mainTeamId = max(teamCounts, key = teamCounts.get)
        rankingRows.append({
            'player': playersById[playerId],
            'team': teamsById.get(mainTeamId),
            'seasonTotal': seasonTotal,
            'weekCells': weekCells,
        })

    rankingRows.sort(key = lambda rankingRow: (-rankingRow['seasonTotal'], rankingRow['player'].name))
    for rankIndex, rankingRow in enumerate(rankingRows):
        rankingRow['rank'] = rankIndex + 1

    return weekNumbers, rankingRows


# ---------------------------------------------------------------------------
# Matchup page
#
# Every stat the Matchup tables show, worked out per team per game for a whole
# season so each one can be ranked league-wide. A stat is a count (summed over
# the weeks), a ratio (made/attempts - weekly cells show "2/3", the total and
# the ranking use the overall percentage) or an average (drive start). An
# "allowed" stat is the same figure read off the opponent in that game.
#
# Some team figures can't come straight off teamMatchPerformance:
#   * redZoneAttempts is copied from driveOfPlay.reachedRedZone, which is set on
#     almost every drive, so red zone trips are worked out from the plays: a
#     drive is a trip if it ran a play from the 20 or closer;
#   * defensiveTouchdownsScored double counts, so defensive TDs are the
#     interception and fumble return TDs added together;
#   * the two-point conversion fields are always 0 - conversions come from
#     totalTwoPointConvs over the pass and rush attempts;
#   * PATs and two-point tries are not stored as plays, so points rebuilt from
#     plays read the try off the touchdown's description.
# ---------------------------------------------------------------------------

# Plays where the offense actually snapped the ball from a spot on the field.
MATCHUP_SCRIMMAGE_PLAY_TYPES = [1, 2, 3, 4, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 30, 31, 41]
MATCHUP_FIELD_GOAL_PLAY_TYPES = [13, 14, 41]
MATCHUP_EXTRA_POINT_REGEX = re.compile(r"extra point is GOOD|\([^)]*Kick\)", re.IGNORECASE)
MATCHUP_TWO_POINT_REGEX = re.compile(r"TWO-POINT CONVERSION ATTEMPT.*?ATTEMPT SUCCEEDS", re.IGNORECASE)

# key -> label, num (raw keys summed), den (raw keys summed, ratio/average
# only), kind, lowerIsBetter, allowed (read off the opponent).
MATCHUP_METRICS = {
    # Rushing / Receiving
    "totalYardsGained": {"label": "Total Yards Gained", "num": ["totalYardsGained"]},
    "rushingYards": {"label": "Rushing Yards", "num": ["rushingYards"]},
    "totalPassingYards": {"label": "Passing Yards", "num": ["totalPassingYards"]},
    "totalYardsAllowedByDefense": {"label": "Total Yards Allowed", "num": ["totalYardsAllowedByDefense"], "lowerIsBetter": True},
    "totalRushYardsAllowed": {"label": "Rush Yards Allowed", "num": ["totalRushYardsAllowed"], "lowerIsBetter": True},
    "totalPassYardsAllowed": {"label": "Pass Yards Allowed", "num": ["totalPassYardsAllowed"], "lowerIsBetter": True},
    "intsThrown": {"label": "INTs Thrown", "num": ["interceptionsOnOffense"], "lowerIsBetter": True},
    "intsCaught": {"label": "INTs Caught", "num": ["defenseInterceptions"]},
    "wrReceivingYardsAllowed": {"label": "WR Rec Yards Allowed", "num": ["wrReceivingYards"], "allowed": True, "lowerIsBetter": True},
    "teReceivingYardsAllowed": {"label": "TE Rec Yards Allowed", "num": ["teReceivingYards"], "allowed": True, "lowerIsBetter": True},
    "rbReceivingYardsAllowed": {"label": "RB Rec Yards Allowed", "num": ["rbReceivingYards"], "allowed": True, "lowerIsBetter": True},

    # Scoring - offense, and the same figures allowed by a defense
    "points": {"label": "Points", "num": ["totalPointsScored"]},
    "pointsAllowed": {"label": "Points Allowed", "num": ["totalPointsScored"], "allowed": True, "lowerIsBetter": True},
    "touchdowns": {"label": "Touchdowns", "num": ["totalTouchdownsScored"]},
    "touchdownsAllowed": {"label": "Touchdowns Allowed", "num": ["totalTouchdownsScored"], "allowed": True, "lowerIsBetter": True},
    "rushingTds": {"label": "Rushing TDs", "num": ["rushingTouchdowns"]},
    "rushingTdsAllowed": {"label": "Rushing TDs Allowed", "num": ["rushingTouchdowns"], "allowed": True, "lowerIsBetter": True},
    "passingTds": {"label": "Passing TDs", "num": ["passingTouchdowns"]},
    "passingTdsAllowed": {"label": "Passing TDs Allowed", "num": ["passingTouchdowns"], "allowed": True, "lowerIsBetter": True},
    "tdsOutsideRedZone": {"label": "TDs Outside Red Zone", "num": ["tdsOutsideRedZone"]},
    "tdsOutsideRedZoneAllowed": {"label": "TDs Allowed Outside RZ", "num": ["tdsOutsideRedZone"], "allowed": True, "lowerIsBetter": True},
    "pointsOffTurnovers": {"label": "Points Off Turnovers", "num": ["pointsOffTurnovers"]},
    "pointsOffTurnoversAllowed": {"label": "Pts Off Turnovers Allowed", "num": ["pointsOffTurnovers"], "allowed": True, "lowerIsBetter": True},
    "firstHalfPoints": {"label": "1st Half Points", "num": ["firstHalfPoints"]},
    "firstHalfPointsAllowed": {"label": "1st Half Pts Allowed", "num": ["firstHalfPoints"], "allowed": True, "lowerIsBetter": True},
    "secondHalfPoints": {"label": "2nd Half + OT Points", "num": ["secondHalfPoints"]},
    "secondHalfPointsAllowed": {"label": "2nd Half + OT Allowed", "num": ["secondHalfPoints"], "allowed": True, "lowerIsBetter": True},
    "twoPointPct": {"label": "2PT Conversions", "num": ["totalTwoPointConvs"], "den": ["twoPtPassAttempts", "twoPtRushAttempts"], "kind": "ratio"},
    "defensiveTds": {"label": "Defensive TDs", "num": ["defenseInterceptionTouchdowns", "defenseFumbleTouchdowns"]},

    # Scoring - red zone and downs
    "redZoneTrips": {"label": "RZ Trips", "num": ["redZoneTrips"]},
    "redZoneTripsAllowed": {"label": "RZ Trips Allowed", "num": ["redZoneTrips"], "allowed": True, "lowerIsBetter": True},
    "redZoneTdPct": {"label": "RZ TD %", "num": ["redZoneTds"], "den": ["redZoneTrips"], "kind": "ratio"},
    "redZoneTdPctAllowed": {"label": "RZ TD % Allowed", "num": ["redZoneTds"], "den": ["redZoneTrips"], "kind": "ratio", "allowed": True, "lowerIsBetter": True},
    "insideFiveTdPct": {"label": "Inside-5 TD %", "num": ["insideFiveTds"], "den": ["insideFiveTrips"], "kind": "ratio"},
    "insideFiveTdPctAllowed": {"label": "Inside-5 TD % Allowed", "num": ["insideFiveTds"], "den": ["insideFiveTrips"], "kind": "ratio", "allowed": True, "lowerIsBetter": True},
    "redZoneTurnovers": {"label": "RZ Turnovers", "num": ["redZoneTurnovers"], "lowerIsBetter": True},
    "redZoneTakeaways": {"label": "RZ Takeaways", "num": ["redZoneTurnovers"], "allowed": True},
    "redZoneDowns": {"label": "RZ Turnovers on Downs", "num": ["redZoneDowns"], "lowerIsBetter": True},
    "redZoneStopsOnDowns": {"label": "RZ Stops on Downs", "num": ["redZoneDowns"], "allowed": True},
    "thirdDownPct": {"label": "3rd Down %", "num": ["thirdDownConvs"], "den": ["thirdDownAttempts"], "kind": "ratio"},
    "thirdDownPctAllowed": {"label": "3rd Down % Allowed", "num": ["thirdDownConvs"], "den": ["thirdDownAttempts"], "kind": "ratio", "allowed": True, "lowerIsBetter": True},
    "fourthDownPct": {"label": "4th Down %", "num": ["fourthDownConvs"], "den": ["fourthDownAttempts"], "kind": "ratio"},
    "fourthDownPctAllowed": {"label": "4th Down % Allowed", "num": ["fourthDownConvs"], "den": ["fourthDownAttempts"], "kind": "ratio", "allowed": True, "lowerIsBetter": True},

    # Special teams
    "fieldGoalsMade": {"label": "FGs Made", "num": ["fieldGoalsMade"]},
    "fieldGoalAttempts": {"label": "FG Attempts", "num": ["fieldGoalAttempts"]},
    "fieldGoalPct": {"label": "FG %", "num": ["fieldGoalsMade"], "den": ["fieldGoalAttempts"], "kind": "ratio"},
    "longFieldGoalPct": {"label": "FG % 40+", "num": ["longFieldGoalsMade"], "den": ["longFieldGoalAttempts"], "kind": "ratio"},
    "extraPointPct": {"label": "XP %", "num": ["extraPointsMade"], "den": ["extraPointAttempts"], "kind": "ratio"},
    "punts": {"label": "Punts", "num": ["totalPunts"], "lowerIsBetter": True},
    "puntsInsideTen": {"label": "Punts Inside 10", "num": ["opponentPinnedInsideTen"]},
    "returnTds": {"label": "Return TDs", "num": ["returnTds"]},
    "returnTdsAllowed": {"label": "Return TDs Allowed", "num": ["returnTds"], "allowed": True, "lowerIsBetter": True},
    "kicksBlocked": {"label": "Kicks Blocked", "num": ["kicksBlocked"]},
    "kicksBlockedAllowed": {"label": "Kicks Had Blocked", "num": ["kicksBlocked"], "allowed": True, "lowerIsBetter": True},
    "averageDriveStart": {"label": "Avg Drive Start", "num": ["driveStartYards"], "den": ["drivesWithStart"], "kind": "average"},
    "averageDriveStartAllowed": {"label": "Opp Avg Drive Start", "num": ["driveStartYards"], "den": ["drivesWithStart"], "kind": "average", "allowed": True, "lowerIsBetter": True},
}

# Raw keys worked out from drives and plays rather than read off teamMatchPerformance.
MATCHUP_PLAY_KEYS = [
    "redZoneTrips", "redZoneTds", "insideFiveTrips", "insideFiveTds", "redZoneTurnovers", "redZoneDowns",
    "tdsOutsideRedZone", "pointsOffTurnovers", "firstHalfPoints", "secondHalfPoints",
    "longFieldGoalsMade", "longFieldGoalAttempts", "returnTds", "kicksBlocked",
    "driveStartYards", "drivesWithStart",
]

# player.playerPosition -> the receiving-yards key it counts toward. Fullbacks
# go in with the running backs. These come from the receiver splits, so a game
# only has them once its play-by-play is pulled - drives alone aren't enough.
MATCHUP_RECEIVING_POSITION_KEYS = {2: "wrReceivingYards", 3: "teReceivingYards", 4: "rbReceivingYards", 5: "rbReceivingYards"}
MATCHUP_RECEIVING_KEYS = sorted(set(MATCHUP_RECEIVING_POSITION_KEYS.values()))


def matchupScoringPlayPoints(pointsScored, playDescription):
    # Touchdowns carry 6; the try after them is only in the description.
    if pointsScored != 6:
        return pointsScored or 0
    description = playDescription or ""
    if MATCHUP_EXTRA_POINT_REGEX.search(description):
        return 7
    if MATCHUP_TWO_POINT_REGEX.search(description):
        return 8
    return 6


def getMatchupSeasonStats(seasonYear):
    # Everything the Matchup tables rank, for every team-game in a season:
    # returns ({(teamEspnId, week): {raw key: value}}, {(teamEspnId, week): opponentEspnId}).
    # A team-game has the teamMatchPerformance keys once its stats are pulled,
    # and the play keys once its play-by-play is pulled.
    seasonYear = int(seasonYear)
    espnIdByTeamId = dict(nflTeam.objects.values_list('id', 'espnId'))

    seasonMatches = {}
    opponentByTeamWeek = {}
    for matchId, weekOfSeason, homeEspnId, awayEspnId in nflMatch.objects.filter(
        yearOfSeason = seasonYear, weekOfSeason__gte = 1,
    ).values_list('id', 'weekOfSeason', 'homeTeamEspnId', 'awayTeamEspnId'):
        seasonMatches[matchId] = (weekOfSeason, homeEspnId, awayEspnId)
        opponentByTeamWeek[(homeEspnId, weekOfSeason)] = awayEspnId
        opponentByTeamWeek[(awayEspnId, weekOfSeason)] = homeEspnId

    def otherTeam(matchId, teamEspnId):
        weekOfSeason, homeEspnId, awayEspnId = seasonMatches[matchId]
        return awayEspnId if teamEspnId == homeEspnId else homeEspnId

    teamGameStats = {}
    performanceFields = sorted({rawKey for metric in MATCHUP_METRICS.values()
        for rawKey in metric["num"] + metric.get("den", []) if rawKey not in MATCHUP_PLAY_KEYS + MATCHUP_RECEIVING_KEYS})
    for performanceRow in teamMatchPerformance.objects.filter(
        yearOfSeason = seasonYear, weekOfSeason__gte = 1,
    ).values('teamEspnId', 'weekOfSeason', *performanceFields):
        # A re-pull can leave more than one row for a team's week; they carry the
        # same figures, so the last one read stands.
        rawStats = teamGameStats.setdefault((performanceRow['teamEspnId'], performanceRow['weekOfSeason']), {})
        for fieldName in performanceFields:
            rawStats[fieldName] = float(performanceRow[fieldName]) if performanceRow[fieldName] != None else None

    # --- Drives: red zone trips, turnovers there, drive starts, points off turnovers ---
    drivesByMatch = {}
    for driveId, matchId, offenseTeamId, sequenceNumber, driveResult in driveOfPlay.objects.filter(
        nflMatch_id__in = list(seasonMatches),
    ).values_list('id', 'nflMatch_id', 'teamOnOffense_id', 'sequenceNumber', 'driveResult'):
        drivesByMatch.setdefault(matchId, []).append({
            'id': driveId, 'team': espnIdByTeamId.get(offenseTeamId), 'sequence': sequenceNumber,
            'result': driveResult, 'closest': None, 'firstSequence': None, 'start': None,
        })
    drivesById = {drive['id']: drive for matchDrives in drivesByMatch.values() for drive in matchDrives}

    playStats = {}
    def addPlayStat(matchId, teamEspnId, rawKey, amount = 1):
        playStats.setdefault((matchId, teamEspnId), dict.fromkeys(MATCHUP_PLAY_KEYS, 0))[rawKey] += amount

    for driveId, matchId, offenseTeamId, playType, yardsFromEndzone, sequenceNumber in playByPlay.objects.filter(
        nflMatch_id__in = list(seasonMatches), playType__in = MATCHUP_SCRIMMAGE_PLAY_TYPES,
    ).values_list('driveOfPlay_id', 'nflMatch_id', 'teamOnOffense_id', 'playType', 'yardsFromEndzone', 'sequenceNumber'):
        if yardsFromEndzone == None:
            continue
        drive = drivesById.get(driveId)
        if drive != None:
            if drive['closest'] == None or yardsFromEndzone < drive['closest']:
                drive['closest'] = yardsFromEndzone
            if sequenceNumber != None and (drive['firstSequence'] == None or sequenceNumber < drive['firstSequence']):
                drive['firstSequence'] = sequenceNumber
                drive['start'] = 100 - yardsFromEndzone
        if playType in MATCHUP_FIELD_GOAL_PLAY_TYPES and yardsFromEndzone + 17 >= 40:
            kickingTeam = espnIdByTeamId.get(offenseTeamId)
            addPlayStat(matchId, kickingTeam, "longFieldGoalAttempts")
            if playType == 13:
                addPlayStat(matchId, kickingTeam, "longFieldGoalsMade")
        if playType == 41:
            addPlayStat(matchId, otherTeam(matchId, espnIdByTeamId.get(offenseTeamId)), "kicksBlocked")

    # Blocked punts aren't scrimmage plays, so they're counted on their own.
    for matchId, offenseTeamId in playByPlay.objects.filter(
        nflMatch_id__in = list(seasonMatches), playType = 25,
    ).values_list('nflMatch_id', 'teamOnOffense_id'):
        addPlayStat(matchId, otherTeam(matchId, espnIdByTeamId.get(offenseTeamId)), "kicksBlocked")

    # --- Scoring plays: points by half, long TDs, return TDs, points per drive ---
    pointsByDriveTeam = {}
    for driveId, matchId, offenseTeamId, playType, pointsScored, offenseScored, yardsFromEndzone, quarter, playDescription in playByPlay.objects.filter(
        nflMatch_id__in = list(seasonMatches), scoringPlay = True,
    ).values_list('driveOfPlay_id', 'nflMatch_id', 'teamOnOffense_id', 'playType', 'pointsScored',
                  'offenseScored', 'yardsFromEndzone', 'quarter', 'playDescription'):
        offenseEspnId = espnIdByTeamId.get(offenseTeamId)
        scoringTeam = offenseEspnId if offenseScored else otherTeam(matchId, offenseEspnId)
        playPoints = matchupScoringPlayPoints(pointsScored, playDescription)
        addPlayStat(matchId, scoringTeam, "firstHalfPoints" if quarter in ["1", "2"] else "secondHalfPoints", playPoints)
        pointsByDriveTeam[(driveId, scoringTeam)] = pointsByDriveTeam.get((driveId, scoringTeam), 0) + playPoints
        if (pointsScored or 0) >= 6:
            if offenseScored and playType in [1, 2] and yardsFromEndzone != None and yardsFromEndzone > 20:
                addPlayStat(matchId, scoringTeam, "tdsOutsideRedZone")
            # Kickoffs list the receiving team on offense; punts list the punting team.
            if (playType == 28 and offenseScored) or (playType == 24 and not offenseScored):
                addPlayStat(matchId, scoringTeam, "returnTds")

    # --- Receiving yards by the catcher's position ---
    # Same counting as the players' receiving yards (TEAM_WEEKLY_STATS): one
    # catch per player per play, nothing on a nullified play. Both teams in a
    # game with any catches stored start at 0 for every position.
    receivingStats = {}
    countedCatches = set()
    for playerId, playId, matchId, offenseTeamId, playDescription, yardsFromEndzone, playerPosition, playerRole, playerName in receiverStatSplit.objects.filter(
        play__nflMatch_id__in = list(seasonMatches),
    ).values_list('player_id', 'play_id', 'play__nflMatch_id', 'play__teamOnOffense_id',
                  'play__playDescription', 'play__yardsFromEndzone', 'player__playerPosition', 'playerRole', 'player__name'):
        for teamEspnId in seasonMatches[matchId][1:]:
            receivingStats.setdefault((matchId, teamEspnId), dict.fromkeys(MATCHUP_RECEIVING_KEYS, 0))
        positionKey = MATCHUP_RECEIVING_POSITION_KEYS.get(playerPosition)
        receivingTeam = espnIdByTeamId.get(offenseTeamId)
        if positionKey == None or (matchId, receivingTeam) not in receivingStats or (playerId, playId) in countedCatches or playWasNullified(playDescription):
            continue
        countedCatches.add((playerId, playId))
        receivingStats[(matchId, receivingTeam)][positionKey] += receivingYardsOnPlay(playDescription, yardsFromEndzone, playerRole, playerName)

    for matchId, matchDrives in drivesByMatch.items():
        matchDrives.sort(key = lambda drive: drive['sequence'] or 0)
        for driveIndex, drive in enumerate(matchDrives):
            if drive['team'] == None:
                continue
            # Every team with a drive has play stats, even if they're all 0.
            playStats.setdefault((matchId, drive['team']), dict.fromkeys(MATCHUP_PLAY_KEYS, 0))
            if drive['start'] != None:
                addPlayStat(matchId, drive['team'], "driveStartYards", drive['start'])
                addPlayStat(matchId, drive['team'], "drivesWithStart")
            if drive['closest'] != None and drive['closest'] <= 20:
                addPlayStat(matchId, drive['team'], "redZoneTrips")
                if drive['result'] in [1, 11]:
                    addPlayStat(matchId, drive['team'], "redZoneTds")
                if drive['result'] in [7, 8, 9, 10]:
                    addPlayStat(matchId, drive['team'], "redZoneTurnovers")
                if drive['result'] == 12:
                    addPlayStat(matchId, drive['team'], "redZoneDowns")
            if drive['closest'] != None and drive['closest'] <= 5:
                addPlayStat(matchId, drive['team'], "insideFiveTrips")
                if drive['result'] in [1, 11]:
                    addPlayStat(matchId, drive['team'], "insideFiveTds")
            if drive['result'] in [7, 8, 9, 10]:
                # A return TD scores on the turnover drive itself; otherwise the
                # points come on the next drive, if the other team has it.
                takeawayTeam = otherTeam(matchId, drive['team'])
                pointsAfter = pointsByDriveTeam.get((drive['id'], takeawayTeam), 0)
                if driveIndex + 1 < len(matchDrives) and matchDrives[driveIndex + 1]['team'] == takeawayTeam:
                    pointsAfter += pointsByDriveTeam.get((matchDrives[driveIndex + 1]['id'], takeawayTeam), 0)
                addPlayStat(matchId, takeawayTeam, "pointsOffTurnovers", pointsAfter)

    for (matchId, teamEspnId), rawPlayStats in list(playStats.items()) + list(receivingStats.items()):
        if teamEspnId == None:
            continue
        weekOfSeason = seasonMatches[matchId][0]
        teamGameStats.setdefault((teamEspnId, weekOfSeason), {}).update(rawPlayStats)

    return teamGameStats, opponentByTeamWeek


def matchupMetricValue(metricKey, teamGameStats, opponentByTeamWeek, teamEspnId, weekOfSeason):
    # One team-game's (num, den) for a metric - den is None for counts - or None
    # when that game isn't stored (a bye, not played, or not pulled yet).
    metric = MATCHUP_METRICS[metricKey]
    sourceTeam = opponentByTeamWeek.get((teamEspnId, weekOfSeason)) if metric.get("allowed") else teamEspnId
    if sourceTeam == None or (teamEspnId, weekOfSeason) not in opponentByTeamWeek:
        return None
    rawStats = teamGameStats.get((sourceTeam, weekOfSeason))
    if rawStats == None:
        return None
    rawKeys = metric["num"] + metric.get("den", [])
    if any(rawStats.get(rawKey) == None for rawKey in rawKeys):
        return None
    numerator = sum(rawStats[rawKey] for rawKey in metric["num"])
    denominator = sum(rawStats[rawKey] for rawKey in metric["den"]) if "den" in metric else None
    return (numerator, denominator)


def matchupMetricScore(metricKey, numerator, denominator):
    # What a metric is ranked on: the count, the percentage or the average.
    kind = MATCHUP_METRICS[metricKey].get("kind", "count")
    if kind == "count":
        return numerator
    if not denominator:
        return None
    return numerator / denominator * (100 if kind == "ratio" else 1)


def formatMatchupMetric(metricKey, numerator, denominator, isTotal):
    # Weekly ratio cells read "2/3"; totals read "57.1%". Averages one decimal.
    kind = MATCHUP_METRICS[metricKey].get("kind", "count")
    if kind == "count":
        return f"{numerator:g}"
    if kind == "ratio" and not isTotal:
        return f"{numerator:g}/{denominator:g}"
    score = matchupMetricScore(metricKey, numerator, denominator)
    if score == None:
        return "0/0" if kind == "ratio" else "–"
    return f"{score:.1f}%" if kind == "ratio" else f"{score:.1f}"


def rankMatchupMetric(metricKey, teamGameStats, opponentByTeamWeek, throughWeek):
    # {teamEspnId: {'rank', 'teamCount', 'numerator', 'denominator'}} over weeks
    # 1..throughWeek, best first. Teams with nothing to go on are left out.
    metric = MATCHUP_METRICS[metricKey]
    teamTotals = {}
    for teamEspnId in {teamEspnId for teamEspnId, weekOfSeason in opponentByTeamWeek}:
        numerator, denominator, gamesCounted = 0, 0, 0
        for weekOfSeason in range(1, throughWeek + 1):
            weekValue = matchupMetricValue(metricKey, teamGameStats, opponentByTeamWeek, teamEspnId, weekOfSeason)
            if weekValue == None:
                continue
            gamesCounted += 1
            numerator += weekValue[0]
            denominator += weekValue[1] or 0
        if gamesCounted == 0:
            continue
        totalDenominator = denominator if "den" in metric else None
        score = matchupMetricScore(metricKey, numerator, totalDenominator)
        teamTotals[teamEspnId] = {'numerator': numerator, 'denominator': totalDenominator, 'score': score}

    # Tied teams share a rank and the next rank skips ahead (1, 2, 2, 4); 'tied'
    # marks them so the page can show "T-2". Scores are rounded before comparing
    # so 2/3 and 4/6 count as the same percentage.
    def sortScore(teamEspnId):
        score = round(teamTotals[teamEspnId]['score'], 9)
        return score if metric.get("lowerIsBetter") else -score
    rankedTeams = sorted((teamEspnId for teamEspnId in teamTotals if teamTotals[teamEspnId]['score'] != None), key = sortScore)
    teamsPerScore = {}
    for teamEspnId in rankedTeams:
        teamsPerScore[sortScore(teamEspnId)] = teamsPerScore.get(sortScore(teamEspnId), 0) + 1
    for rankIndex, teamEspnId in enumerate(rankedTeams):
        if rankIndex > 0 and sortScore(teamEspnId) == sortScore(rankedTeams[rankIndex - 1]):
            teamTotals[teamEspnId]['rank'] = teamTotals[rankedTeams[rankIndex - 1]]['rank']
        else:
            teamTotals[teamEspnId]['rank'] = rankIndex + 1
        teamTotals[teamEspnId]['tied'] = teamsPerScore[sortScore(teamEspnId)] > 1
    for teamTotal in teamTotals.values():
        teamTotal['teamCount'] = len(rankedTeams)
    return teamTotals
