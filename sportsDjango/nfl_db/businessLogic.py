from nfl_db import models
from nfl_db import bettingModelV3
from nfl_db.models import nflMatch, teamMatchPerformance, nflTeam, driveOfPlay, bettingModelResult, player
from django.db.models import Q
from datetime import datetime, timedelta
import json


    
class individualBettingModelResult:
    team1Name   =""
    team2Name   =""
    team1TotalOffensiveYardsPerGame     = 0.0
    team1TotalYardsPerPoint             = 0.0
    team1TotalDefensiveYardPerGame      = 0.0
    team1TotalDefensiveYardsPerPoint    = 0.0

    team2TotalOffensiveYardsPerGame     = 0.0
    team2TotalYardsPerPoint             = 0.0
    team2TotalDefensiveYardPerGame      = 0.0
    team2TotalDefensiveYardsPerPoint    = 0.0

    team1ExpectedYardsPerGame = 0.0
    team1ExpectedYardsPerPoint = 0.0

    team2ExpectedYardsPerGame = 0.0
    team2ExpectedYardsPerPoint = 0.0

    team1CalculatedPoints = 0.0
    team2CalculatedPoints = 0.0   

    team1ActualYards = 0.0
    team2ActualYards = 0.0 
    team1ActualPoints = 0.0
    team2ActualPoints = 0.0

    calculatedSpread = 0.0
    bookProvidedSpread = 0.0
    actualSpread = 0.0

    calculatedTotal = 0.0
    bookProvidedTotal = 0.0
    actualTotal = 0.0

    gameCompleted = False

    overUnderBet = ""
    overUnderBetIsCorrect = "None"

    lineBet = ""
    lineBetIsCorrect = "None"

    t1_OffenseYardsPerGameRank = 0
    t1_OffenseYardsPerPointRank = 0
    t1_OffenseTotalPointsRank = 0
    t1_DefenseYardsRank = 0
    t1_DefenseYardsPerPointRank = 0
    t1_DefenseTotalPointsRank = 0

    t2_OffenseYardsPerGameRank = 0
    t2_OffenseYardsPerPointRank = 0
    t2_OffenseTotalPointsRank = 0
    t2_DefenseYardsRank = 0
    t2_DefenseYardsPerPointRank = 0
    t2_DefenseTotalPointsRank = 0

    betRankScore = 0

    previousWeekNotFinished = False

    matchModelDetails = None

    homeTeamInjuries = []
    awayTeamInjuries = []

    homeTeamExplosiveRush = 0
    homeTeamExplosiveRecs = 0 
    awayTeamExplosiveRush = 0
    awayTeamExplosiveRecs = 0 

    homeTeamExplosiveRushAllowed = 0
    homeTeamExplosiveRecsAllowed = 0 
    awayTeamExplosiveRushAllowed = 0
    awayTeamExplosiveRecsAllowed = 0 

    homeTeamTurnoverDiff = 0
    awayTeamTurnoverDiff = 0
    

    def __init__(self, t1name, t1oypg, t1ypp, t1dypg, t1dypp, t2name, t2oypg, t2ypp, t2dypg, t2dypp):
        
        self.team1Name = t1name
        self.team1TotalOffensiveYardsPerGame    = round(t1oypg, 2)
        self.team1TotalYardsPerPoint            = round(t1ypp, 2)
        self.team1TotalDefensiveYardsPerGame    = round(t1dypg, 2)
        self.team1TotalDefensiveYardsPerPoint   = round(t1dypp, 2)

        self.team2Name = t2name
        self.team2TotalOffensiveYardsPerGame    = round(t2oypg, 2)
        self.team2TotalYardsPerPoint            = round(t2ypp, 2)
        self.team2TotalDefensiveYardsPerGame    = round(t2dypg, 2)
        self.team2TotalDefensiveYardsPerPoint   = round(t2dypp, 2)

        self.team1ExpectedYardsPerGame  = round(((self.team1TotalOffensiveYardsPerGame + self.team2TotalDefensiveYardsPerGame)/2), 2)
        self.team1ExpectedYardsPerPoint = round(((self.team1TotalYardsPerPoint + self.team2TotalDefensiveYardsPerPoint)/2), 2)

        self.team2ExpectedYardsPerGame  = round((self.team2TotalOffensiveYardsPerGame + self.team1TotalDefensiveYardsPerGame)/2, 2)
        self.team2ExpectedYardsPerPoint = round((self.team2TotalYardsPerPoint + self.team1TotalDefensiveYardsPerPoint)/2, 2)

        if self.team1ExpectedYardsPerPoint != 0 and self.team2ExpectedYardsPerPoint != 0:
            self.team1CalculatedPoints = round(self.team1ExpectedYardsPerGame/self.team1ExpectedYardsPerPoint, 0)
            self.team2CalculatedPoints = round(self.team2ExpectedYardsPerGame/self.team2ExpectedYardsPerPoint, 0)
        else:
            self.team1CalculatedPoints = 0
            self.team2CalculatedPoints = 0

        self.calculatedSpread = self.team2CalculatedPoints - self.team1CalculatedPoints
        self.calculatedTotal = self.team1CalculatedPoints + self.team2CalculatedPoints

    

def generateBettingModelV1(gameData, seasonWeek, seasonYear, movingAverageWeeks = 0):
    homeTeamEspnId = gameData['competitions'][0]['competitors'][0]['id']                    
    awayTeamEspnId = gameData['competitions'][0]['competitors'][1]['id']

    homeTeamObject = nflTeam.objects.get(espnId = homeTeamEspnId)
    homeTeamName = homeTeamObject.abbreviation

    awayTeamObject = nflTeam.objects.get(espnId = awayTeamEspnId)
    awayTeamName = awayTeamObject.abbreviation

    homeTeamPastGames = nflMatch.objects.filter(homeTeamEspnId = homeTeamEspnId, weekOfSeason__lt = seasonWeek, yearOfSeason = seasonYear, completed = True) | nflMatch.objects.filter(awayTeamEspnId = homeTeamEspnId, weekOfSeason__lt = seasonWeek, yearOfSeason = seasonYear, completed = True)

    awayTeamPastGames = nflMatch.objects.filter(homeTeamEspnId = awayTeamEspnId, weekOfSeason__lt = seasonWeek, yearOfSeason = seasonYear, completed = True) | nflMatch.objects.filter(awayTeamEspnId = awayTeamEspnId, weekOfSeason__lt = seasonWeek, yearOfSeason = seasonYear, completed = True)

    homeTeamGamesPlayed = homeTeamPastGames.count()
    awayTeamGamesPlayed = awayTeamPastGames.count()

    homeTeamLastWeeksGame = homeTeamPastGames.filter(weekOfSeason = seasonWeek - 1)
    awayTeamLastWeeksGame = awayTeamPastGames.filter(weekOfSeason = seasonWeek - 1)

    if seasonWeek != 1 and len(homeTeamLastWeeksGame) == 0:
        
        if len(nflMatch.objects.filter(homeTeamEspnId = homeTeamEspnId, weekOfSeason = seasonWeek - 1, yearOfSeason = seasonYear, completed = False)) == 0 and len(nflMatch.objects.filter(awayTeamEspnId = homeTeamEspnId, weekOfSeason = seasonWeek - 1, yearOfSeason = seasonYear, completed = False)) == 0:
            pass
        else:
            modelResult = individualBettingModelResult(homeTeamName, 0, 0, 0, 0, awayTeamName, 0, 0, 0, 0)
            modelResult.previousWeekNotFinished = True
            return modelResult
        
    if seasonWeek != 1 and len(awayTeamLastWeeksGame) == 0:
        if len(nflMatch.objects.filter(homeTeamEspnId = awayTeamEspnId, weekOfSeason = seasonWeek - 1, yearOfSeason = seasonYear, completed = False)) == 0 and len(nflMatch.objects.filter(awayTeamEspnId = awayTeamEspnId, weekOfSeason = seasonWeek - 1, yearOfSeason = seasonYear, completed = False)) == 0:
                pass
        else:
            modelResult = individualBettingModelResult(homeTeamName, 0, 0, 0, 0, awayTeamName, 0, 0, 0, 0)
            modelResult.previousWeekNotFinished = True
            return modelResult
        

    homeTeamTotalOffenseYards = 0
    homeTeamTotalPoints = 0
   


    homeTeamTotalYardsAllowed = 0
    homeTeamTotalPointsAllowed = 0
    

    for homeTeamPastMatch in homeTeamPastGames:
        if int(homeTeamEspnId) == int(homeTeamPastMatch.homeTeamEspnId):
            homeTeamTotalOffenseYards   += homeTeamPastMatch.homeTeamTotalYards
            homeTeamTotalPoints         += homeTeamPastMatch.homeTeamPoints
            homeTeamTotalYardsAllowed   += homeTeamPastMatch.homeTeamYardsAllowed
            homeTeamTotalPointsAllowed  += homeTeamPastMatch.homeTeamPointsAllowed

        else:
            homeTeamTotalOffenseYards   += homeTeamPastMatch.awayTeamTotalYards
            homeTeamTotalPoints         += homeTeamPastMatch.awayTeamPoints
            homeTeamTotalYardsAllowed   += homeTeamPastMatch.awayTeamYardsAllowed
            homeTeamTotalPointsAllowed  += homeTeamPastMatch.awayTeamPointsAllowed
           

    awayTeamTotalOffenseYards = 0
    awayTeamTotalPoints = 0

    
    awayTeamTotalYardsAllowed = 0
    awayTeamTotalPointsAllowed = 0


    for awayTeamPastMatch in awayTeamPastGames:
        if int(awayTeamEspnId) == int(awayTeamPastMatch.homeTeamEspnId):
            awayTeamTotalOffenseYards   += awayTeamPastMatch.homeTeamTotalYards
            awayTeamTotalPoints         += awayTeamPastMatch.homeTeamPoints
            awayTeamTotalYardsAllowed   += awayTeamPastMatch.homeTeamYardsAllowed
            awayTeamTotalPointsAllowed  += awayTeamPastMatch.homeTeamPointsAllowed
 
        else:
            awayTeamTotalOffenseYards   += awayTeamPastMatch.awayTeamTotalYards
            awayTeamTotalPoints         += awayTeamPastMatch.awayTeamPoints
            awayTeamTotalYardsAllowed   += awayTeamPastMatch.awayTeamYardsAllowed
            awayTeamTotalPointsAllowed  += awayTeamPastMatch.awayTeamPointsAllowed
       

    team1TotalOffensiveYardsPerGame     = homeTeamTotalOffenseYards/homeTeamGamesPlayed
    team1TotalYardsPerPoint             = homeTeamTotalOffenseYards/homeTeamTotalPoints
    team1TotalDefensiveYardsPerGame     = homeTeamTotalYardsAllowed/homeTeamGamesPlayed
    team1TotalDefensiveYardsPerPoint    = homeTeamTotalYardsAllowed/homeTeamTotalPointsAllowed

    team2TotalOffensiveYardsPerGame     = awayTeamTotalOffenseYards/awayTeamGamesPlayed
    team2TotalYardsPerPoint             = awayTeamTotalOffenseYards/awayTeamTotalPoints
    team2TotalDefensiveYardsPerGame     = awayTeamTotalYardsAllowed/awayTeamGamesPlayed
    team2TotalDefensiveYardsPerPoint    = awayTeamTotalYardsAllowed/awayTeamTotalPointsAllowed

    return individualBettingModelResult(homeTeamName, team1TotalOffensiveYardsPerGame, team1TotalYardsPerPoint, team1TotalDefensiveYardsPerGame, team1TotalDefensiveYardsPerPoint, awayTeamName, team2TotalOffensiveYardsPerGame, team2TotalYardsPerPoint, team2TotalDefensiveYardsPerGame, team2TotalDefensiveYardsPerPoint)

def generateBettingModelHistV1(gameData, movingAverageWeeks = 0):
    homeTeamEspnId = gameData.homeTeamEspnId                    
    awayTeamEspnId = gameData.awayTeamEspnId
    
    homeTeamObject = nflTeam.objects.get(espnId = homeTeamEspnId)
    homeTeamName = homeTeamObject.abbreviation

    awayTeamObject = nflTeam.objects.get(espnId = awayTeamEspnId)
    awayTeamName = awayTeamObject.abbreviation

    if movingAverageWeeks != 0:
        if movingAverageWeeks >= gameData.weekOfSeason:
            lastWeekOfPreviousSeason = 18 if gameData.yearOfSeason - 1 >= 2021 else 17
            homeTeamPastGames = nflMatch.objects.filter(homeTeamEspnId = homeTeamEspnId, weekOfSeason__lt = gameData.weekOfSeason, weekOfSeason__gte = gameData.weekOfSeason - movingAverageWeeks, yearOfSeason = gameData.yearOfSeason, completed = True) | \
                                nflMatch.objects.filter(awayTeamEspnId = homeTeamEspnId, weekOfSeason__lt = gameData.weekOfSeason, weekOfSeason__gte = gameData.weekOfSeason - movingAverageWeeks, yearOfSeason = gameData.yearOfSeason, completed = True) | \
                                nflMatch.objects.filter(homeTeamEspnId = homeTeamEspnId, weekOfSeason__lte = lastWeekOfPreviousSeason, weekOfSeason__gte = lastWeekOfPreviousSeason + (gameData.weekOfSeason - movingAverageWeeks), yearOfSeason = gameData.yearOfSeason - 1, completed = True) | \
                                nflMatch.objects.filter(awayTeamEspnId = homeTeamEspnId, weekOfSeason__lte = lastWeekOfPreviousSeason, weekOfSeason__gte = lastWeekOfPreviousSeason + (gameData.weekOfSeason - movingAverageWeeks), yearOfSeason = gameData.yearOfSeason - 1, completed = True)

            awayTeamPastGames = nflMatch.objects.filter(homeTeamEspnId = awayTeamEspnId, weekOfSeason__lt = gameData.weekOfSeason, weekOfSeason__gte = gameData.weekOfSeason - movingAverageWeeks, yearOfSeason = gameData.yearOfSeason, completed = True) | \
                                nflMatch.objects.filter(awayTeamEspnId = awayTeamEspnId, weekOfSeason__lt = gameData.weekOfSeason, weekOfSeason__gte = gameData.weekOfSeason - movingAverageWeeks, yearOfSeason = gameData.yearOfSeason, completed = True) | \
                                nflMatch.objects.filter(homeTeamEspnId = awayTeamEspnId, weekOfSeason__lte = lastWeekOfPreviousSeason, weekOfSeason__gte = lastWeekOfPreviousSeason + (gameData.weekOfSeason - movingAverageWeeks), yearOfSeason = gameData.yearOfSeason - 1, completed = True) | \
                                nflMatch.objects.filter(awayTeamEspnId = awayTeamEspnId, weekOfSeason__lte = lastWeekOfPreviousSeason, weekOfSeason__gte = lastWeekOfPreviousSeason + (gameData.weekOfSeason - movingAverageWeeks), yearOfSeason = gameData.yearOfSeason - 1, completed = True)

        else:
            homeTeamPastGames = nflMatch.objects.filter(homeTeamEspnId = homeTeamEspnId, weekOfSeason__lt = gameData.weekOfSeason, weekOfSeason__gte = gameData.weekOfSeason - movingAverageWeeks, yearOfSeason = gameData.yearOfSeason, completed = True) | \
                                nflMatch.objects.filter(awayTeamEspnId = homeTeamEspnId, weekOfSeason__lt = gameData.weekOfSeason, weekOfSeason__gte = gameData.weekOfSeason - movingAverageWeeks, yearOfSeason = gameData.yearOfSeason, completed = True)

            awayTeamPastGames = nflMatch.objects.filter(homeTeamEspnId = awayTeamEspnId, weekOfSeason__lt = gameData.weekOfSeason, weekOfSeason__gte = gameData.weekOfSeason - movingAverageWeeks, yearOfSeason = gameData.yearOfSeason, completed = True) | \
                                nflMatch.objects.filter(awayTeamEspnId = awayTeamEspnId, weekOfSeason__lt = gameData.weekOfSeason, weekOfSeason__gte = gameData.weekOfSeason - movingAverageWeeks, yearOfSeason = gameData.yearOfSeason, completed = True)

    else:
        homeTeamPastGames = nflMatch.objects.filter(homeTeamEspnId = homeTeamEspnId, weekOfSeason__lt = gameData.weekOfSeason, yearOfSeason = gameData.yearOfSeason, completed = True) | nflMatch.objects.filter(awayTeamEspnId = homeTeamEspnId, weekOfSeason__lt = gameData.weekOfSeason, yearOfSeason = gameData.yearOfSeason, completed = True)

        awayTeamPastGames = nflMatch.objects.filter(homeTeamEspnId = awayTeamEspnId, weekOfSeason__lt = gameData.weekOfSeason, yearOfSeason = gameData.yearOfSeason, completed = True) | nflMatch.objects.filter(awayTeamEspnId = awayTeamEspnId, weekOfSeason__lt = gameData.weekOfSeason, yearOfSeason = gameData.yearOfSeason, completed = True)

    homeTeamGamesPlayed = homeTeamPastGames.count()
    awayTeamGamesPlayed = awayTeamPastGames.count()

    if homeTeamGamesPlayed == 0:
        getSeasonYear = gameData.yearOfSeason - 1
        homeTeamPastGames = nflMatch.objects.filter(homeTeamEspnId = homeTeamEspnId, weekOfSeason__lt = 19, yearOfSeason = getSeasonYear, completed = True) | nflMatch.objects.filter(awayTeamEspnId = homeTeamEspnId, weekOfSeason__lt = 19, yearOfSeason = getSeasonYear, completed = True)

        homeTeamGamesPlayed = homeTeamPastGames.count()

        awayTeamPastGames = nflMatch.objects.filter(homeTeamEspnId = awayTeamEspnId, weekOfSeason__lt = 19, yearOfSeason = getSeasonYear, completed = True) | nflMatch.objects.filter(awayTeamEspnId = awayTeamEspnId, weekOfSeason__lt = 19, yearOfSeason = getSeasonYear, completed = True)

        awayTeamGamesPlayed = awayTeamPastGames.count()
        
    homeTeamLastWeeksGame = homeTeamPastGames.filter(weekOfSeason = gameData.weekOfSeason - 1, yearOfSeason = gameData.yearOfSeason)
    awayTeamLastWeeksGame = awayTeamPastGames.filter(weekOfSeason = gameData.weekOfSeason - 1, yearOfSeason = gameData.yearOfSeason)

    if gameData.weekOfSeason != 1 and len(homeTeamLastWeeksGame) == 0:
        
        if len(nflMatch.objects.filter(homeTeamEspnId = homeTeamEspnId, weekOfSeason = gameData.weekOfSeason - 1, yearOfSeason = gameData.yearOfSeason, completed = False)) == 0 and len(nflMatch.objects.filter(awayTeamEspnId = homeTeamEspnId, weekOfSeason = gameData.weekOfSeason - 1, yearOfSeason = gameData.yearOfSeason, completed = False)) == 0:
            pass
        else:
            modelResult = individualBettingModelResult(homeTeamName, 0, 0, 0, 0, awayTeamName, 0, 0, 0, 0)
            modelResult.previousWeekNotFinished = True
            return modelResult
        
    if gameData.weekOfSeason != 1 and len(awayTeamLastWeeksGame) == 0:
        if len(nflMatch.objects.filter(homeTeamEspnId = awayTeamEspnId, weekOfSeason = gameData.weekOfSeason - 1, yearOfSeason = gameData.yearOfSeason, completed = False)) == 0 and len(nflMatch.objects.filter(awayTeamEspnId = awayTeamEspnId, weekOfSeason = gameData.weekOfSeason - 1, yearOfSeason = gameData.yearOfSeason, completed = False)) == 0:
                pass
        else:
            modelResult = individualBettingModelResult(homeTeamName, 0, 0, 0, 0, awayTeamName, 0, 0, 0, 0)
            modelResult.previousWeekNotFinished = True
            return modelResult
    

    homeTeamTotalOffenseYards = 0
    homeTeamTotalPoints = 0

    homeTeamTotalYardsAllowed = 0
    homeTeamTotalPointsAllowed = 0

    for homeTeamPastMatch in homeTeamPastGames:
        if int(homeTeamEspnId) == int(homeTeamPastMatch.homeTeamEspnId):
            homeTeamTotalOffenseYards   += homeTeamPastMatch.homeTeamTotalYards
            homeTeamTotalPoints         += homeTeamPastMatch.homeTeamPoints
            homeTeamTotalYardsAllowed   += homeTeamPastMatch.homeTeamYardsAllowed
            homeTeamTotalPointsAllowed  += homeTeamPastMatch.homeTeamPointsAllowed
            
        else:
            homeTeamTotalOffenseYards   += homeTeamPastMatch.awayTeamTotalYards
            homeTeamTotalPoints         += homeTeamPastMatch.awayTeamPoints
            homeTeamTotalYardsAllowed   += homeTeamPastMatch.awayTeamYardsAllowed
            homeTeamTotalPointsAllowed  += homeTeamPastMatch.awayTeamPointsAllowed

    if homeTeamTotalPoints == 0 or homeTeamTotalPointsAllowed == 0:
        homeTeamPrevSeasonGames = nflMatch.objects.filter(homeTeamEspnId = homeTeamEspnId, weekOfSeason__lt = 19, weekOfSeason__gte = 15, yearOfSeason = gameData.yearOfSeason - 1, completed = True) | nflMatch.objects.filter(awayTeamEspnId = homeTeamEspnId, weekOfSeason__lt = 19, weekOfSeason__gte = 15, yearOfSeason = gameData.yearOfSeason - 1, completed = True)

        homeTeamPastGamesGathered = list(homeTeamPastGames)
        homeTeamPastGames = []
        for game in homeTeamPastGamesGathered:
            homeTeamPastGames.append(game)
        
        for prevSeasonGame in homeTeamPrevSeasonGames:
            homeTeamPastGames.append(prevSeasonGame)

        homeTeamGamesPlayed = len(homeTeamPastGames)

        for homeTeamPastMatch in homeTeamPastGames:
            if int(homeTeamEspnId) == int(homeTeamPastMatch.homeTeamEspnId):
                homeTeamTotalOffenseYards   += homeTeamPastMatch.homeTeamTotalYards
                homeTeamTotalPoints         += homeTeamPastMatch.homeTeamPoints
                homeTeamTotalYardsAllowed   += homeTeamPastMatch.homeTeamYardsAllowed
                homeTeamTotalPointsAllowed  += homeTeamPastMatch.homeTeamPointsAllowed
                
            else:
                homeTeamTotalOffenseYards   += homeTeamPastMatch.awayTeamTotalYards
                homeTeamTotalPoints         += homeTeamPastMatch.awayTeamPoints
                homeTeamTotalYardsAllowed   += homeTeamPastMatch.awayTeamYardsAllowed
                homeTeamTotalPointsAllowed  += homeTeamPastMatch.awayTeamPointsAllowed



    awayTeamTotalOffenseYards = 0
    awayTeamTotalPoints = 0

    awayTeamTotalYardsAllowed = 0
    awayTeamTotalPointsAllowed = 0


    for awayTeamPastMatch in awayTeamPastGames:
        if int(awayTeamEspnId) == int(awayTeamPastMatch.homeTeamEspnId):
            awayTeamTotalOffenseYards   += awayTeamPastMatch.homeTeamTotalYards
            awayTeamTotalPoints         += awayTeamPastMatch.homeTeamPoints
            awayTeamTotalYardsAllowed   += awayTeamPastMatch.homeTeamYardsAllowed
            awayTeamTotalPointsAllowed  += awayTeamPastMatch.homeTeamPointsAllowed
 
        else:
            awayTeamTotalOffenseYards   += awayTeamPastMatch.awayTeamTotalYards
            awayTeamTotalPoints         += awayTeamPastMatch.awayTeamPoints
            awayTeamTotalYardsAllowed   += awayTeamPastMatch.awayTeamYardsAllowed
            awayTeamTotalPointsAllowed  += awayTeamPastMatch.awayTeamPointsAllowed

    if awayTeamTotalPoints == 0 or awayTeamTotalPointsAllowed == 0:
        awayTeamPrevSeasonGames = nflMatch.objects.filter(homeTeamEspnId = awayTeamEspnId, weekOfSeason__lt = 19, weekOfSeason__gte = 15,yearOfSeason = gameData.yearOfSeason - 1, completed = True) | nflMatch.objects.filter(awayTeamEspnId = awayTeamEspnId, weekOfSeason__lt = 19, weekOfSeason__gte = 15,yearOfSeason = gameData.yearOfSeason - 1, completed = True)
        
        awayTeamPastGamesGathered = list(awayTeamPastGames)
        awayTeamPastGames = []

        for game in awayTeamPastGamesGathered:
            awayTeamPastGames.append(game)
        
        for prevSeasonGame in awayTeamPrevSeasonGames:
            awayTeamPastGames.append(prevSeasonGame)

        awayTeamGamesPlayed = len(awayTeamPastGames)

        for awayTeamPastMatch in awayTeamPastGames:
            if int(awayTeamEspnId) == int(awayTeamPastMatch.homeTeamEspnId):
                awayTeamTotalOffenseYards   += awayTeamPastMatch.homeTeamTotalYards
                awayTeamTotalPoints         += awayTeamPastMatch.homeTeamPoints
                awayTeamTotalYardsAllowed   += awayTeamPastMatch.homeTeamYardsAllowed
                awayTeamTotalPointsAllowed  += awayTeamPastMatch.homeTeamPointsAllowed
    
            else:
                awayTeamTotalOffenseYards   += awayTeamPastMatch.awayTeamTotalYards
                awayTeamTotalPoints         += awayTeamPastMatch.awayTeamPoints
                awayTeamTotalYardsAllowed   += awayTeamPastMatch.awayTeamYardsAllowed
                awayTeamTotalPointsAllowed  += awayTeamPastMatch.awayTeamPointsAllowed

    homeTeamPastPerformances = teamMatchPerformance.objects.filter(yearOfSeason = gameData.yearOfSeason, weekOfSeason__lt = gameData.weekOfSeason, teamEspnId = homeTeamEspnId)
    awayTeamPastPerformances = teamMatchPerformance.objects.filter(yearOfSeason = gameData.yearOfSeason, weekOfSeason__lt = gameData.weekOfSeason, teamEspnId = awayTeamEspnId)

    homeTeamExplosiveRush = 0
    homeTeamExplosiveRecs = 0
    awayTeamExplosiveRush = 0
    awayTeamExplosiveRecs = 0

    homeTeamTurnOverDiff = 0
    awayTeamTurnOverDiff = 0

    for performance in homeTeamPastPerformances:
        homeTeamExplosiveRush += performance.rushingPlaysTenPlus
        homeTeamExplosiveRecs += performance.passPlaysTwentyFivePlus
        homeTeamTurnOverDiff += performance.totalTakeaways
        homeTeamTurnOverDiff -= performance.totalGiveaways
    
    for performance in awayTeamPastPerformances:
        awayTeamExplosiveRush += performance.rushingPlaysTenPlus
        awayTeamExplosiveRecs += performance.passPlaysTwentyFivePlus
        awayTeamTurnOverDiff += performance.totalTakeaways
        awayTeamTurnOverDiff -= performance.totalGiveaways

    homeTeamPastOpponentPerformances = teamMatchPerformance.objects.filter(yearOfSeason = gameData.yearOfSeason, weekOfSeason__lt = gameData.weekOfSeason, opponent = homeTeamObject)
    awayTeamPastOpponentPerformances = teamMatchPerformance.objects.filter(yearOfSeason = gameData.yearOfSeason, weekOfSeason__lt = gameData.weekOfSeason, opponent = awayTeamObject)

    homeTeamExplosiveRushAllowed = 0
    homeTeamExplosiveRecsAllowed = 0
    awayTeamExplosiveRushAllowed = 0
    awayTeamExplosiveRecsAllowed = 0

    for performance in homeTeamPastOpponentPerformances:
        homeTeamExplosiveRushAllowed += performance.rushingPlaysTenPlus
        homeTeamExplosiveRecsAllowed += performance.passPlaysTwentyFivePlus
       
    
    for performance in awayTeamPastOpponentPerformances:
        awayTeamExplosiveRushAllowed += performance.rushingPlaysTenPlus
        awayTeamExplosiveRecsAllowed += performance.passPlaysTwentyFivePlus
        

    try:
        team1TotalOffensiveYardsPerGame     = homeTeamTotalOffenseYards/homeTeamGamesPlayed
        team1TotalYardsPerPoint             = homeTeamTotalOffenseYards/homeTeamTotalPoints
        team1TotalDefensiveYardsPerGame     = homeTeamTotalYardsAllowed/homeTeamGamesPlayed
        team1TotalDefensiveYardsPerPoint    = homeTeamTotalYardsAllowed/homeTeamTotalPointsAllowed

        team2TotalOffensiveYardsPerGame     = awayTeamTotalOffenseYards/awayTeamGamesPlayed
        team2TotalYardsPerPoint             = awayTeamTotalOffenseYards/awayTeamTotalPoints
        team2TotalDefensiveYardsPerGame     = awayTeamTotalYardsAllowed/awayTeamGamesPlayed
        team2TotalDefensiveYardsPerPoint    = awayTeamTotalYardsAllowed/awayTeamTotalPointsAllowed

        modelResult = individualBettingModelResult(homeTeamName, team1TotalOffensiveYardsPerGame, team1TotalYardsPerPoint, team1TotalDefensiveYardsPerGame, team1TotalDefensiveYardsPerPoint, awayTeamName, team2TotalOffensiveYardsPerGame, team2TotalYardsPerPoint, team2TotalDefensiveYardsPerGame, team2TotalDefensiveYardsPerPoint)

        modelResult.homeTeamExplosiveRush = homeTeamExplosiveRush
        modelResult.homeTeamExplosiveRecs = homeTeamExplosiveRecs
        modelResult.awayTeamExplosiveRush = awayTeamExplosiveRush
        modelResult.awayTeamExplosiveRecs = awayTeamExplosiveRecs

        modelResult.homeTeamTurnoverDiff = homeTeamTurnOverDiff
        modelResult.awayTeamTurnoverDiff = awayTeamTurnOverDiff

        modelResult.homeTeamExplosiveRushAllowed = homeTeamExplosiveRushAllowed
        modelResult.homeTeamExplosiveRecsAllowed = homeTeamExplosiveRecsAllowed
        modelResult.awayTeamExplosiveRushAllowed = awayTeamExplosiveRushAllowed
        modelResult.awayTeamExplosiveRecsAllowed = awayTeamExplosiveRecsAllowed

        return modelResult
    except ZeroDivisionError as e:
        modelResult = individualBettingModelResult(homeTeamName, 0, 0, 0, 0, awayTeamName, 0, 0, 0, 0)
        modelResult.emptyModel = True
        return modelResult


def setBetRankingsV1(v1_modelResults):
    OffenseYardsPerGame = []
    OffenseYardsPerPoint = []
    #OffenseTotalPoints = []
    DefenseYardsPerGame = []
    DefenseYardsPerPoint = []
    #DefenseTotalPoints = []
    teams = []

    teamsPlayingInWeek = len(v1_modelResults)*2

    for ind_model_result in v1_modelResults:
        OffenseYardsPerGame.append([ind_model_result.team1Name, ind_model_result.team1TotalOffensiveYardsPerGame]) 
        OffenseYardsPerGame.append([ind_model_result.team2Name, ind_model_result.team2TotalOffensiveYardsPerGame])
        #OffenseYardsPerGame[ind_model_result.team1Name] = ind_model_result.team1TotalOffensiveYardsPerGame
        #OffenseYardsPerGame[ind_model_result.team2Name] = ind_model_result.team2TotalOffensiveYardsPerGame
        OffenseYardsPerPoint.append([ind_model_result.team1Name, ind_model_result.team1TotalYardsPerPoint])
        OffenseYardsPerPoint.append([ind_model_result.team2Name, ind_model_result.team2TotalYardsPerPoint])
        #OffenseTotalPoints.append({ind_model_result.team1Name: ind_model_result.team1TotalOffensiveYardsPerGame}, {ind_model_result.team2Name: ind_model_result.team2TotalOffensiveYardsPerGame})
        DefenseYardsPerGame.append([ind_model_result.team1Name, ind_model_result.team1TotalDefensiveYardsPerGame])
        DefenseYardsPerGame.append([ind_model_result.team2Name, ind_model_result.team2TotalDefensiveYardsPerGame])
        DefenseYardsPerPoint.append([ind_model_result.team1Name, ind_model_result.team1TotalDefensiveYardsPerPoint])
        DefenseYardsPerPoint.append([ind_model_result.team2Name, ind_model_result.team2TotalDefensiveYardsPerPoint])
        #DefenseTotalPoints.append({ind_model_result.team1Name: ind_model_result.team1TotalOffensiveYardsPerGame}, {ind_model_result.team2Name: ind_model_result.team2TotalOffensiveYardsPerGame})\
        teams.append(ind_model_result.team1Name)
        teams.append(ind_model_result.team2Name)


    OffenseYardsPerGame.sort(key = lambda x: x[1], reverse = True)
    OffenseYardsPerPoint.sort(key = lambda x: x[1])
    DefenseYardsPerGame.sort(key = lambda x: x[1])
    DefenseYardsPerPoint.sort(key = lambda x: x[1], reverse = True)

    for i in range(0,teamsPlayingInWeek):
        modelResultOYPG = list(filter(lambda x: x.team1Name == OffenseYardsPerGame[i][0] or x.team2Name == OffenseYardsPerGame[i][0], v1_modelResults))[0]
        if modelResultOYPG.team1Name == OffenseYardsPerGame[i][0]:
            modelResultOYPG.t1_OffenseYardsPerGameRank = i+1
        elif modelResultOYPG.team2Name == OffenseYardsPerGame[i][0]:
            modelResultOYPG.t2_OffenseYardsPerGameRank = i+1
        
        modelResultOYPP = list(filter(lambda x: x.team1Name == OffenseYardsPerPoint[i][0] or x.team2Name == OffenseYardsPerPoint[i][0], v1_modelResults))[0]
        if modelResultOYPP.team1Name == OffenseYardsPerPoint[i][0]:
            modelResultOYPP.t1_OffenseYardsPerPointRank = i+1
        elif modelResultOYPP.team2Name == OffenseYardsPerPoint[i][0]:
            modelResultOYPP.t2_OffenseYardsPerPointRank = i+1
        
        modelResultDYPG = list(filter(lambda x: x.team1Name == DefenseYardsPerGame[i][0] or x.team2Name == DefenseYardsPerGame[i][0], v1_modelResults))[0]
        if modelResultDYPG.team1Name == DefenseYardsPerGame[i][0]:
            modelResultDYPG.t1_DefenseYardsPerGameRank = i+1
        elif modelResultDYPG.team2Name == DefenseYardsPerGame[i][0]:
            modelResultDYPG.t2_DefenseYardsPerGameRank = i+1

        modelResultDYPP = list(filter(lambda x: x.team1Name == DefenseYardsPerPoint[i][0] or x.team2Name == DefenseYardsPerPoint[i][0], v1_modelResults))[0]
        if modelResultDYPP.team1Name == DefenseYardsPerPoint[i][0]:
            modelResultDYPP.t1_DefenseYardsPerPointRank = i+1
        elif modelResultDYPP.team2Name == DefenseYardsPerPoint[i][0]:
            modelResultDYPP.t2_DefenseYardsPerPointRank = i+1

    for mr in v1_modelResults:
        mr.betRankScore = abs((mr.t1_OffenseYardsPerGameRank + mr.t1_OffenseYardsPerPointRank)-(mr.t2_DefenseYardsPerGameRank + mr.t2_DefenseYardsPerPointRank))+abs((mr.t2_OffenseYardsPerGameRank + mr.t2_OffenseYardsPerPointRank)-(mr.t1_DefenseYardsPerGameRank + mr.t1_DefenseYardsPerPointRank))

    v1_modelResults.sort(key = lambda x: x.betRankScore, reverse = True)

    for mr in v1_modelResults:
        # print()
        # print(mr.team1Name + " vs. " + mr.team2Name)
        # print(mr.team1Name + " Offense YPG Rank: " + str(mr.t1_OffenseYardsPerGameRank))
        # print(mr.team1Name + " Offense YPP Rank: " + str(mr.t1_OffenseYardsPerPointRank))
        # print(mr.team1Name + " Defense YPG Rank: " + str(mr.t1_DefenseYardsPerGameRank))
        # print(mr.team1Name + " Defense YPP Rank: " + str(mr.t1_DefenseYardsPerPointRank))
        # print(mr.team2Name + " Offense YPG Rank: " + str(mr.t2_OffenseYardsPerGameRank))
        # print(mr.team2Name + " Offense YPP Rank: " + str(mr.t2_OffenseYardsPerPointRank))
        # print(mr.team2Name + " Defense YPG Rank: " + str(mr.t2_DefenseYardsPerGameRank))
        # print(mr.team2Name + " Defense YPP Rank: " + str(mr.t2_DefenseYardsPerPointRank))
        # print("   " + mr.team1Name + " Offense Combined Rank: " + str(mr.t1_OffenseYardsPerGameRank + mr.t1_OffenseYardsPerPointRank))
        # print("   " + mr.team2Name + " Defense Combined Rank: " + str(mr.t2_DefenseYardsPerGameRank + mr.t2_DefenseYardsPerPointRank))
        # print()
        # print("   " + mr.team2Name + " Offense Combined Rank: " + str(mr.t2_OffenseYardsPerGameRank + mr.t2_OffenseYardsPerPointRank))
        # print("   " + mr.team1Name + " Defense Combined Rank: " + str(mr.t1_DefenseYardsPerGameRank + mr.t1_DefenseYardsPerPointRank))
        # print("Model Bet Rank Score = " + str(mr.betRankScore))
        # print()

        homeTeamRankDetails = [mr.team1Name, mr.t1_OffenseYardsPerGameRank, mr.t1_OffenseYardsPerPointRank, mr.t1_DefenseYardsPerGameRank, mr.t1_DefenseYardsPerPointRank]
        awayTeamRankDetails = [mr.team2Name, mr.t2_OffenseYardsPerGameRank, mr.t2_OffenseYardsPerPointRank, mr.t2_DefenseYardsPerGameRank, mr.t2_DefenseYardsPerPointRank]
        mr.matchModelDetails = matchModelDetails(homeTeamRankDetails, awayTeamRankDetails)


    return v1_modelResults

class individualV2ModelResult:
    team1Name   =""
    team2Name   =""
    
    team1TotalOffensiveYardsPerGame     = 0.0
    team1TotalYardsPerPoint             = 0.0
    team1TotalDefensiveYardPerGame      = 0.0
    team1TotalDefensiveYardsPerPoint    = 0.0

    team1ExpectedYardsPerGame = 0.0
    team1ExpectedYardsPerPoint = 0.0
    team1CalculatedPoints = 0.0
    team1ActualYards = 0.0
    team1ActualPoints = 0.0

    avg_t1_OffenseDrives = 0.0
    avg_t1_DrivesRedZone = 0.0
    avg_t1_RedZoneConv = 0.0
    avg_t1_OpponentDrives = 0.0
    avg_t1_OpponentDrivesRedZone = 0.0
    avg_t1_OpponentRedZoneConv = 0.0

    expected_t1_OffenseDrives = 0.0
    expected_t1_DrivesRedZone = 0.0
    expected_t1_RedZoneConv = 0.0

    actual_t1_OffenseDrives = 0.0
    actual_t1_DrivesRedZone = 0.0
    actual_t1_RedZoneConv = 0.0
    

    team2TotalOffensiveYardsPerGame     = 0.0
    team2TotalYardsPerPoint             = 0.0
    team2TotalDefensiveYardPerGame      = 0.0
    team2TotalDefensiveYardsPerPoint    = 0.0

    team2ExpectedYardsPerGame = 0.0
    team2ExpectedYardsPerPoint = 0.0
    team2CalculatedPoints = 0.0   
    team2ActualYards = 0.0 
    team2ActualPoints = 0.0

    avg_t2_OffenseDrives = 0.0
    avg_t2_DrivesRedZone = 0.0
    avg_t2_RedZoneConv = 0.0
    avg_t2_OpponentDrives = 0.0
    avg_t2_OpponentDrivesRedZone = 0.0
    avg_t2_OpponentRedZoneConv = 0.0

    expected_t2_OffenseDrives = 0.0
    expected_t2_DrivesRedZone = 0.0
    expected_t2_RedZoneConv = 0.0

    actual_t2_OffenseDrives = 0.0
    actual_t2_DrivesRedZone = 0.0
    actual_t2_RedZoneConv = 0.0

    expected_points_from_drives_t1 = 0.0
    expected_points_from_drives_t2 = 0.0
   

    calculatedSpread = 0.0
    bookProvidedSpread = 0.0
    actualSpread = 0.0

    calculatedTotal = 0.0
    bookProvidedTotal = 0.0
    actualTotal = 0.0

    gameCompleted = False

    overUnderBet = ""
    overUnderBetIsCorrect = "None"

    lineBet = ""
    lineBetIsCorrect = "None"

    t1_OffenseYardsPerGameRank = 0
    t1_OffenseYardsPerPointRank = 0
    t1_OffenseTotalPointsRank = 0
    t1_DefenseYardsRank = 0
    t1_DefenseYardsPerPointRank = 0
    t1_DefenseTotalPointsRank = 0

    t2_OffenseYardsPerGameRank = 0
    t2_OffenseYardsPerPointRank = 0
    t2_OffenseTotalPointsRank = 0
    t2_DefenseYardsRank = 0
    t2_DefenseYardsPerPointRank = 0
    t2_DefenseTotalPointsRank = 0

    betRankScore = 0

    previousWeekNotFinished = False

    matchModelDetails = None

    homeTeamInjuries = []
    awayTeamInjuries = []

    def __init__(self, t1name, t1oypg, t1ypp, t1dypg, t1dypp, t2name, t2oypg, t2ypp, t2dypg, t2dypp):
        
        self.team1Name = t1name
        self.team1TotalOffensiveYardsPerGame    = round(t1oypg, 2)
        self.team1TotalYardsPerPoint            = round(t1ypp, 2)
        self.team1TotalDefensiveYardsPerGame    = round(t1dypg, 2)
        self.team1TotalDefensiveYardsPerPoint   = round(t1dypp, 2)

        self.team2Name = t2name
        self.team2TotalOffensiveYardsPerGame    = round(t2oypg, 2)
        self.team2TotalYardsPerPoint            = round(t2ypp, 2)
        self.team2TotalDefensiveYardsPerGame    = round(t2dypg, 2)
        self.team2TotalDefensiveYardsPerPoint   = round(t2dypp, 2)

        self.team1ExpectedYardsPerGame  = round(((self.team1TotalOffensiveYardsPerGame + self.team2TotalDefensiveYardsPerGame)/2), 2)
        self.team1ExpectedYardsPerPoint = round(((self.team1TotalYardsPerPoint + self.team2TotalDefensiveYardsPerPoint)/2), 2)

        self.team2ExpectedYardsPerGame  = round((self.team2TotalOffensiveYardsPerGame + self.team1TotalDefensiveYardsPerGame)/2, 2)
        self.team2ExpectedYardsPerPoint = round((self.team2TotalYardsPerPoint + self.team1TotalDefensiveYardsPerPoint)/2, 2)

        self.team1CalculatedPoints = round(self.team1ExpectedYardsPerGame/self.team1ExpectedYardsPerPoint, 0)
        self.team2CalculatedPoints = round(self.team2ExpectedYardsPerGame/self.team2ExpectedYardsPerPoint, 0)

        self.calculatedSpread = self.team2CalculatedPoints - self.team1CalculatedPoints
        self.calculatedTotal = self.team1CalculatedPoints + self.team2CalculatedPoints

    def calculateExpectedResult(self):
        self.expected_t1_OffenseDrives = round((self.avg_t1_OffenseDrives + self.avg_t2_OpponentDrives)/2, 2)
        self.expected_t1_DrivesRedZone = round((self.avg_t1_DrivesRedZone + self.avg_t2_OpponentDrivesRedZone)/2, 2)
        self.expected_t1_RedZoneConv = round((self.avg_t1_RedZoneConv + self.avg_t2_OpponentRedZoneConv)/2, 2)

        self.expected_t2_OffenseDrives = round((self.avg_t2_OffenseDrives + self.avg_t1_OpponentDrives)/2, 2)
        self.expected_t2_DrivesRedZone = round((self.avg_t2_DrivesRedZone + self.avg_t1_OpponentDrivesRedZone)/2, 2)
        self.expected_t2_RedZoneConv = round((self.avg_t2_RedZoneConv + self.avg_t1_OpponentRedZoneConv)/2, 2)

        self.expected_points_from_drives_t1 = round((self.expected_t1_DrivesRedZone-self.expected_t1_RedZoneConv)*3 + self.expected_t1_RedZoneConv*7, 0)
        self.expected_points_from_drives_t2 = round((self.expected_t2_DrivesRedZone-self.expected_t2_RedZoneConv)*3 + self.expected_t2_RedZoneConv*7, 0)

        self.calculatedSpread = self.expected_points_from_drives_t2 - self.expected_points_from_drives_t1
        self.calculatedTotal = self.expected_points_from_drives_t1 + self.expected_points_from_drives_t2

def generateBettingModelV2(gameData, seasonWeek, seasonYear):
    
    homeTeamEspnId = gameData['competitions'][0]['competitors'][0]['id']                    
    homeTeamObject = nflTeam.objects.get(espnId = homeTeamEspnId)
    homeTeamPastGames = nflMatch.objects.filter(homeTeamEspnId = homeTeamEspnId, weekOfSeason__lt = seasonWeek, yearOfSeason = seasonYear, completed = True) | nflMatch.objects.filter(awayTeamEspnId = homeTeamEspnId, weekOfSeason__lt = seasonWeek, yearOfSeason = seasonYear, completed = True)
    
    homeTeamGamesPlayed = homeTeamPastGames.count()

    awayTeamEspnId = gameData['competitions'][0]['competitors'][1]['id']
    awayTeamObject = nflTeam.objects.get(espnId = awayTeamEspnId)
    awayTeamPastGames = nflMatch.objects.filter(homeTeamEspnId = awayTeamEspnId, weekOfSeason__lt = seasonWeek, yearOfSeason = seasonYear, completed = True) | nflMatch.objects.filter(awayTeamEspnId = awayTeamEspnId, weekOfSeason__lt = seasonWeek, yearOfSeason = seasonYear, completed = True)
    
    awayTeamGamesPlayed = awayTeamPastGames.count()

    if(homeTeamGamesPlayed == 0):
        homeTeamPastGames = nflMatch.objects.filter(homeTeamEspnId = homeTeamEspnId, weekOfSeason__gte = 13, yearOfSeason = seasonYear - 1, completed = True) | nflMatch.objects.filter(awayTeamEspnId = homeTeamEspnId, weekOfSeason__gte = 13, yearOfSeason = seasonYear - 1, completed = True)

        homeTeamGamesPlayed = homeTeamPastGames.count()

        awayTeamPastGames = nflMatch.objects.filter(homeTeamEspnId = awayTeamEspnId, weekOfSeason__lt = 19, yearOfSeason = seasonYear - 1, completed = True) | nflMatch.objects.filter(awayTeamEspnId = awayTeamEspnId, weekOfSeason__lt = 19, yearOfSeason = seasonYear - 1, completed = True)

        awayTeamGamesPlayed = awayTeamPastGames.count()

    homeTeamLastWeeksGame = homeTeamPastGames.filter(weekOfSeason = gameData.weekOfSeason - 1, yearOfSeason = gameData.yearOfSeason)
    awayTeamLastWeeksGame = awayTeamPastGames.filter(weekOfSeason = gameData.weekOfSeason - 1, yearOfSeason = gameData.yearOfSeason)

    if gameData.weekOfSeason != 1 and (len(homeTeamLastWeeksGame) == 0 or len(awayTeamLastWeeksGame) == 0):
        modelResult = individualBettingModelResult(homeTeamName, 0, 0, 0, 0, awayTeamName, 0, 0, 0, 0)
        modelResult.previousWeekNotFinished = True
        return modelResult


    homeTeamTotalOffenseYards = 0
    homeTeamTotalPoints = 0

    homeTeamTotalYardsAllowed = 0
    homeTeamTotalPointsAllowed = 0

    homeTeamOffensiveDriveCountArray = []
    homeTeamDriveRedZone = []
    homeTeamRedZoneConv = []
    homeTeamOpponentDriveCountArray = []
    homeTeamOpponentDriveRedZone = []
    homeTeamOpponentRedZoneConv = []

    homeTeamName = homeTeamObject.abbreviation
    
    for homeTeamPastMatch in homeTeamPastGames:
        if int(homeTeamEspnId) == int(homeTeamPastMatch.homeTeamEspnId):
            homeTeamTotalOffenseYards   += homeTeamPastMatch.homeTeamTotalYards
            homeTeamTotalPoints         += homeTeamPastMatch.homeTeamPoints
            homeTeamTotalYardsAllowed   += homeTeamPastMatch.homeTeamYardsAllowed
            homeTeamTotalPointsAllowed  += homeTeamPastMatch.homeTeamPointsAllowed
            
        else:
            homeTeamTotalOffenseYards   += homeTeamPastMatch.awayTeamTotalYards
            homeTeamTotalPoints         += homeTeamPastMatch.awayTeamPoints
            homeTeamTotalYardsAllowed   += homeTeamPastMatch.awayTeamYardsAllowed
            homeTeamTotalPointsAllowed  += homeTeamPastMatch.awayTeamPointsAllowed

        ht_offensiveDrivesInGame = driveOfPlay.objects.filter(nflMatch = homeTeamPastMatch, teamOnOffense = homeTeamObject)
        homeTeamOffensiveDriveCountArray.append(len(ht_offensiveDrivesInGame))

        ht_redZoneDrives = ht_offensiveDrivesInGame.filter(reachedRedZone = True)
        homeTeamDriveRedZone.append(len(ht_redZoneDrives))

        ht_redZoneDrivesConverted = ht_redZoneDrives.filter(driveResult = 1)
        homeTeamRedZoneConv.append(len(ht_redZoneDrivesConverted))

        ht_opponentDrivesInGame = driveOfPlay.objects.filter(nflMatch = homeTeamPastMatch).exclude(teamOnOffense = homeTeamObject)
        homeTeamOpponentDriveCountArray.append(len(ht_opponentDrivesInGame))

        ht_opponentRedZoneDrives = ht_opponentDrivesInGame.filter(reachedRedZone = True)
        homeTeamOpponentDriveRedZone.append(len(ht_opponentRedZoneDrives))

        ht_opponentRedZoneDrivesConverted = ht_opponentRedZoneDrives.filter(driveResult = 1)
        homeTeamOpponentRedZoneConv.append(len(ht_opponentRedZoneDrivesConverted))

    if homeTeamTotalPoints == 0 or homeTeamTotalPointsAllowed == 0:
        homeTeamPrevSeasonGames = nflMatch.objects.filter(homeTeamEspnId = homeTeamEspnId, weekOfSeason__lt = 19, weekOfSeason__gte = 15, yearOfSeason = gameData.yearOfSeason - 1, completed = True) | nflMatch.objects.filter(awayTeamEspnId = homeTeamEspnId, weekOfSeason__lt = 19, weekOfSeason__gte = 15, yearOfSeason = gameData.yearOfSeason - 1, completed = True)

        homeTeamPastGamesGathered = list(homeTeamPastGames)
        homeTeamPastGames = []
        for game in homeTeamPastGamesGathered:
            homeTeamPastGames.append(game)
        
        for prevSeasonGame in homeTeamPrevSeasonGames:
            homeTeamPastGames.append(prevSeasonGame)

        homeTeamGamesPlayed = len(homeTeamPastGames)

        for homeTeamPastMatch in homeTeamPastGames:
            if int(homeTeamEspnId) == int(homeTeamPastMatch.homeTeamEspnId):
                homeTeamTotalOffenseYards   += homeTeamPastMatch.homeTeamTotalYards
                homeTeamTotalPoints         += homeTeamPastMatch.homeTeamPoints
                homeTeamTotalYardsAllowed   += homeTeamPastMatch.homeTeamYardsAllowed
                homeTeamTotalPointsAllowed  += homeTeamPastMatch.homeTeamPointsAllowed
                
            else:
                homeTeamTotalOffenseYards   += homeTeamPastMatch.awayTeamTotalYards
                homeTeamTotalPoints         += homeTeamPastMatch.awayTeamPoints
                homeTeamTotalYardsAllowed   += homeTeamPastMatch.awayTeamYardsAllowed
                homeTeamTotalPointsAllowed  += homeTeamPastMatch.awayTeamPointsAllowed

            ht_offensiveDrivesInGame = driveOfPlay.objects.filter(nflMatch = homeTeamPastMatch, teamOnOffense = homeTeamObject)
            homeTeamOffensiveDriveCountArray.append(len(ht_offensiveDrivesInGame))

            ht_redZoneDrives = ht_offensiveDrivesInGame.filter(reachedRedZone = True)
            homeTeamDriveRedZone.append(len(ht_redZoneDrives))

            ht_redZoneDrivesConverted = ht_redZoneDrives.filter(driveResult = 1)
            homeTeamRedZoneConv.append(len(ht_redZoneDrivesConverted))

            ht_opponentDrivesInGame = driveOfPlay.objects.filter(nflMatch = homeTeamPastMatch).exclude(teamOnOffense = homeTeamObject)
            homeTeamOpponentDriveCountArray.append(len(ht_opponentDrivesInGame))

            ht_opponentRedZoneDrives = ht_opponentDrivesInGame.filter(reachedRedZone = True)
            homeTeamOpponentDriveRedZone.append(len(ht_opponentRedZoneDrives))

            ht_opponentRedZoneDrivesConverted = ht_opponentRedZoneDrives.filter(driveResult = 1)
            homeTeamOpponentRedZoneConv.append(len(ht_opponentRedZoneDrivesConverted))

    awayTeamTotalOffenseYards = 0
    awayTeamTotalPoints = 0

    awayTeamTotalYardsAllowed = 0
    awayTeamTotalPointsAllowed = 0
    awayTeamName = awayTeamObject.abbreviation
    
    awayTeamOffensiveDriveCountArray = []
    awayTeamDriveRedZone = []
    awayTeamRedZoneConv = []
    awayTeamOpponentDriveCountArray = []
    awayTeamOpponentDriveRedZone = []
    awayTeamOpponentRedZoneConv = []

    for awayTeamPastMatch in awayTeamPastGames:
        if int(awayTeamEspnId) == int(awayTeamPastMatch.homeTeamEspnId):
            awayTeamTotalOffenseYards   += awayTeamPastMatch.homeTeamTotalYards
            awayTeamTotalPoints         += awayTeamPastMatch.homeTeamPoints
            awayTeamTotalYardsAllowed   += awayTeamPastMatch.homeTeamYardsAllowed
            awayTeamTotalPointsAllowed  += awayTeamPastMatch.homeTeamPointsAllowed
 
        else:
            awayTeamTotalOffenseYards   += awayTeamPastMatch.awayTeamTotalYards
            awayTeamTotalPoints         += awayTeamPastMatch.awayTeamPoints
            awayTeamTotalYardsAllowed   += awayTeamPastMatch.awayTeamYardsAllowed
            awayTeamTotalPointsAllowed  += awayTeamPastMatch.awayTeamPointsAllowed
        
        at_offensiveDrivesInGame = driveOfPlay.objects.filter(nflMatch = awayTeamPastMatch, teamOnOffense = awayTeamObject)
        awayTeamOffensiveDriveCountArray.append(len(at_offensiveDrivesInGame))

        at_redZoneDrives = at_offensiveDrivesInGame.filter(reachedRedZone = True)
        awayTeamDriveRedZone.append(len(at_redZoneDrives))

        at_redZoneDrivesConverted = at_redZoneDrives.filter(driveResult = 1)
        awayTeamRedZoneConv.append(len(at_redZoneDrivesConverted))


        at_opponentDrivesInGame = driveOfPlay.objects.filter(nflMatch = awayTeamPastMatch).exclude(teamOnOffense = awayTeamObject)
        awayTeamOpponentDriveCountArray.append(len(at_opponentDrivesInGame))

        at_opponentRedZoneDrives = at_opponentDrivesInGame.filter(reachedRedZone = True)
        awayTeamOpponentDriveRedZone.append(len(at_opponentRedZoneDrives))

        at_opponentRedZoneDrivesConverted = at_opponentRedZoneDrives.filter(driveResult = 1)
        awayTeamOpponentRedZoneConv.append(len(at_opponentRedZoneDrivesConverted))

    if awayTeamTotalPoints == 0 or awayTeamTotalPointsAllowed == 0:
        awayTeamPrevSeasonGames = nflMatch.objects.filter(homeTeamEspnId = awayTeamEspnId, weekOfSeason__lt = 19, weekOfSeason__gte = 15,yearOfSeason = gameData.yearOfSeason - 1, completed = True) | nflMatch.objects.filter(awayTeamEspnId = awayTeamEspnId, weekOfSeason__lt = 19, weekOfSeason__gte = 15,yearOfSeason = gameData.yearOfSeason - 1, completed = True)
        
        awayTeamPastGamesGathered = list(awayTeamPastGames)
        awayTeamPastGames = []

        for game in awayTeamPastGamesGathered:
            awayTeamPastGames.append(game)
        
        for prevSeasonGame in awayTeamPrevSeasonGames:
            awayTeamPastGames.append(prevSeasonGame)

        awayTeamGamesPlayed = len(awayTeamPastGames)

        for awayTeamPastMatch in awayTeamPastGames:
            if int(awayTeamEspnId) == int(awayTeamPastMatch.homeTeamEspnId):
                awayTeamTotalOffenseYards   += awayTeamPastMatch.homeTeamTotalYards
                awayTeamTotalPoints         += awayTeamPastMatch.homeTeamPoints
                awayTeamTotalYardsAllowed   += awayTeamPastMatch.homeTeamYardsAllowed
                awayTeamTotalPointsAllowed  += awayTeamPastMatch.homeTeamPointsAllowed
    
            else:
                awayTeamTotalOffenseYards   += awayTeamPastMatch.awayTeamTotalYards
                awayTeamTotalPoints         += awayTeamPastMatch.awayTeamPoints
                awayTeamTotalYardsAllowed   += awayTeamPastMatch.awayTeamYardsAllowed
                awayTeamTotalPointsAllowed  += awayTeamPastMatch.awayTeamPointsAllowed
            
            at_offensiveDrivesInGame = driveOfPlay.objects.filter(nflMatch = awayTeamPastMatch, teamOnOffense = awayTeamObject)
            awayTeamOffensiveDriveCountArray.append(len(at_offensiveDrivesInGame))

            at_redZoneDrives = at_offensiveDrivesInGame.filter(reachedRedZone = True)
            awayTeamDriveRedZone.append(len(at_redZoneDrives))

            at_redZoneDrivesConverted = at_redZoneDrives.filter(driveResult = 1)
            awayTeamRedZoneConv.append(len(at_redZoneDrivesConverted))


            at_opponentDrivesInGame = driveOfPlay.objects.filter(nflMatch = awayTeamPastMatch).exclude(teamOnOffense = awayTeamObject)
            awayTeamOpponentDriveCountArray.append(len(at_opponentDrivesInGame))

            at_opponentRedZoneDrives = at_opponentDrivesInGame.filter(reachedRedZone = True)
            awayTeamOpponentDriveRedZone.append(len(at_opponentRedZoneDrives))

            at_opponentRedZoneDrivesConverted = at_opponentRedZoneDrives.filter(driveResult = 1)
            awayTeamOpponentRedZoneConv.append(len(at_opponentRedZoneDrivesConverted))
    # try:
    avg_ht_OffenseDrives = round(sum(homeTeamOffensiveDriveCountArray)/len(homeTeamOffensiveDriveCountArray), 2)
    avg_ht_DrivesRedZone = round(sum(homeTeamDriveRedZone)/len(homeTeamDriveRedZone), 2)
    avg_ht_RedZoneConv = round(sum(homeTeamRedZoneConv)/len(homeTeamRedZoneConv), 2)
    avg_ht_OpponentDrives = round(sum(homeTeamOpponentDriveCountArray)/len(homeTeamOpponentDriveCountArray), 2)
    avg_ht_OpponentDrivesRedZone = round(sum(homeTeamOpponentDriveRedZone)/len(homeTeamOpponentDriveRedZone), 2)
    avg_ht_OpponentRedZoneConv = round(sum(homeTeamOpponentRedZoneConv)/len(homeTeamOpponentRedZoneConv), 2)


    team1TotalOffensiveYardsPerGame     = homeTeamTotalOffenseYards/homeTeamGamesPlayed
    team1TotalYardsPerPoint             = homeTeamTotalOffenseYards/homeTeamTotalPoints
    team1TotalDefensiveYardsPerGame     = homeTeamTotalYardsAllowed/homeTeamGamesPlayed
    team1TotalDefensiveYardsPerPoint    = homeTeamTotalYardsAllowed/homeTeamTotalPointsAllowed


    avg_at_OffenseDrives = round(sum(awayTeamOffensiveDriveCountArray)/len(awayTeamOffensiveDriveCountArray), 2)
    avg_at_DrivesRedZone = round(sum(awayTeamDriveRedZone)/len(awayTeamDriveRedZone), 2)
    avg_at_RedZoneConv = round(sum(awayTeamRedZoneConv)/len(awayTeamRedZoneConv), 2)
    avg_at_OpponentDrives = round(sum(awayTeamOpponentDriveCountArray)/len(awayTeamOpponentDriveCountArray), 2)
    avg_at_OpponentDrivesRedZone = round(sum(awayTeamOpponentDriveRedZone)/len(awayTeamOpponentDriveRedZone), 2)
    avg_at_OpponentRedZoneConv = round(sum(awayTeamOpponentRedZoneConv)/len(awayTeamOpponentRedZoneConv), 2)
    
    team2TotalOffensiveYardsPerGame     = awayTeamTotalOffenseYards/awayTeamGamesPlayed
    team2TotalYardsPerPoint             = awayTeamTotalOffenseYards/awayTeamTotalPoints
    team2TotalDefensiveYardsPerGame     = awayTeamTotalYardsAllowed/awayTeamGamesPlayed
    team2TotalDefensiveYardsPerPoint    = awayTeamTotalYardsAllowed/awayTeamTotalPointsAllowed
    
    # except ZeroDivisionError as e:
    #     modelResult = individualBettingModelResult(homeTeamName, 0, 0, 0, 0, awayTeamName, 0, 0, 0, 0)
    #     modelResult.emptyModel = True
    #     return modelResult
    
   

    modelResult = individualV2ModelResult(homeTeamName, team1TotalOffensiveYardsPerGame, team1TotalYardsPerPoint, team1TotalDefensiveYardsPerGame, team1TotalDefensiveYardsPerPoint, awayTeamName, team2TotalOffensiveYardsPerGame, team2TotalYardsPerPoint, team2TotalDefensiveYardsPerGame, team2TotalDefensiveYardsPerPoint)

    modelResult.avg_t1_OffenseDrives = avg_ht_OffenseDrives
    modelResult.avg_t1_DrivesRedZone = avg_ht_DrivesRedZone
    modelResult.avg_t1_RedZoneConv = avg_ht_RedZoneConv
    modelResult.avg_t1_OpponentDrives = avg_ht_OpponentDrives
    modelResult.avg_t1_OpponentDrivesRedZone = avg_ht_OpponentDrivesRedZone
    modelResult.avg_t1_OpponentRedZoneConv = avg_ht_OpponentRedZoneConv

    modelResult.avg_t2_OffenseDrives = avg_at_OffenseDrives
    modelResult.avg_t2_DrivesRedZone = avg_at_DrivesRedZone
    modelResult.avg_t2_RedZoneConv = avg_at_RedZoneConv
    modelResult.avg_t2_OpponentDrives = avg_at_OpponentDrives
    modelResult.avg_t2_OpponentDrivesRedZone = avg_at_OpponentDrivesRedZone
    modelResult.avg_t2_OpponentRedZoneConv = avg_at_OpponentRedZoneConv

    

    modelResult.calculateExpectedResult()

    return modelResult

def generateBettingModelHistV2(gameData, week1 = False):
    
    homeTeamEspnId = gameData.homeTeamEspnId
    homeTeamObject = nflTeam.objects.get(espnId = homeTeamEspnId)
    homeTeamName = homeTeamObject.abbreviation
    homeTeamPastGames = None
    
    awayTeamEspnId = gameData.awayTeamEspnId
    awayTeamObject = nflTeam.objects.get(espnId = awayTeamEspnId)
    awayTeamName = awayTeamObject.abbreviation
    awayTeamPastGames = None

    if week1:
        getSeasonYear = gameData.yearOfSeason - 1
        homeTeamPastGames = nflMatch.objects.filter(homeTeamEspnId = homeTeamEspnId, weekOfSeason__lt = 19, yearOfSeason = getSeasonYear, completed = True) | nflMatch.objects.filter(awayTeamEspnId = homeTeamEspnId, weekOfSeason__lt = 19, yearOfSeason = getSeasonYear, completed = True) 

        awayTeamPastGames = nflMatch.objects.filter(homeTeamEspnId = awayTeamEspnId, weekOfSeason__lt = 19, yearOfSeason = getSeasonYear, completed = True) | nflMatch.objects.filter(awayTeamEspnId = awayTeamEspnId, weekOfSeason__lt = 19, yearOfSeason = getSeasonYear, completed = True)
    else:
        homeTeamPastGames = nflMatch.objects.filter(homeTeamEspnId = homeTeamEspnId, weekOfSeason__lt = gameData.weekOfSeason, yearOfSeason = gameData.yearOfSeason, completed = True) | nflMatch.objects.filter(awayTeamEspnId = homeTeamEspnId, weekOfSeason__lt = gameData.weekOfSeason, yearOfSeason = gameData.yearOfSeason, completed = True)

        awayTeamPastGames = nflMatch.objects.filter(homeTeamEspnId = awayTeamEspnId, weekOfSeason__lt = gameData.weekOfSeason, yearOfSeason = gameData.yearOfSeason, completed = True) | nflMatch.objects.filter(awayTeamEspnId = awayTeamEspnId, weekOfSeason__lt = gameData.weekOfSeason, yearOfSeason = gameData.yearOfSeason, completed = True)
        
    homeTeamGamesPlayed = homeTeamPastGames.count()
    awayTeamGamesPlayed = awayTeamPastGames.count()
    
    homeTeamLastWeeksGame = homeTeamPastGames.filter(weekOfSeason = gameData.weekOfSeason - 1, yearOfSeason = gameData.yearOfSeason)
    awayTeamLastWeeksGame = awayTeamPastGames.filter(weekOfSeason = gameData.weekOfSeason - 1, yearOfSeason = gameData.yearOfSeason)

    if gameData.weekOfSeason != 1 and (len(homeTeamLastWeeksGame) == 0 or len(awayTeamLastWeeksGame) == 0):
        modelResult = individualBettingModelResult(homeTeamName, 0, 0, 0, 0, awayTeamName, 0, 0, 0, 0)
        modelResult.previousWeekNotFinished = True
        return modelResult
    

    homeTeamTotalOffenseYards = 0
    homeTeamTotalPoints = 0

    homeTeamTotalYardsAllowed = 0
    homeTeamTotalPointsAllowed = 0

    homeTeamOffensiveDriveCountArray = []
    homeTeamDriveRedZone = []
    homeTeamRedZoneConv = []
    homeTeamOpponentDriveCountArray = []
    homeTeamOpponentDriveRedZone = []
    homeTeamOpponentRedZoneConv = []

    
    
    for homeTeamPastMatch in homeTeamPastGames:
        if int(homeTeamEspnId) == int(homeTeamPastMatch.homeTeamEspnId):
            homeTeamTotalOffenseYards   += homeTeamPastMatch.homeTeamTotalYards
            homeTeamTotalPoints         += homeTeamPastMatch.homeTeamPoints
            homeTeamTotalYardsAllowed   += homeTeamPastMatch.homeTeamYardsAllowed
            homeTeamTotalPointsAllowed  += homeTeamPastMatch.homeTeamPointsAllowed
            
        else:
            homeTeamTotalOffenseYards   += homeTeamPastMatch.awayTeamTotalYards
            homeTeamTotalPoints         += homeTeamPastMatch.awayTeamPoints
            homeTeamTotalYardsAllowed   += homeTeamPastMatch.awayTeamYardsAllowed
            homeTeamTotalPointsAllowed  += homeTeamPastMatch.awayTeamPointsAllowed

        ht_offensiveDrivesInGame = driveOfPlay.objects.filter(nflMatch = homeTeamPastMatch, teamOnOffense = homeTeamObject)
        homeTeamOffensiveDriveCountArray.append(len(ht_offensiveDrivesInGame))

        ht_redZoneDrives = ht_offensiveDrivesInGame.filter(reachedRedZone = True)
        homeTeamDriveRedZone.append(len(ht_redZoneDrives))

        ht_redZoneDrivesConverted = ht_redZoneDrives.filter(driveResult = 1)
        homeTeamRedZoneConv.append(len(ht_redZoneDrivesConverted))

        ht_opponentDrivesInGame = driveOfPlay.objects.filter(nflMatch = homeTeamPastMatch).exclude(teamOnOffense = homeTeamObject)
        homeTeamOpponentDriveCountArray.append(len(ht_opponentDrivesInGame))

        ht_opponentRedZoneDrives = ht_opponentDrivesInGame.filter(reachedRedZone = True)
        homeTeamOpponentDriveRedZone.append(len(ht_opponentRedZoneDrives))

        ht_opponentRedZoneDrivesConverted = ht_opponentRedZoneDrives.filter(driveResult = 1)
        homeTeamOpponentRedZoneConv.append(len(ht_opponentRedZoneDrivesConverted))

    if homeTeamTotalPoints == 0 or homeTeamTotalPointsAllowed == 0:
        homeTeamPrevSeasonGames = nflMatch.objects.filter(homeTeamEspnId = homeTeamEspnId, weekOfSeason__lt = 19, weekOfSeason__gte = 15, yearOfSeason = gameData.yearOfSeason - 1, completed = True) | nflMatch.objects.filter(awayTeamEspnId = homeTeamEspnId, weekOfSeason__lt = 19, weekOfSeason__gte = 15, yearOfSeason = gameData.yearOfSeason - 1, completed = True)

        homeTeamPastGamesGathered = list(homeTeamPastGames)
        homeTeamPastGames = []
        for game in homeTeamPastGamesGathered:
            homeTeamPastGames.append(game)
        
        for prevSeasonGame in homeTeamPrevSeasonGames:
            homeTeamPastGames.append(prevSeasonGame)

        homeTeamGamesPlayed = len(homeTeamPastGames)

        for homeTeamPastMatch in homeTeamPastGames:
            if int(homeTeamEspnId) == int(homeTeamPastMatch.homeTeamEspnId):
                homeTeamTotalOffenseYards   += homeTeamPastMatch.homeTeamTotalYards
                homeTeamTotalPoints         += homeTeamPastMatch.homeTeamPoints
                homeTeamTotalYardsAllowed   += homeTeamPastMatch.homeTeamYardsAllowed
                homeTeamTotalPointsAllowed  += homeTeamPastMatch.homeTeamPointsAllowed
                
            else:
                homeTeamTotalOffenseYards   += homeTeamPastMatch.awayTeamTotalYards
                homeTeamTotalPoints         += homeTeamPastMatch.awayTeamPoints
                homeTeamTotalYardsAllowed   += homeTeamPastMatch.awayTeamYardsAllowed
                homeTeamTotalPointsAllowed  += homeTeamPastMatch.awayTeamPointsAllowed

            ht_offensiveDrivesInGame = driveOfPlay.objects.filter(nflMatch = homeTeamPastMatch, teamOnOffense = homeTeamObject)
            homeTeamOffensiveDriveCountArray.append(len(ht_offensiveDrivesInGame))

            ht_redZoneDrives = ht_offensiveDrivesInGame.filter(reachedRedZone = True)
            homeTeamDriveRedZone.append(len(ht_redZoneDrives))

            ht_redZoneDrivesConverted = ht_redZoneDrives.filter(driveResult = 1)
            homeTeamRedZoneConv.append(len(ht_redZoneDrivesConverted))

            ht_opponentDrivesInGame = driveOfPlay.objects.filter(nflMatch = homeTeamPastMatch).exclude(teamOnOffense = homeTeamObject)
            homeTeamOpponentDriveCountArray.append(len(ht_opponentDrivesInGame))

            ht_opponentRedZoneDrives = ht_opponentDrivesInGame.filter(reachedRedZone = True)
            homeTeamOpponentDriveRedZone.append(len(ht_opponentRedZoneDrives))

            ht_opponentRedZoneDrivesConverted = ht_opponentRedZoneDrives.filter(driveResult = 1)
            homeTeamOpponentRedZoneConv.append(len(ht_opponentRedZoneDrivesConverted))

        
    avg_ht_OffenseDrives = round(sum(homeTeamOffensiveDriveCountArray)/len(homeTeamOffensiveDriveCountArray), 2)
    avg_ht_DrivesRedZone = round(sum(homeTeamDriveRedZone)/len(homeTeamDriveRedZone), 2)
    avg_ht_RedZoneConv = round(sum(homeTeamRedZoneConv)/len(homeTeamRedZoneConv), 2)
    avg_ht_OpponentDrives = round(sum(homeTeamOpponentDriveCountArray)/len(homeTeamOpponentDriveCountArray), 2)
    avg_ht_OpponentDrivesRedZone = round(sum(homeTeamOpponentDriveRedZone)/len(homeTeamOpponentDriveRedZone), 2)
    avg_ht_OpponentRedZoneConv = round(sum(homeTeamOpponentRedZoneConv)/len(homeTeamOpponentRedZoneConv), 2)


    team1TotalOffensiveYardsPerGame     = homeTeamTotalOffenseYards/homeTeamGamesPlayed
    team1TotalYardsPerPoint             = homeTeamTotalOffenseYards/homeTeamTotalPoints
    team1TotalDefensiveYardsPerGame     = homeTeamTotalYardsAllowed/homeTeamGamesPlayed
    team1TotalDefensiveYardsPerPoint    = homeTeamTotalYardsAllowed/homeTeamTotalPointsAllowed

    



   

    awayTeamTotalOffenseYards = 0
    awayTeamTotalPoints = 0

    awayTeamTotalYardsAllowed = 0
    awayTeamTotalPointsAllowed = 0
    
    awayTeamOffensiveDriveCountArray = []
    awayTeamDriveRedZone = []
    awayTeamRedZoneConv = []
    awayTeamOpponentDriveCountArray = []
    awayTeamOpponentDriveRedZone = []
    awayTeamOpponentRedZoneConv = []

    for awayTeamPastMatch in awayTeamPastGames:
        if int(awayTeamEspnId) == int(awayTeamPastMatch.homeTeamEspnId):
            awayTeamTotalOffenseYards   += awayTeamPastMatch.homeTeamTotalYards
            awayTeamTotalPoints         += awayTeamPastMatch.homeTeamPoints
            awayTeamTotalYardsAllowed   += awayTeamPastMatch.homeTeamYardsAllowed
            awayTeamTotalPointsAllowed  += awayTeamPastMatch.homeTeamPointsAllowed
 
        else:
            awayTeamTotalOffenseYards   += awayTeamPastMatch.awayTeamTotalYards
            awayTeamTotalPoints         += awayTeamPastMatch.awayTeamPoints
            awayTeamTotalYardsAllowed   += awayTeamPastMatch.awayTeamYardsAllowed
            awayTeamTotalPointsAllowed  += awayTeamPastMatch.awayTeamPointsAllowed
        
        at_offensiveDrivesInGame = driveOfPlay.objects.filter(nflMatch = awayTeamPastMatch, teamOnOffense = awayTeamObject)
        awayTeamOffensiveDriveCountArray.append(len(at_offensiveDrivesInGame))

        at_redZoneDrives = at_offensiveDrivesInGame.filter(reachedRedZone = True)
        awayTeamDriveRedZone.append(len(at_redZoneDrives))

        at_redZoneDrivesConverted = at_redZoneDrives.filter(driveResult = 1)
        awayTeamRedZoneConv.append(len(at_redZoneDrivesConverted))


        at_opponentDrivesInGame = driveOfPlay.objects.filter(nflMatch = awayTeamPastMatch).exclude(teamOnOffense = awayTeamObject)
        awayTeamOpponentDriveCountArray.append(len(at_opponentDrivesInGame))

        at_opponentRedZoneDrives = at_opponentDrivesInGame.filter(reachedRedZone = True)
        awayTeamOpponentDriveRedZone.append(len(at_opponentRedZoneDrives))

        at_opponentRedZoneDrivesConverted = at_opponentRedZoneDrives.filter(driveResult = 1)
        awayTeamOpponentRedZoneConv.append(len(at_opponentRedZoneDrivesConverted))

    if awayTeamTotalPoints == 0 or awayTeamTotalPointsAllowed == 0:
        awayTeamPrevSeasonGames = nflMatch.objects.filter(homeTeamEspnId = awayTeamEspnId, weekOfSeason__lt = 19, weekOfSeason__gte = 15,yearOfSeason = gameData.yearOfSeason - 1, completed = True) | nflMatch.objects.filter(awayTeamEspnId = awayTeamEspnId, weekOfSeason__lt = 19, weekOfSeason__gte = 15,yearOfSeason = gameData.yearOfSeason - 1, completed = True)
        
        awayTeamPastGamesGathered = list(awayTeamPastGames)
        awayTeamPastGames = []

        for game in awayTeamPastGamesGathered:
            awayTeamPastGames.append(game)
        
        for prevSeasonGame in awayTeamPrevSeasonGames:
            awayTeamPastGames.append(prevSeasonGame)

        awayTeamGamesPlayed = len(awayTeamPastGames)

        for awayTeamPastMatch in awayTeamPastGames:
            if int(awayTeamEspnId) == int(awayTeamPastMatch.homeTeamEspnId):
                awayTeamTotalOffenseYards   += awayTeamPastMatch.homeTeamTotalYards
                awayTeamTotalPoints         += awayTeamPastMatch.homeTeamPoints
                awayTeamTotalYardsAllowed   += awayTeamPastMatch.homeTeamYardsAllowed
                awayTeamTotalPointsAllowed  += awayTeamPastMatch.homeTeamPointsAllowed
    
            else:
                awayTeamTotalOffenseYards   += awayTeamPastMatch.awayTeamTotalYards
                awayTeamTotalPoints         += awayTeamPastMatch.awayTeamPoints
                awayTeamTotalYardsAllowed   += awayTeamPastMatch.awayTeamYardsAllowed
                awayTeamTotalPointsAllowed  += awayTeamPastMatch.awayTeamPointsAllowed
            
            at_offensiveDrivesInGame = driveOfPlay.objects.filter(nflMatch = awayTeamPastMatch, teamOnOffense = awayTeamObject)
            awayTeamOffensiveDriveCountArray.append(len(at_offensiveDrivesInGame))

            at_redZoneDrives = at_offensiveDrivesInGame.filter(reachedRedZone = True)
            awayTeamDriveRedZone.append(len(at_redZoneDrives))

            at_redZoneDrivesConverted = at_redZoneDrives.filter(driveResult = 1)
            awayTeamRedZoneConv.append(len(at_redZoneDrivesConverted))


            at_opponentDrivesInGame = driveOfPlay.objects.filter(nflMatch = awayTeamPastMatch).exclude(teamOnOffense = awayTeamObject)
            awayTeamOpponentDriveCountArray.append(len(at_opponentDrivesInGame))

            at_opponentRedZoneDrives = at_opponentDrivesInGame.filter(reachedRedZone = True)
            awayTeamOpponentDriveRedZone.append(len(at_opponentRedZoneDrives))

            at_opponentRedZoneDrivesConverted = at_opponentRedZoneDrives.filter(driveResult = 1)
            awayTeamOpponentRedZoneConv.append(len(at_opponentRedZoneDrivesConverted))

    avg_at_OffenseDrives = round(sum(awayTeamOffensiveDriveCountArray)/len(awayTeamOffensiveDriveCountArray), 2)
    avg_at_DrivesRedZone = round(sum(awayTeamDriveRedZone)/len(awayTeamDriveRedZone), 2)
    avg_at_RedZoneConv = round(sum(awayTeamRedZoneConv)/len(awayTeamRedZoneConv), 2)
    avg_at_OpponentDrives = round(sum(awayTeamOpponentDriveCountArray)/len(awayTeamOpponentDriveCountArray), 2)
    avg_at_OpponentDrivesRedZone = round(sum(awayTeamOpponentDriveRedZone)/len(awayTeamOpponentDriveRedZone), 2)
    avg_at_OpponentRedZoneConv = round(sum(awayTeamOpponentRedZoneConv)/len(awayTeamOpponentRedZoneConv), 2)
    
    team2TotalOffensiveYardsPerGame     = awayTeamTotalOffenseYards/awayTeamGamesPlayed
    team2TotalYardsPerPoint             = awayTeamTotalOffenseYards/awayTeamTotalPoints
    team2TotalDefensiveYardsPerGame     = awayTeamTotalYardsAllowed/awayTeamGamesPlayed
    team2TotalDefensiveYardsPerPoint    = awayTeamTotalYardsAllowed/awayTeamTotalPointsAllowed

    modelResult = individualV2ModelResult(homeTeamName, team1TotalOffensiveYardsPerGame, team1TotalYardsPerPoint, team1TotalDefensiveYardsPerGame, team1TotalDefensiveYardsPerPoint, awayTeamName, team2TotalOffensiveYardsPerGame, team2TotalYardsPerPoint, team2TotalDefensiveYardsPerGame, team2TotalDefensiveYardsPerPoint)

    modelResult.avg_t1_OffenseDrives = avg_ht_OffenseDrives
    modelResult.avg_t1_DrivesRedZone = avg_ht_DrivesRedZone
    modelResult.avg_t1_RedZoneConv = avg_ht_RedZoneConv
    modelResult.avg_t1_OpponentDrives = avg_ht_OpponentDrives
    modelResult.avg_t1_OpponentDrivesRedZone = avg_ht_OpponentDrivesRedZone
    modelResult.avg_t1_OpponentRedZoneConv = avg_ht_OpponentRedZoneConv

    modelResult.avg_t2_OffenseDrives = avg_at_OffenseDrives
    modelResult.avg_t2_DrivesRedZone = avg_at_DrivesRedZone
    modelResult.avg_t2_RedZoneConv = avg_at_RedZoneConv
    modelResult.avg_t2_OpponentDrives = avg_at_OpponentDrives
    modelResult.avg_t2_OpponentDrivesRedZone = avg_at_OpponentDrivesRedZone
    modelResult.avg_t2_OpponentRedZoneConv = avg_at_OpponentRedZoneConv

    

    modelResult.calculateExpectedResult()
    
    return modelResult



def checkModelBets(bookOverUnder, bookLineHometeam, individualModelResult, team1_abr, team2_abr):
    if bookOverUnder != 0 and bookOverUnder != None:
        individualModelResult.bookProvidedSpread = bookLineHometeam
        individualModelResult.bookProvidedTotal = bookOverUnder

        if(individualModelResult.calculatedTotal > bookOverUnder):
                individualModelResult.overUnderBet = "OVER"
                if individualModelResult.actualTotal > bookOverUnder:
                    individualModelResult.overUnderBetIsCorrect = 'True'
                elif individualModelResult.actualTotal < bookOverUnder:
                    individualModelResult.overUnderBetIsCorrect = 'False'
                else:
                    individualModelResult.overUnderBetIsCorrect = 'Push'

        elif(individualModelResult.calculatedTotal < bookOverUnder):
            individualModelResult.overUnderBet = "UNDER"
            if individualModelResult.actualTotal < bookOverUnder:
                individualModelResult.overUnderBetIsCorrect = 'True'
            elif individualModelResult.actualTotal > bookOverUnder:
                    individualModelResult.overUnderBetIsCorrect = 'False'
            else:
                individualModelResult.overUnderBetIsCorrect = 'Push'
        else:
            individualModelResult.overUnderBet = 'N/A'

        if individualModelResult.calculatedSpread > bookLineHometeam:
            if bookLineHometeam > 0:
                individualModelResult.lineBet = team2_abr + " -" + str(bookLineHometeam)
            elif bookLineHometeam < 0:
                individualModelResult.lineBet = team2_abr + " +" + str(bookLineHometeam*-1)
            else:
                individualModelResult.lineBet = team2_abr + " ML"


            if individualModelResult.actualSpread > bookLineHometeam:
                individualModelResult.lineBetIsCorrect = "True"
            elif individualModelResult.actualSpread < bookLineHometeam:
                individualModelResult.lineBetIsCorrect = "False"
            else:
                individualModelResult.lineBetIsCorrect = "Push"

        elif(individualModelResult.calculatedSpread < bookLineHometeam):
            if bookLineHometeam > 0:
                individualModelResult.lineBet = team1_abr + " +" + str(bookLineHometeam)
            elif bookLineHometeam < 0:
                individualModelResult.lineBet = team1_abr + " -" + str(bookLineHometeam*-1)
            else:
                individualModelResult.lineBet = team1_abr + " ML"
            
            if individualModelResult.actualSpread < bookLineHometeam:
                individualModelResult.lineBetIsCorrect = "True"
            elif individualModelResult.actualSpread > bookLineHometeam:
                individualModelResult.lineBetIsCorrect = "False"
            else: 
                individualModelResult.lineBetIsCorrect = "Push"
        else:
            individualModelResult.lineBet = "N/A"
            
    return individualModelResult

def checkIfCurrentSeason(yearOfSeason:int, weekOfSeason = 0):
    currentYear = datetime.now().year
    currentMonth = datetime.now().month
    
    print(currentYear == yearOfSeason)
    print(int(currentYear) == int(yearOfSeason))
   
    if yearOfSeason == currentYear and int(weekOfSeason) == 1:
        print("Returning current year is false")
        return False
    
    elif yearOfSeason == currentYear or (currentMonth >= 1 and currentMonth <= 2 and yearOfSeason + 1 == currentYear):
        print("Returning current year is true")
        return True

    else:
        print("yearOfSeason: " + str(yearOfSeason + "  ; currentYear: " + str(currentYear)))
        return False

class matchModelDetails: 
    homeTeamName:str
    #homeTeamEspnId:int
    homeTeamOffenseYdsPerPntRank:int
    homeTeamOffenseYdsPerGmRank:int
    homeTeamDefenseYdsPerPntRank:int
    homeTeamDefenseYdsPerGmRank:int
    awayTeamName:str
    #awayTeamEspnId:int
    awayTeamOffenseYdsPerPntRank:int
    awayTeamOffenseYdsPerGmRank:int
    awayTeamDefenseYdsPerPntRank:int
    awayTeamDefenseYdsPerGmRank:int
    betRankScore:int

    significantPlayersOut = []

    def __init__(self, homeTeamArray, awayTeamArray):
        self.homeTeamName = homeTeamArray[0]
        #self.homeTeamEspnId = homeTeamArray[1]
        self.homeTeamOffenseYdsPerPntRank = homeTeamArray[1]
        self.homeTeamOffenseYdsPerGmRank = homeTeamArray[2]
        self.homeTeamDefenseYdsPerPntRank = homeTeamArray[3]
        self.homeTeamDefenseYdsPerGmRank = homeTeamArray[4]
        self.awayTeamName = awayTeamArray[0]
        #self.awayTeamEspnId = awayTeamArray[1]
        self.awayTeamOffenseYdsPerPntRank = awayTeamArray[1]
        self.awayTeamOffenseYdsPerGmRank = awayTeamArray[2]
        self.awayTeamDefenseYdsPerPntRank = awayTeamArray[3]
        self.awayTeamDefenseYdsPerGmRank = awayTeamArray[4]


#-------Betting Model V3-------#

class individualV3ModelResult(individualBettingModelResult):
    """One game predicted by bettingModelV3: expected points from opponent-adjusted
    team ratings and each team's starting quarterback. team1 is the home team, as
    in the other models."""

    # True when there were too few earlier games to rate the teams.
    emptyModel = False

    # The ratings behind the prediction. They are not stored with the result;
    # addV3RatingDetails fills them in for the pages that show them.
    leagueAveragePoints = None
    homeFieldPoints = None
    team1OffenseRating = None
    team1DefenseRating = None
    team1OverallRating = None
    team1OffenseRank = None
    team1DefenseRank = None
    team1OverallRank = None
    team2OffenseRating = None
    team2DefenseRating = None
    team2OverallRating = None
    team2OffenseRank = None
    team2DefenseRank = None
    team2OverallRank = None

    # Each team's quarterback: his value in points per game over a quarterback
    # nobody has seen, and what starting him adds to the team's expected score.
    # Until the game has been played the starter is either the model's guess
    # ("expected") or one picked by hand ("chosen"), and the team's quarterbacks
    # are listed as (player id, name) so another can be picked.
    team1EspnId = None
    team1Quarterback = None
    team1QuarterbackId = None
    team1QuarterbackValue = None
    team1QuarterbackAdjustment = None
    team1QuarterbackExpected = False
    team1QuarterbackChosen = False
    team1QuarterbackChoices = None
    team1QuarterbackGuess = None
    team2EspnId = None
    team2Quarterback = None
    team2QuarterbackId = None
    team2QuarterbackValue = None
    team2QuarterbackAdjustment = None
    team2QuarterbackExpected = False
    team2QuarterbackChosen = False
    team2QuarterbackChoices = None
    team2QuarterbackGuess = None

    def __init__(self, t1name, t2name, team1Points, team2Points):
        self.team1Name = t1name
        self.team2Name = t2name
        self.team1CalculatedPoints = round(team1Points, 1)
        self.team2CalculatedPoints = round(team2Points, 1)
        self.calculatedSpread = round(self.team2CalculatedPoints - self.team1CalculatedPoints, 1)
        self.calculatedTotal = round(self.team1CalculatedPoints + self.team2CalculatedPoints, 1)

    @property
    def hasBookLines(self):
        return not self.emptyModel and bool(self.bookProvidedTotal) and self.bookProvidedSpread is not None

    @property
    def spreadEdge(self):
        """Points by which the model likes the home team more than the book does
        (negative: it likes the away team)."""
        if not self.hasBookLines:
            return None
        return round(bettingModelV3.spreadEdge(self.calculatedSpread, self.bookProvidedSpread), 1)

    @property
    def totalEdge(self):
        """Points by which the model's total is above the book's."""
        if not self.hasBookLines:
            return None
        return round(bettingModelV3.totalEdge(self.calculatedTotal, self.bookProvidedTotal), 1)

    @property
    def spreadEdgeSize(self):
        return abs(self.spreadEdge) if self.spreadEdge is not None else None

    @property
    def totalEdgeSize(self):
        return abs(self.totalEdge) if self.totalEdge is not None else None

    @property
    def spreadEdgeTeam(self):
        if not self.spreadEdge:
            return None
        return self.team1Name if self.spreadEdge > 0 else self.team2Name

    @property
    def totalEdgeSide(self):
        if not self.totalEdge:
            return None
        return "Over" if self.totalEdge > 0 else "Under"


def lineBetLabel(teamAbbreviation, teamLine):
    teamLine = float(teamLine)
    if teamLine > 0:
        return teamAbbreviation + " +" + str(teamLine)
    elif teamLine < 0:
        return teamAbbreviation + " " + str(teamLine)
    return teamAbbreviation + " ML"

def generateBettingModelV3(match, v3Data = None):
    """Predict one match from the team ratings and quarterbacks going into its week.
    v3Data lets a caller working through many matches read each season once."""
    if v3Data is None:
        v3Data = bettingModelV3.modelData()
    week = (int(match.yearOfSeason), int(match.weekOfSeason))
    ratings = v3Data.ratingsForWeek(*week)

    homeTeamName = nflTeam.objects.get(espnId = match.homeTeamEspnId).abbreviation
    awayTeamName = nflTeam.objects.get(espnId = match.awayTeamEspnId).abbreviation

    if not ratings.hasEnoughGames:
        modelResult = individualV3ModelResult(homeTeamName, awayTeamName, 0, 0)
        modelResult.emptyModel = True
        return modelResult

    homeQuarterbackPoints = ratings.quarterbackAdjustment(match.homeTeamEspnId, v3Data.startingQuarterback(*week, match.homeTeamEspnId).playerId)
    awayQuarterbackPoints = ratings.quarterbackAdjustment(match.awayTeamEspnId, v3Data.startingQuarterback(*week, match.awayTeamEspnId).playerId)
    homePoints, awayPoints = ratings.expectedPoints(match.homeTeamEspnId, match.awayTeamEspnId, match.neutralStadium, homeQuarterbackPoints, awayQuarterbackPoints)
    return individualV3ModelResult(homeTeamName, awayTeamName, homePoints, awayPoints)

def setModelBetsV3(modelResult):
    """Name the bets V3 would make against the book's lines, and grade them once the
    game is over. It passes unless it disagrees with the book by MINIMUM_EDGE_POINTS."""
    if not modelResult.hasBookLines:
        return modelResult

    modelResult.overUnderBet = "PASS"
    modelResult.lineBet = "PASS"

    if modelResult.totalEdgeSize >= bettingModelV3.MINIMUM_EDGE_POINTS:
        modelResult.overUnderBet = "OVER" if modelResult.totalEdge > 0 else "UNDER"
        if modelResult.gameCompleted:
            totalVersusBook = modelResult.actualTotal - float(modelResult.bookProvidedTotal)
            if totalVersusBook == 0:
                modelResult.overUnderBetIsCorrect = 'Push'
            else:
                modelResult.overUnderBetIsCorrect = str((totalVersusBook > 0) == (modelResult.totalEdge > 0))

    if modelResult.spreadEdgeSize >= bettingModelV3.MINIMUM_EDGE_POINTS:
        homeTeamLine = float(modelResult.bookProvidedSpread)
        if modelResult.spreadEdge > 0:
            modelResult.lineBet = lineBetLabel(modelResult.team1Name, homeTeamLine)
        else:
            modelResult.lineBet = lineBetLabel(modelResult.team2Name, -homeTeamLine)
        if modelResult.gameCompleted:
            # The home team covers when the result beats the line it was given.
            homeCoverMargin = homeTeamLine - modelResult.actualSpread
            if homeCoverMargin == 0:
                modelResult.lineBetIsCorrect = 'Push'
            else:
                modelResult.lineBetIsCorrect = str((homeCoverMargin > 0) == (modelResult.spreadEdge > 0))

    return modelResult

def setBetRankingsV3(modelResults):
    """Put the games the model disagrees with the book on most first."""
    for modelResult in modelResults:
        modelResult.betRankScore = max(modelResult.spreadEdgeSize or 0, modelResult.totalEdgeSize or 0)
    modelResults.sort(key = lambda modelResult: modelResult.betRankScore, reverse = True)
    return modelResults

def setBetRankings(modelResults, selectedModel):
    if selectedModel == "v3":
        return setBetRankingsV3(modelResults)
    return setBetRankingsV1(modelResults)

def addV3RatingDetails(matches, modelResults):
    """Attach the team ratings and quarterbacks behind each V3 prediction. Stored
    results don't carry them, so they are refitted here, once per week."""
    v3Data = bettingModelV3.modelData()
    rankingsByWeek = {}
    teamEspnIds = [match.homeTeamEspnId for match in matches] + [match.awayTeamEspnId for match in matches]
    rosterQuarterbacks = {}
    for playerId, name, teamEspnId in player.objects.filter(playerPosition = bettingModelV3.QUARTERBACK_POSITION, team__espnId__in = teamEspnIds).values_list('id', 'name', 'team__espnId'):
        rosterQuarterbacks.setdefault(teamEspnId, {})[playerId] = name

    for match, modelResult in zip(matches, modelResults):
        week = (int(match.yearOfSeason), int(match.weekOfSeason))
        ratings = v3Data.ratingsForWeek(*week)
        if week not in rankingsByWeek:
            rankingsByWeek[week] = ratings.rankings()
        rankings = rankingsByWeek[week]
        if not ratings.hasEnoughGames:
            continue

        modelResult.leagueAveragePoints = round(ratings.leagueAveragePoints, 1)
        modelResult.homeFieldPoints = 0.0 if match.neutralStadium else round(ratings.homeFieldPoints, 1)
        for prefix, teamEspnId in (('team1', match.homeTeamEspnId), ('team2', match.awayTeamEspnId)):
            offenseRank, defenseRank, overallRank = rankings.get(teamEspnId, (None, None, None))
            setattr(modelResult, prefix + 'OffenseRating', round(ratings.offenseRating(teamEspnId), 1))
            setattr(modelResult, prefix + 'DefenseRating', round(ratings.defenseRating(teamEspnId), 1))
            setattr(modelResult, prefix + 'OverallRating', round(ratings.overallRating(teamEspnId), 1))
            setattr(modelResult, prefix + 'OffenseRank', offenseRank)
            setattr(modelResult, prefix + 'DefenseRank', defenseRank)
            setattr(modelResult, prefix + 'OverallRank', overallRank)

            starter = v3Data.startingQuarterback(*week, teamEspnId)
            if ratings.quarterbacks is None or starter.playerId is None:
                continue
            if starter.playerId == bettingModelV3.UNPROVEN_QUARTERBACK:
                setattr(modelResult, prefix + 'Quarterback', "Unknown (usual starter out)")
            else:
                setattr(modelResult, prefix + 'Quarterback', starter.name)
            setattr(modelResult, prefix + 'EspnId', teamEspnId)
            setattr(modelResult, prefix + 'QuarterbackId', starter.playerId)
            setattr(modelResult, prefix + 'QuarterbackValue', round(ratings.quarterbacks.pointsAboveUnproven(starter.playerId), 1))
            setattr(modelResult, prefix + 'QuarterbackAdjustment', round(ratings.quarterbackAdjustment(teamEspnId, starter.playerId), 1))
            setattr(modelResult, prefix + 'QuarterbackExpected', not starter.hasPlayed and not starter.chosen)
            setattr(modelResult, prefix + 'QuarterbackChosen', starter.chosen)

            if not starter.hasPlayed:
                # The team's quarterbacks, plus whoever it is being rated with now.
                choices = dict(rosterQuarterbacks.get(teamEspnId, {}))
                if starter.playerId != bettingModelV3.UNPROVEN_QUARTERBACK:
                    choices[starter.playerId] = starter.name
                setattr(modelResult, prefix + 'QuarterbackChoices', sorted(choices.items(), key = lambda choice: choice[1]))
                setattr(modelResult, prefix + 'QuarterbackGuess', v3Data.guessedQuarterback(*week, teamEspnId).name)
    return modelResults


#-------Stored Model Results-------#

MODEL_VERSIONS = [version for version, label in bettingModelResult.modelVersions]

# bettingModelResult columns that mirror attributes on the model result classes.
STORED_RESULT_FIELDS = [
    field.name for field in bettingModelResult._meta.concrete_fields
    if field.name not in ('id', 'nflMatch', 'modelVersion', 'movingAverageWeeks', 'yearOfSeason', 'weekOfSeason', 'computedAt')
]

def computeModelResult(match, selectedModel, movingAverageWeeks = 0, v3Data = None):
    """Run the selected model for one match and fill in actual results and bet outcomes."""
    if selectedModel == "v3":
        modelResult = generateBettingModelV3(match, v3Data)
    elif selectedModel == "v2":
        modelResult = generateBettingModelHistV2(match, week1 = (int(match.weekOfSeason) == 1))
    elif selectedModel == "v1.5":
        modelResult = generateBettingModelHistV1(match, movingAverageWeeks)
    else:
        modelResult = generateBettingModelHistV1(match)

    homeTeam = nflTeam.objects.get(espnId = match.homeTeamEspnId)
    awayTeam = nflTeam.objects.get(espnId = match.awayTeamEspnId)

    if match.completed:
        if match.awayTeamPoints != None:
            modelResult.team1ActualYards = match.homeTeamTotalYards
            modelResult.team2ActualYards = match.awayTeamTotalYards
            modelResult.team1ActualPoints = match.homeTeamPoints
            modelResult.team2ActualPoints = match.awayTeamPoints
            modelResult.actualSpread = match.awayTeamPoints - match.homeTeamPoints
            modelResult.actualTotal = match.homeTeamPoints + match.awayTeamPoints
            modelResult.gameCompleted = True

            if selectedModel == "v2":
                team1_drives = driveOfPlay.objects.filter(nflMatch = match, teamOnOffense = homeTeam)
                team2_drives = driveOfPlay.objects.filter(nflMatch = match, teamOnOffense = awayTeam)
                modelResult.actual_t1_OffenseDrives = team1_drives.count()
                modelResult.actual_t1_DrivesRedZone = team1_drives.filter(reachedRedZone = True).count()
                modelResult.actual_t1_RedZoneConv = team1_drives.filter(driveResult = 1).count()
                modelResult.actual_t2_OffenseDrives = team2_drives.count()
                modelResult.actual_t2_DrivesRedZone = team2_drives.filter(reachedRedZone = True).count()
                modelResult.actual_t2_RedZoneConv = team2_drives.filter(driveResult = 1).count()

        if match.overUnderLine != 0 and match.overUnderLine != None and selectedModel != "v3":
            modelResult = checkModelBets(match.overUnderLine, match.matchLineHomeTeam, modelResult, homeTeam.abbreviation, awayTeam.abbreviation)
    else:
        if match.overUnderLine != 0 and match.overUnderLine != None:
            modelResult.bookProvidedTotal = match.overUnderLine
        if match.matchLineHomeTeam != None:
            modelResult.bookProvidedSpread = match.matchLineHomeTeam

    if selectedModel == "v3":
        # V3 names its bets before the game as well, so they show for upcoming weeks.
        if match.overUnderLine != 0 and match.overUnderLine != None and match.matchLineHomeTeam != None:
            modelResult.bookProvidedTotal = match.overUnderLine
            modelResult.bookProvidedSpread = match.matchLineHomeTeam
        modelResult = setModelBetsV3(modelResult)

    return modelResult

def modelResultToRow(modelResult, match, selectedModel, movingAverageWeeks):
    storedResult = bettingModelResult(
        nflMatch = match,
        modelVersion = selectedModel,
        movingAverageWeeks = movingAverageWeeks,
        yearOfSeason = match.yearOfSeason,
        weekOfSeason = match.weekOfSeason,
    )
    for fieldName in STORED_RESULT_FIELDS:
        value = getattr(modelResult, fieldName, None)
        if value is not None:
            setattr(storedResult, fieldName, value)
    return storedResult

def modelResultFromRow(storedResult):
    # v2 falls back to a v1 result object when the previous week isn't finished,
    # so rebuild the same class the model would have returned.
    if storedResult.modelVersion == "v3":
        modelResult = individualV3ModelResult.__new__(individualV3ModelResult)
    elif storedResult.modelVersion == "v2" and not storedResult.previousWeekNotFinished:
        modelResult = individualV2ModelResult.__new__(individualV2ModelResult)
    else:
        modelResult = individualBettingModelResult.__new__(individualBettingModelResult)

    for fieldName in STORED_RESULT_FIELDS:
        value = getattr(storedResult, fieldName)
        if value is not None:
            setattr(modelResult, fieldName, value)
    return modelResult

def getModelResultsForMatches(matches, selectedModel, movingAverageWeeks = 0):
    """Return model results for each match, in order, reading stored results where
    they exist. Results for completed matches are saved after being computed; results
    for upcoming matches are always computed fresh since odds and prior weeks can change."""
    if selectedModel not in MODEL_VERSIONS:
        return []
    if selectedModel != "v1.5":
        movingAverageWeeks = 0

    matches = list(matches)
    storedResults = bettingModelResult.objects.filter(nflMatch__in = matches, modelVersion = selectedModel, movingAverageWeeks = movingAverageWeeks)
    storedResultsByMatch = {storedResult.nflMatch_id: storedResult for storedResult in storedResults}

    modelResults = []
    newRows = []
    v3Data = bettingModelV3.modelData()
    for match in matches:
        storedResult = storedResultsByMatch.get(match.id)
        if storedResult != None:
            modelResults.append(modelResultFromRow(storedResult))
            continue

        modelResult = computeModelResult(match, selectedModel, movingAverageWeeks, v3Data)
        modelResults.append(modelResult)
        if match.completed:
            newRows.append(modelResultToRow(modelResult, match, selectedModel, movingAverageWeeks))

    if len(newRows) > 0:
        bettingModelResult.objects.bulk_create(newRows, ignore_conflicts = True)

    return modelResults

def formatBookSpread(spread):
    if spread is None:
        return ""
    return "PK" if spread == 0 else "{:+g}".format(float(spread))

def formatBookTotal(total):
    return "" if total is None else "{:g}".format(float(total))

def roundToHalfHour(moment):
    """The nearest :00 or :30, for the pull times in the line history."""
    if moment is None:
        return None
    floored = moment.replace(minute = 0, second = 0, microsecond = 0) + timedelta(minutes = 30 * (moment.minute // 30))
    return floored + timedelta(minutes = 30) if moment - floored >= timedelta(minutes = 15) else floored

def lineHistoryByMatch(matches):
    """For the Weekly Summary's hover on the book line: {match id: {'sportsbook',
    'rows', 'lastPulled'}} for each match with any recorded line (nflMatchLineSnapshot).
    Rows run open, then each pull that moved the line, then close; each has a 'label',
    the home 'spread' and 'total' as text, and whether each moved from the row before.
    Pulls that found the line unchanged are left out, and 'lastPulled' is the latest pull.
    Pull times are rounded to the nearest half hour."""
    kindOrder = {'open': 0, 'pull': 1, 'close': 2}
    snapshotsByMatch = {}
    for snapshot in models.nflMatchLineSnapshot.objects.filter(nflMatch__in = matches):
        snapshotsByMatch.setdefault(snapshot.nflMatch_id, []).append(snapshot)

    histories = {}
    for matchId, snapshots in snapshotsByMatch.items():
        snapshots.sort(key = lambda s: (kindOrder[s.kind], s.recordedAt))
        rows = []
        lastPulled = None
        previous = None
        for snapshot in snapshots:
            if snapshot.kind == 'pull':
                lastPulled = snapshot.recordedAt
                if previous is not None and (snapshot.spread, snapshot.total) == (previous.spread, previous.total):
                    continue
            rows.append({
                'kind': snapshot.kind,
                'label': snapshot.get_kind_display() if snapshot.kind != 'pull' else None,
                'recordedAt': roundToHalfHour(snapshot.recordedAt) if snapshot.kind == 'pull' else snapshot.recordedAt,
                'spread': formatBookSpread(snapshot.spread),
                'total': formatBookTotal(snapshot.total),
                'spreadMoved': previous is not None and snapshot.spread is not None and snapshot.spread != previous.spread,
                'totalMoved': previous is not None and snapshot.total is not None and snapshot.total != previous.total,
            })
            previous = snapshot
        sportsbook = next((s.sportsbook for s in snapshots if s.sportsbook), "")
        histories[matchId] = {'sportsbook': sportsbook, 'rows': rows, 'lastPulled': roundToHalfHour(lastPulled)}
    return histories

def invalidateModelResults(yearOfSeason, weekOfSeason):
    """Drop stored results that may have used data from this week: later weeks of the
    same season, and all of the next season (early weeks, moving averages and V3's
    ratings and quarterback values reach back into the previous year, and no further)."""
    yearOfSeason = int(yearOfSeason)
    weekOfSeason = int(weekOfSeason)
    bettingModelResult.objects.filter(
        Q(yearOfSeason = yearOfSeason, weekOfSeason__gte = weekOfSeason) | Q(yearOfSeason = yearOfSeason + 1)
    ).delete()
