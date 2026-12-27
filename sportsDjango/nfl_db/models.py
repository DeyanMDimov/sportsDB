from django.db import models
from django.core.validators import MaxValueValidator, MinValueValidator
import re




class nflTeam(models.Model):
    geography = models.CharField(max_length = 30, default = "-")
    teamName = models.CharField(max_length = 20, default = "-")
    fullName = models.CharField(max_length = 50, default = "-")
    division = models.CharField(max_length = 10, default = "-")
    abbreviation = models.CharField(max_length = 3, default = "-")
    startYear = models.SmallIntegerField(validators = [MinValueValidator(2002)], default = 2002)
    endYear = models.SmallIntegerField(null = True, blank = True)
    espnId = models.SmallIntegerField(validators = [MinValueValidator(1), MaxValueValidator(34)], default = 1) 

class nflMatch(models.Model):
    espnId                              = models.IntegerField(unique = True)
    datePlayed                          = models.DateTimeField(null = True, blank = True)
    homeTeam                            = models.ManyToManyField(nflTeam, related_name = 'homeTeam', blank = True)
    homeTeamEspnId                      = models.SmallIntegerField(null = True, blank = True)
    awayTeam                            = models.ManyToManyField(nflTeam, related_name = 'awayTeam', blank = True)
    awayTeamEspnId                      = models.SmallIntegerField(null = True, blank = True)
    completed                           = models.BooleanField(default = False)
    divisionalMatch                     = models.BooleanField(default = False)
    weekOfSeason                        = models.SmallIntegerField(validators = [MinValueValidator(-4), MaxValueValidator(22)], default = 0)
    yearOfSeason                        = models.SmallIntegerField(validators = [MinValueValidator(2002)], default = 2002)
    neutralStadium                      = models.BooleanField(default = False)
    overtime                            = models.BooleanField(default = False)
    playoffs                            = models.BooleanField(default = False)
    preseason                           = models.BooleanField(default = False)
    indoorStadium                       = models.BooleanField(default = False)
    temperatureForecast                 = models.SmallIntegerField(null = True, blank = True)
    precipitationTypes = (
        (0, "None"),
        (1, "Rain"),
        (2, "Snow")
    )
    precipitationForecast               = models.SmallIntegerField(choices = precipitationTypes, null=True, blank=True)
    precipitationStrengthForecast       = models.SmallIntegerField(null = True, blank = True,)
    windStrengthForecast                = models.SmallIntegerField(null = True, blank=True)
    temperature                         = models.SmallIntegerField(null = True, blank = True)
    precipitation                       = models.SmallIntegerField(choices = precipitationTypes, null=True, blank=True)
    precipitationStrength               = models.SmallIntegerField(null = True, blank = True,)
    windStrength                        = models.SmallIntegerField(null=True, blank=True)
    homeTeamPoints                      = models.SmallIntegerField(null = True, blank = True)
    homeTeamTotalYards                  = models.SmallIntegerField(null = True, blank = True)
    homeTeamRushingYards                = models.SmallIntegerField(null = True, blank = True)
    homeTeamReceivingYards              = models.SmallIntegerField(null = True, blank = True)
    homeTeamGiveaways                   = models.SmallIntegerField(null = True, blank = True)
    homeTeamExplosivePlays              = models.SmallIntegerField(null = True, blank = True)
    homeTeamPointsAllowed               = models.SmallIntegerField(null = True, blank = True)
    homeTeamYardsAllowed                = models.SmallIntegerField(null = True, blank = True)
    homeTeamRushYardsAllowed            = models.SmallIntegerField(null = True, blank = True)
    homeTeamReceivingYardsAllowed       = models.SmallIntegerField(null = True, blank = True)
    homeTeamTakeaways                   = models.SmallIntegerField(null = True, blank = True)
    homeTeamRushingTDScored             = models.SmallIntegerField(null = True, blank = True)
    homeTeamReceivingTDScored           = models.SmallIntegerField(null = True, blank = True)
    homeTeamRushingTDAllowed            = models.SmallIntegerField(null = True, blank = True)
    homeTeamReceivingTDAllowed          = models.SmallIntegerField(null = True, blank = True)
    homeTeamFGScored                    = models.SmallIntegerField(null = True, blank = True)
    homeTeamFGAllowed                   = models.SmallIntegerField(null = True, blank = True)
    homeTeamSpecialTeamsPointsScored    = models.SmallIntegerField(null = True, blank = True)
    homeTeamDefensePointsScored         = models.SmallIntegerField(null = True, blank = True)
    awayTeamPoints                      = models.SmallIntegerField(null = True, blank = True)
    awayTeamTotalYards                  = models.SmallIntegerField(null = True, blank = True)
    awayTeamRushingYards                = models.SmallIntegerField(null = True, blank = True)
    awayTeamReceivingYards              = models.SmallIntegerField(null = True, blank = True)
    awayTeamGiveaways                   = models.SmallIntegerField(null = True, blank = True)
    awayTeamExplosivePlays              = models.SmallIntegerField(null = True, blank = True)
    awayTeamPointsAllowed               = models.SmallIntegerField(null = True, blank = True)
    awayTeamYardsAllowed                = models.SmallIntegerField(null = True, blank = True)
    awayTeamRushYardsAllowed            = models.SmallIntegerField(null = True, blank = True)
    awayTeamReceivingYardsAllowed       = models.SmallIntegerField(null = True, blank = True)
    awayTeamTakeaways                   = models.SmallIntegerField(null = True, blank = True)
    awayTeamRushingTDScored             = models.SmallIntegerField(null = True, blank = True)
    awayTeamReceivingTDScored           = models.SmallIntegerField(null = True, blank = True)
    awayTeamRushingTDAllowed            = models.SmallIntegerField(null = True, blank = True)
    awayTeamReceivingTDAllowed          = models.SmallIntegerField(null = True, blank = True)
    awayTeamFGScored                    = models.SmallIntegerField(null = True, blank = True)
    awayTeamFGAllowed                   = models.SmallIntegerField(null = True, blank = True)
    awayTeamSpecialTeamsPointsScored    = models.SmallIntegerField(null = True, blank = True)
    awayTeamDefensePointsScored         = models.SmallIntegerField(null = True, blank = True)
    matchLineHomeTeam                   = models.DecimalField(max_digits = 5, decimal_places = 1, null = True, blank = True)
    overUnderLine                       = models.DecimalField(max_digits = 5, decimal_places = 1, null = True, blank = True)
    homeTeamMoneyLine                   = models.SmallIntegerField(null = True, blank = True)
    awayTeamMoneyLine                   = models.SmallIntegerField(null = True, blank = True)


class teamMatchPerformance(models.Model):
    matchEspnId     = models.IntegerField()
    nflMatch        = models.ManyToManyField(nflMatch)
    team            = models.ManyToManyField(nflTeam, related_name = "team", blank = True)
    teamEspnId      = models.SmallIntegerField(null = True, blank = True)
    opponent        = models.ManyToManyField(nflTeam, related_name = "opponent", blank = True)
    weekOfSeason    = models.SmallIntegerField(validators = [MinValueValidator(-4), MaxValueValidator(22)], default = 0)
    yearOfSeason    = models.SmallIntegerField(validators = [MinValueValidator(2002)], default = 2002)
    atHome          = models.BooleanField(null=True, blank=True)
    #general
    totalPointsScored       = models.SmallIntegerField(null = True, blank = True)
    totalPointsAllowed      = models.SmallIntegerField(null = True, blank = True)
    totalTouchdownsScored   = models.SmallIntegerField(null = True, blank = True)
    totalPenalties          = models.SmallIntegerField(null = True, blank = True)
    totalPenaltyYards       = models.SmallIntegerField(null = True, blank = True)
    #offense
    totalYardsGained            = models.SmallIntegerField(null = True, blank = True)
    totalExplosivePlays         = models.SmallIntegerField(null = True, blank = True)
    totalGiveaways              = models.SmallIntegerField(null = True, blank = True)
    redZoneAttempts             = models.SmallIntegerField(null = True, blank = True)
    redZoneTDConversions        = models.SmallIntegerField(null = True, blank = True)
    redZoneFumbles              = models.SmallIntegerField(null = True, blank = True)
    redZoneFumblesLost          = models.SmallIntegerField(null = True, blank = True)
    redZoneInterceptions        = models.SmallIntegerField(null = True, blank = True)
    totalOffensePenalties       = models.SmallIntegerField(null = True, blank = True)
    totalOffensePenaltyYards    = models.SmallIntegerField(null = True, blank = True)
    #offense-passing
    passCompletions             = models.SmallIntegerField(null = True, blank = True)
    passingAttempts             = models.SmallIntegerField(null = True, blank = True)
    passPlaysTwentyFivePlus     = models.SmallIntegerField(null = True, blank = True)
    totalPassingYards           = models.SmallIntegerField(null = True, blank = True)
    qbHitsTaken                 = models.SmallIntegerField(null = True, blank = True)
    sacksTaken                  = models.SmallIntegerField(null = True, blank = True)
    sackYardsLost               = models.DecimalField(max_digits = 5, decimal_places = 1, null = True, blank = True)
    twoPtPassConversions        = models.SmallIntegerField(null = True, blank = True)
    twoPtPassAttempts           = models.SmallIntegerField(null = True, blank = True)
    #offense-rushing
    rushingAttempts             = models.SmallIntegerField(null = True, blank = True)
    rushingYards                = models.SmallIntegerField(null = True, blank = True)
    stuffsTaken                 = models.SmallIntegerField(null = True, blank = True)
    stuffYardsLost              = models.SmallIntegerField(null = True, blank = True)
    rushingPlaysTenPlus         = models.SmallIntegerField(null = True, blank = True)
    twoPtRushConversions        = models.SmallIntegerField(null = True, blank = True)
    twoPtRushAttempts           = models.SmallIntegerField(null = True, blank = True)
    totalReceivingYards         = models.SmallIntegerField(null = True, blank = True)
    receivingYardsAfterCatch    = models.SmallIntegerField(null = True, blank = True)
    interceptionsOnOffense      = models.SmallIntegerField(null = True, blank = True)
    passingFumbles              = models.SmallIntegerField(null = True, blank = True)
    passingFumblesLost          = models.SmallIntegerField(null = True, blank = True)
    rushingFumbles              = models.SmallIntegerField(null = True, blank = True)
    rushingFumblesLost          = models.SmallIntegerField(null = True, blank = True)
    #defense
    totalPointsAllowedByDefense     = models.SmallIntegerField(null = True, blank = True)
    totalYardsAllowedByDefense      = models.SmallIntegerField(null = True, blank = True)
    totalPassYardsAllowed           = models.SmallIntegerField(null = True, blank = True)
    totalRushYardsAllowed           = models.SmallIntegerField(null = True, blank = True)
    totalTakeaways                  = models.SmallIntegerField(null = True, blank = True)
    defensiveTouchdownsScored       = models.SmallIntegerField(null = True, blank = True)
    passesBattedDown                = models.SmallIntegerField(null = True, blank = True)
    qbHits                          = models.SmallIntegerField(null = True, blank = True)
    defenseSacks                    = models.SmallIntegerField(null = True, blank = True)
    sackYardsGained                 = models.DecimalField(max_digits = 5, decimal_places = 1, null = True, blank = True)
    safetiesScored                  = models.SmallIntegerField(null = True, blank = True)
    defenseStuffs                   = models.SmallIntegerField(null = True, blank = True)
    defenseInterceptions            = models.SmallIntegerField(null = True, blank = True)
    defenseInterceptionTouchdowns   = models.SmallIntegerField(null = True, blank = True)
    defenseInterceptionYards        = models.SmallIntegerField(null = True, blank = True)
    defenseForcedFumbles            = models.SmallIntegerField(null = True, blank = True)
    defenseFumblesRecovered         = models.SmallIntegerField(null = True, blank = True)
    defenseFumbleTouchdowns         = models.SmallIntegerField(null = True, blank = True)
    totalDefensePenalties           = models.SmallIntegerField(null = True, blank = True)
    totalDefensePenaltyYards        = models.SmallIntegerField(null = True, blank = True)
    firstDownsByPenaltyGiven        = models.SmallIntegerField(null = True, blank = True)
    #specialTeams
    blockedFieldGoals           = models.SmallIntegerField(null = True, blank = True)
    blockedFieldGoalTouchdowns  = models.SmallIntegerField(null = True, blank = True)
    blockedPunts                = models.SmallIntegerField(null = True, blank = True)
    blockedPuntTouchdowns       = models.SmallIntegerField(null = True, blank = True)
    specialTeamsPenalties       = models.SmallIntegerField(null = True, blank = True)
    specialTeamsPenaltyYards    = models.SmallIntegerField(null = True, blank = True)
    #punting
    totalPunts                  = models.SmallIntegerField(null = True, blank = True)
    opponentPinnedInsideTen     = models.SmallIntegerField(null = True, blank = True)
    opponentPinnedInsideFive    = models.SmallIntegerField(null = True, blank = True)
    #scoring
    passingTouchdowns           = models.SmallIntegerField(null = True, blank = True)
    rushingTouchdowns           = models.SmallIntegerField(null = True, blank = True)
    totalTwoPointConvs          = models.SmallIntegerField(null = True, blank = True)
    fieldGoalAttempts           = models.SmallIntegerField(null = True, blank = True)
    fieldGoalsMade              = models.SmallIntegerField(null = True, blank = True)
    extraPointAttempts          = models.SmallIntegerField(null = True, blank = True)
    extraPointsMade             = models.SmallIntegerField(null = True, blank = True)
    #down and distance
    firstDowns                  = models.SmallIntegerField(null = True, blank = True)
    firstDownsRushing           = models.SmallIntegerField(null = True, blank = True)
    firstDownsPassing           = models.SmallIntegerField(null = True, blank = True)
    firstDownsByPenalty         = models.SmallIntegerField(null = True, blank = True)
    thirdDownAttempts           = models.SmallIntegerField(null = True, blank = True)
    thirdDownConvs              = models.SmallIntegerField(null = True, blank = True)
    fourthDownAttempts          = models.SmallIntegerField(null = True, blank = True)
    fourthDownConvs             = models.SmallIntegerField(null = True, blank = True)
    drivePinnedInsideTen        = models.SmallIntegerField(null = True, blank = True)
    drivePinnedInsideFive       = models.SmallIntegerField(null = True, blank = True)
    rushPctFirstDown            = models.DecimalField(max_digits = 5, decimal_places = 1, null = True, blank = True)
    passPctFirstDown            = models.DecimalField(max_digits = 5, decimal_places = 1, null = True, blank = True)
    completionPctFirstDown      = models.DecimalField(max_digits = 5, decimal_places = 1, null = True, blank = True)
    rushPctSecondDown           = models.DecimalField(max_digits = 5, decimal_places = 1, null = True, blank = True)
    passPctSecondDown           = models.DecimalField(max_digits = 5, decimal_places = 1, null = True, blank = True)
    completionPctSecondDown     = models.DecimalField(max_digits = 5, decimal_places = 1, null = True, blank = True)
    rushPctThirdDown            = models.DecimalField(max_digits = 5, decimal_places = 1, null = True, blank = True)
    passPctThirdDown            = models.DecimalField(max_digits = 5, decimal_places = 1, null = True, blank = True)
    completionPctThirdDown      = models.DecimalField(max_digits = 5, decimal_places = 1, null = True, blank = True)
    #miscellaneous
    twoPtReturns                = models.SmallIntegerField(null = True, blank = True)
    onePtSafetiesMade           = models.SmallIntegerField(null = True, blank = True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['matchEspnId', 'teamEspnId'], name="UniqueTeamsPerMatch")
        ]

class teamMatchRoster(models.Model):
    nflMatch = models.ForeignKey(nflMatch, on_delete = models.CASCADE)
    nflTeam = models.ForeignKey(nflTeam, on_delete = models.CASCADE)

# class nflTeamSeasonByeWeek(models.Model):
#     nflTeam = models.ForeignKey(nflTeam, on_delete = models.CASCADE)
#     nflTeamEspnId = models.SmallIntegerField(null=True, blank=True)
#     yearOfSeason = models.SmallIntegerField(null = True, blank = True)
#     byeWeek = models.SmallIntegerField(null = True, blank = True)

# class nflTeamSchedule(models.Model):
#     nflTeam = models.ForeignKey(nflTeam, on_delete = models.CASCADE)
#     nflTeamEspnId = models.SmallIntegerField(null=True, blank=True)
#     yearOfSeason = models.SmallIntegerField(null = True, blank = True)



class driveOfPlay(models.Model):
    nflMatch = models.ForeignKey(nflMatch, on_delete = models.CASCADE)
    teamOnOffense = models.ForeignKey(nflTeam, on_delete = models.CASCADE)
    sequenceNumber = models.SmallIntegerField(null = True, blank = True)
    espnId = models.BigIntegerField(unique = True, null = True, blank = True)
    
    timeSpanOfDrive = models.DurationField(null = True, blank = True)
    driveResultTypes = (
        (1, "TOUCHDOWN"),
        (2, "FIELD GOAL MADE"),
        (3, "FIELD GOAL MISSED"),
        (4, "PUNT"),
        (21, "PUNT RETURN TD"),
        (5, "PUNT BLOCKED"),
        (6, "PUNT BLOCKED TD"),
        (7, "INTERCEPTION"),
        (8, "INTERCEPTION RETURNED FOR TOUCHDOWN"),
        (9, "FUMBLE LOST"),
        (10, "FUMBLE LOST RETURNED FOR TOUCHDOWN"),
        (11, "OFFENSE RECOVERED FUMBLE FOR TOUCHDOWN"),
        (12, "TURNOVER ON DOWNS"),
        (13, "END OF HALF"),
        (14, "END OF SECOND HALF"),
        (15, "END OF OVERTIME"),
        (16, "SAFETY"),
        (17, "OTHER"),
        (18, "BLOCKED FG TD"),
        (19, "BLOCKED FG")
        
    )
    driveResult = models.SmallIntegerField(choices = driveResultTypes, default = 4)
    startOfDriveYardLine = models.SmallIntegerField(null = True, blank = True)
    endOfDriveYardLine = models.SmallIntegerField(null = True, blank = True)
    numberOffensivePlays = models.SmallIntegerField(null = True, blank = True)
    timeElapsedInSeconds = models.SmallIntegerField(null = True, blank = True)
    reachedRedZone = models.BooleanField()

class playByPlay(models.Model):
    nflMatch = models.ForeignKey(nflMatch, on_delete = models.CASCADE)
    teamOnOffense = models.ForeignKey(nflTeam, on_delete = models.CASCADE)
    driveOfPlay = models.ForeignKey(driveOfPlay, on_delete = models.CASCADE)
    espnId = models.BigIntegerField(unique = True, blank = True, null = True)
    playTypes = (
        (1, "RUSH"),
        (2, "COMPLETED PASS"),
        (3, "INCOMPLETE PASS"),
        (4, "SACK"),
        (5, "PAT KICK MADE"),
        (6, "PAT KICK MISSED"),
        (7, "2PT CONVERSION SUCCESS RUSH"),
        (8, "2PT CONVERSION SUCCESS PASS"),
        (9, "2PT CONVERSION FAILED RUSH"),
        (10, "2PT CONVERSION FAILED PASS"),
        (11, "2PT CONVERSION SUCCESS OTHER"),
        (12, "2PT CONVERSION FAILED OTHER"),
        (13, "FG KICK"),
        (14, "FG KICK MISSED"),
        (15, "INTERCEPTION"),
        (16, "INTERCEPTION RETURN TOUCHDOWN"),
        (17, "OFFENSIVE FUMBLE RECOVERY"),
        (18, "OFFENSIVE FUMBLE RECOVERY TOUCHDOWN"),
        (19, "DEFENSIVE FUMBLE RECOVERY"),
        (20, "DEFENSIVE FUMBLE RECOVERY TOUCHDOWN"),
        (21, "QB FUMBLE (UNCLEAR TYPE) - DEFENSIVE RECOVERY"),
        (22, "QB FUMBLE (UNCLEAR TYPE) - OFFENSIVE RECOVERY"),
        (23, "SAFETY"),
        (24, "PUNT"),
        (25, "PUNT BLOCKED"),
        (26, "PUNT MUFFED PUNTING TEAM RECOVERY"),
        (27, "PUNT MUFFED RECEIVING TEAM RECOVERY"),
        (28, "KICKOFF"),
        (29, "KICKOFF RECOVERY KICKING TEAM"),
        (30, "KNEEL"),
        (31, "SPIKE"),
        (32, "NO PLAY/BLOWN DEAD"),
        (33, "TIMEOUT"),
        (34, "OFFICIAL TIMEOUT"),
        (35, "END PERIOD"),
        (36, "TWO MINUTE WARNING"),
        (37, "END OF HALF"),
        (38, "END OF GAME"),
        (39, "END OF REGULATION"),
        (40, "OTHER"),
        (41, "FG KICK BLOCKED")

    )
    playType = models.SmallIntegerField(choices = playTypes, default = 1)
    playDescription = models.CharField(max_length = 800, null = True, blank = True)
    yardsFromEndzone = models.SmallIntegerField(null = True, blank = True)
    yardsOnPlay = models.SmallIntegerField(null = True, blank = True)
    playDown = models.SmallIntegerField(validators = [MinValueValidator(0), MaxValueValidator(4)], null = True, blank = True)
    distanceTilFirstDown = models.SmallIntegerField(null = True, blank = True)
    # Where a run or pass went, read out of the play description ("left guard", "deep middle").
    playDirections = (
        (1, "LEFT END"),
        (2, "LEFT TACKLE"),
        (3, "LEFT GUARD"),
        (4, "UP THE MIDDLE"),
        (5, "RIGHT GUARD"),
        (6, "RIGHT TACKLE"),
        (7, "RIGHT END"),
        (11, "SHORT LEFT"),
        (12, "SHORT MIDDLE"),
        (13, "SHORT RIGHT"),
        (14, "DEEP LEFT"),
        (15, "DEEP MIDDLE"),
        (16, "DEEP RIGHT"),
    )
    runDirections = [1, 2, 3, 4, 5, 6, 7]
    passDirections = [11, 12, 13, 14, 15, 16]
    playDirection = models.SmallIntegerField(choices = playDirections, null = True, blank = True)
    # rusher = models.ManyToManyField(player, blank = True, related_name = 'ballCarrier')
    # passer = models.ManyToManyField(player, blank = True, related_name = 'passer')
    # reciever = models.ManyToManyField(player, blank = True, related_name = 'receiver')
    # kickReciever = models.ManyToManyField(player, blank = True, related_name = 'kickReceiver')
    turnover = models.BooleanField()
    penaltyOnPlay = models.BooleanField()
    penaltyIsOnOffense = models.BooleanField(null = True, blank = True)
    yardsGainedOrLostOnPenalty = models.SmallIntegerField(null = True, blank = True)
    scoringPlay = models.BooleanField()
    offenseScored = models.BooleanField(null = True, blank = True)
    pointsScored = models.SmallIntegerField(null = True, blank = True)
    quarter = models.CharField(max_length = 5, null=True, blank=True)
    displayClockTime = models.CharField(max_length = 5, null=True, blank=True)
    secondsRemainingInPeriod = models.SmallIntegerField(null=True, blank=True)
    sequenceNumber = models.IntegerField(null=True, blank=True)

    # Kicks, punts, returns and clock stoppages never have a run/pass direction.
    directionlessPlayTypes = [5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 24, 25, 26, 27, 28, 29, 33, 34, 35, 36, 37, 38, 39, 41]
    directionPattern = re.compile(r'\b(' + '|'.join(label.lower() for value, label in playDirections) + r')\b')

    @staticmethod
    def directionFromDescription(playType, description):
        """
        The first direction phrase in the description is the play itself - later
        ones belong to two-point tries, penalties or replay notes.
        """
        if playType in playByPlay.directionlessPlayTypes or not description:
            return None
        found = playByPlay.directionPattern.search(description)
        if found == None:
            return None
        return next(value for value, label in playByPlay.playDirections if label.lower() == found.group(1))


#-------Player Models-------#

class player(models.Model):
    espnId = models.IntegerField(unique = True)
    name = models.CharField(max_length = 60, default = "-")
    firstSeason = models.SmallIntegerField(default = "2000")
    lastSeason = models.SmallIntegerField(null = True, blank = True)
    team = models.ForeignKey(nflTeam, on_delete = models.CASCADE, null = True, blank = True)
    playerHeightInches = models.SmallIntegerField(default = 60)
    playerWeightPounds = models.SmallIntegerField(default = 100)
    playerPositions = (
        (1, "QB"),
        (2, "WR"),
        (3, "TE"),
        (4, "RB"),
        (5, "FB"),
        (6, "O-Line"),
        (7, "D-Line"),
        (8, "LB"),
        (9, "CB"),
        (10, "S"),
        (11, "K"),
        (12, "P"),
        (13, "Other")
    )
    playerPosition = models.SmallIntegerField(choices = playerPositions, default = 13)
    starPlayer = models.BooleanField(default = False)
    currentlyHavingBigImpact = models.BooleanField(default = False)
    isStarter = models.BooleanField(default = False)
    positionCategories = (
        (1, "Offense"),
        (2, "Defense"),
        (3, "Special Teams"),
        (4, "Undefined")
    )
    sideOfBall = models.SmallIntegerField(choices = positionCategories, default = 4)
    # Pro Football Reference id (e.g. "AltxJo01"). The nflverse snap counts identify
    # players by this, so it is cached here once a player has been matched.
    pfrId = models.CharField(max_length = 12, unique = True, null = True, blank = True)

class playerTeamTenure(models.Model):
    player = models.ForeignKey(player, on_delete = models.CASCADE)
    team = models.ForeignKey(nflTeam, on_delete = models.CASCADE, null = True, blank = True)
    startDate = models.DateTimeField(null = True, blank = True)
    endDate = models.DateTimeField(null = True, blank = True)

class playerMatchPerformance(models.Model):
    nflMatch = models.ForeignKey(nflMatch, on_delete = models.CASCADE, null = True, blank = True)
    team = models.ForeignKey(nflTeam, on_delete = models.CASCADE)
    player = models.ForeignKey(player, on_delete=models.CASCADE, null = True, blank = True)
    playerPositions = (
        (1, "QB"),
        (2, "WR"),
        (3, "TE"),
        (4, "RB"),
        (5, "FB"),
        (6, "O-Line"),
        (7, "D-Line"),
        (8, "LB"),
        (9, "CB"),
        (10, "S")
    )
    position = models.SmallIntegerField(choices = playerPositions, default = 1)
    starter = models.BooleanField(default = False)

    class Meta:
        abstract = True

class playerMatchOffense(playerMatchPerformance, models.Model):
    rushingYards = models.SmallIntegerField()
    receivingYards = models.SmallIntegerField()
    passingYards = models.SmallIntegerField()
    rushingTDScored = models.PositiveSmallIntegerField()
    receivingTDScored = models.PositiveSmallIntegerField()
    passingTDScored = models.PositiveSmallIntegerField()

class playerMatchDefense(playerMatchPerformance, models.Model):
    tackles = models.SmallIntegerField()
    tacklesForALoss = models.SmallIntegerField()
    sacks = models.SmallIntegerField()
    forcedFumbles = models.SmallIntegerField()
    recoveredFumbles = models.SmallIntegerField()
    interceptions = models.SmallIntegerField()

# How much a player was on the field and used in a match, one row per player per match.
# Snap counts come from the nflverse snap_counts release; the percentages are of the
# team's snaps for that phase. Targets come from a separate source and stay null until
# that is pulled.
class playerMatchUsage(models.Model):
    nflMatch = models.ForeignKey(nflMatch, on_delete = models.CASCADE)
    team = models.ForeignKey(nflTeam, on_delete = models.CASCADE)
    player = models.ForeignKey(player, on_delete = models.CASCADE)
    offenseSnaps = models.PositiveSmallIntegerField(null = True, blank = True)
    offenseSnapPct = models.DecimalField(max_digits = 5, decimal_places = 1, null = True, blank = True)
    defenseSnaps = models.PositiveSmallIntegerField(null = True, blank = True)
    defenseSnapPct = models.DecimalField(max_digits = 5, decimal_places = 1, null = True, blank = True)
    specialTeamsSnaps = models.PositiveSmallIntegerField(null = True, blank = True)
    specialTeamsSnapPct = models.DecimalField(max_digits = 5, decimal_places = 1, null = True, blank = True)
    targets = models.PositiveSmallIntegerField(null = True, blank = True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields = ['player', 'nflMatch'], name = 'unique_player_match_usage')
        ]

class matchDepthChartEntry(models.Model):
    # One line of a team's ESPN depth chart as it stood just before a match (see
    # depthCharts.py): receivers and backs only. rank 1 at WR is WR1, 2 is WR2.
    nflMatch    = models.ForeignKey(nflMatch, on_delete = models.CASCADE)
    team        = models.ForeignKey(nflTeam, on_delete = models.CASCADE)
    player      = models.ForeignKey(player, on_delete = models.CASCADE)
    position    = models.CharField(max_length = 4)
    rank        = models.PositiveSmallIntegerField()
    # When the chart was saved; the last one before kickoff.
    chartTime   = models.DateTimeField()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields = ['nflMatch', 'team', 'position', 'rank'], name = 'unique_match_depth_chart_spot')
        ]

class playerWeekStatus(models.Model):
    player = models.ForeignKey(player, on_delete = models.CASCADE)
    team = models.ForeignKey(nflTeam, on_delete = models.CASCADE, null = True, blank = True)
    weekOfSeason = models.SmallIntegerField(validators = [MinValueValidator(-4), MaxValueValidator(22)])
    yearOfSeason = models.SmallIntegerField(validators = [MinValueValidator(2002)])
    reportDate = models.DateField(null = True, blank = True)
    playerStatuses = (
        (1, "Available"),
        (2, "Questionable"),
        (3, "Doubtful"),
        (4, "Out"),
        (5, "Out For Season"),
        (6, "IR")
    )
    playerStatus = models.SmallIntegerField(choices = playerStatuses, default = 1)

    # The statuses that mean the player sits out. Doubtful players almost never
    # play, so they count. Questionable players usually do, so they don't.
    outStatuses = (3, 4, 5, 6)

    def isOut(self):
        return self.playerStatus in self.outStatuses

    class Meta:
        indexes = [
            models.Index(fields=['yearOfSeason'], name = 'season_index'),
            models.Index(fields=['weekOfSeason'], name = 'week_index'),
            models.Index(fields=['player'], name = 'player_index'),
            models.Index(fields=['team'], name = 'team_index')
        ]

class playerInjuryReport(models.Model):
    # ESPN's injury report entry for a player going into a given week. The status
    # is also in playerWeekStatus, but those rows don't say what the injury is or
    # when the player is due back. The injury pull keeps one row per player per
    # week, overwritten with the latest report, so it is the final word for the week.
    player = models.ForeignKey(player, on_delete = models.CASCADE)
    team = models.ForeignKey(nflTeam, on_delete = models.CASCADE)
    weekOfSeason = models.SmallIntegerField(validators = [MinValueValidator(-4), MaxValueValidator(22)])
    yearOfSeason = models.SmallIntegerField(validators = [MinValueValidator(2002)])
    espnInjuryId = models.CharField(max_length = 20, default = "", blank = True)
    # ESPN's wording: "Questionable", "Doubtful", "Out", "Injured Reserve", or
    # "Active" once a player on the report has been cleared.
    status = models.CharField(max_length = 40)
    injuryType = models.CharField(max_length = 40, default = "", blank = True)       # "Knee"
    injuryLocation = models.CharField(max_length = 40, default = "", blank = True)   # "Leg"
    injuryDetail = models.CharField(max_length = 40, default = "", blank = True)     # "Sprain"
    injurySide = models.CharField(max_length = 20, default = "", blank = True)       # "Left"
    returnDate = models.DateField(null = True, blank = True)
    shortComment = models.TextField(default = "", blank = True)
    longComment = models.TextField(default = "", blank = True)
    # When ESPN last changed the entry, as opposed to when we last pulled it.
    reportedAt = models.DateTimeField(null = True, blank = True)
    updatedAt = models.DateTimeField(auto_now = True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields = ['player', 'yearOfSeason', 'weekOfSeason'], name = 'unique_player_week_injury_report')
        ]
        indexes = [
            models.Index(fields = ['team', 'yearOfSeason', 'weekOfSeason'], name = 'injury_report_team_week_idx'),
        ]

    @property
    def injuryDescription(self):
        # "Ankle - Sprain (Left)", minus whatever ESPN left as "Not Specified".
        specified = lambda value: value if value != "Not Specified" else ""
        description = " \u2013 ".join(part for part in [specified(self.injuryType), specified(self.injuryDetail)] if part)
        if description and specified(self.injurySide):
            description += " (" + self.injurySide + ")"
        return description

class playerPlayParticipant(models.Model):
    play = models.ForeignKey(playByPlay, on_delete = models.CASCADE)
    player = models.ForeignKey(player, on_delete = models.CASCADE)
    currentTenure = models.ForeignKey(playerTeamTenure, on_delete = models.CASCADE, blank = True, null = True)
    playerRoles = (
        (1, "passer"),
        (2, "rusher"),
        (3, "receiver"),
        (4, "returner"),
        (5, "kicker"), 
        (6, "punter"),
        (7, "sackedby"),
        (8, "tackledby"),
        (9, "tackle_assistedby"),
        (10, "interceptedby"),
        (11, "fumbledby"),
        (12, "forcedby"), 
        (13, "recoveredby"),
        (14, "penalized"),
        (20, "other")
    )
    playerRole = models.SmallIntegerField(choices = playerRoles, default = 1)
    playerPositions = (
        (1, "passer"),
        (2, "rusher"),
        (3, "receiver"),
        (4, "returner"),
        (5, "kicker"), 
        (6, "punter"),
        (7, "defender"),
    )
    playerPosition = models.SmallIntegerField(choices = playerPositions, default = 1)
    
    class Meta:
        abstract = True

class passerStatSplit(playerPlayParticipant):
    passingYards = models.SmallIntegerField(blank = True, null = True)
    interception = models.BooleanField(default = False)
    fumble = models.BooleanField(default = False)
    fumbleLost = models.BooleanField(default = False)
    passingTdScored = models.BooleanField(default = False)

class rusherStatSplit(playerPlayParticipant):
    rushingYards = models.SmallIntegerField(blank = True, null = True)
    fumble = models.BooleanField(default = False)
    fumbleLost = models.BooleanField(default = False)
    rushingTdScored = models.BooleanField(default = False)

class receiverStatSplit(playerPlayParticipant):
    receivingYards = models.SmallIntegerField(blank = True, null = True)
    yardsAfterCatch = models.SmallIntegerField(blank = True, null = True) 
    fumble = models.BooleanField(default = False)
    fumbleLost = models.BooleanField(default = False)
    receivingTdScored = models.BooleanField(default = False)

class returnerStatSplit(playerPlayParticipant):
    returnYards = models.SmallIntegerField(blank = True, null = True)
    fumble = models.BooleanField(default = False)
    fumbleLost = models.BooleanField(default = False)
    returnTypes = (
        (1, "kickoff"),
        (2, "punt"),
        (3, "fieldGoal"),
        (4, "interception"),
        (5, "fumbleRecovery"),
    )
    returnType = models.SmallIntegerField(choices = returnTypes, default = 1)

class kickerFgStatSplit(playerPlayParticipant):
    isPointAfterAttempt = models.BooleanField(default = False)
    attemptDistance = models.SmallIntegerField(blank = True, null = True)
    kickMade = models.BooleanField(default = False)

class punterStatSplit(playerPlayParticipant):
    puntYards = models.SmallIntegerField(blank = True, null = True)
    isTouchBack = models.BooleanField(default = False)

class defenderStatSplit(playerPlayParticipant):
    tackle = models.SmallIntegerField(blank = True, null = True)
    soloTackle = models.BooleanField(default = False)
    sack = models.BooleanField(default = False)
    tackleForLoss = models.BooleanField(default = False)
    intercepted = models.BooleanField(default = False)
    fumbleForced = models.BooleanField(default = False)
    fumbleRecovered = models.BooleanField(default = False)
    passDefended = models.BooleanField(default = False)
    hitOpposingQB = models.BooleanField(default = False)

class penalizedStatSplit(playerPlayParticipant):
    penaltyYards = models.SmallIntegerField(blank = True, null = True)
    
#-------Odds Models-------#

class nflMatchOdds(models.Model):
    nflMatch                            = models.ForeignKey(nflMatch, on_delete = models.CASCADE)
    matchLineHomeTeam_Open              = models.DecimalField(max_digits = 5, decimal_places = 1, null = True, blank = True)
    overUnderLine_Open                  = models.DecimalField(max_digits = 5, decimal_places = 1, null = True, blank = True)
    homeTeamMoneyLine_Open              = models.SmallIntegerField(null = True, blank = True)
    awayTeamMoneyLine_Open              = models.SmallIntegerField(null = True, blank = True)
    openOddsDate                        = models.DateTimeField(null = True, blank = True)
    matchLineHomeTeam                   = models.DecimalField(max_digits = 5, decimal_places = 1, null = True, blank = True)
    overUnderLine                       = models.DecimalField(max_digits = 5, decimal_places = 1, null = True, blank = True)
    homeTeamMoneyLine                   = models.SmallIntegerField(null = True, blank = True)
    awayTeamMoneyLine                   = models.SmallIntegerField(null = True, blank = True)

class nflMatchLineSnapshot(models.Model):
    # Where a match's spread and total stood at one point, for the line movement shown
    # on the Weekly Summary page (see crudLogic.recordLineSnapshots). nflMatch only
    # holds the latest line, which each pull overwrites.
    #   open:  the sportsbook's opening line, from ESPN. One per match.
    #   pull:  the line when a game pull fetched it, before kickoff. One per pull.
    #   close: the line at kickoff, from ESPN. One per match.
    # ESPN only has opening and closing lines from 2024 on.
    KIND_CHOICES = (
        ("open", "Open"),
        ("pull", "Pull"),
        ("close", "Close"),
    )
    nflMatch    = models.ForeignKey(nflMatch, on_delete = models.CASCADE, related_name = "lineSnapshots")
    kind        = models.CharField(max_length = 5, choices = KIND_CHOICES)
    # The home team's spread, like nflMatch.matchLineHomeTeam.
    spread      = models.DecimalField(max_digits = 5, decimal_places = 1, null = True, blank = True)
    total       = models.DecimalField(max_digits = 5, decimal_places = 1, null = True, blank = True)
    sportsbook  = models.CharField(max_length = 60, blank = True, default = "")
    # When we recorded it. ESPN doesn't say when a line opened, so for an open row
    # this is the first pull that saw it.
    recordedAt  = models.DateTimeField()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields = ['nflMatch', 'kind'], condition = ~models.Q(kind = 'pull'), name = 'unique_open_close_line_snapshot')
        ]
        indexes = [
            models.Index(fields = ['nflMatch', 'recordedAt'], name = 'line_snapshot_match_idx'),
        ]

class playerPropLine(models.Model):
    # A sportsbook's main over/under line on one player stat for one match, from the
    # prop bets in ESPN's odds feed (see propLines.py). One row per player, match,
    # sportsbook and prop type, overwritten by each pull, so for a finished match it
    # holds the closing line. Only full-game over/unders are kept; milestone ladders,
    # touchdown scorer props and 1st half/quarter lines are left out.
    nflMatch        = models.ForeignKey(nflMatch, on_delete = models.CASCADE)
    player          = models.ForeignKey(player, on_delete = models.CASCADE)
    # ESPN's provider id and name: 100 is DraftKings (2026 on), 58 is ESPN BET (2024-25).
    espnProviderId  = models.SmallIntegerField()
    sportsbook      = models.CharField(max_length = 40)
    # ESPN's prop type id and name, e.g. 13, "Receiving Yards". The ids are the same
    # across sportsbooks and seasons.
    propTypeId      = models.SmallIntegerField()
    propType        = models.CharField(max_length = 60)
    # Two decimal places because sacks are offered at lines like 0.25.
    line            = models.DecimalField(max_digits = 6, decimal_places = 2)
    openLine        = models.DecimalField(max_digits = 6, decimal_places = 2, null = True, blank = True)
    # American odds. ESPN's DraftKings props carry the line but no odds, so these are
    # null from 2026 on; treat the line as -110 both ways.
    overOdds        = models.SmallIntegerField(null = True, blank = True)
    underOdds       = models.SmallIntegerField(null = True, blank = True)
    # When the sportsbook last moved the prop, as opposed to when we last pulled it.
    lastUpdated     = models.DateTimeField(null = True, blank = True)
    updatedAt       = models.DateTimeField(auto_now = True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields = ['nflMatch', 'player', 'espnProviderId', 'propTypeId'], name = 'unique_player_prop_line')
        ]
        indexes = [
            models.Index(fields = ['player', 'propTypeId'], name = 'prop_line_player_type_idx'),
        ]

#-------Betting Model Results-------#

class bettingModelResult(models.Model):
    # Cached output of a betting model (v1 / v1.5 / v2 / v3) for one match, so the
    # model and yearly summary pages don't recompute every game on each load.
    # Only completed matches are stored; see businessLogic.getModelResultsForMatches.
    nflMatch        = models.ForeignKey(nflMatch, on_delete = models.CASCADE)
    modelVersions = (
        ("v1", "V1.0"),
        ("v1.5", "V1.5"),
        ("v2", "V2.0"),
        ("v3", "V3.0"),
    )
    modelVersion        = models.CharField(max_length = 5, choices = modelVersions)
    movingAverageWeeks  = models.SmallIntegerField(default = 0)
    yearOfSeason        = models.SmallIntegerField(validators = [MinValueValidator(2002)])
    weekOfSeason        = models.SmallIntegerField(validators = [MinValueValidator(-4), MaxValueValidator(22)])
    computedAt          = models.DateTimeField(auto_now = True)

    team1Name   = models.CharField(max_length = 3)
    team2Name   = models.CharField(max_length = 3)

    previousWeekNotFinished = models.BooleanField(default = False)
    emptyModel              = models.BooleanField(default = False)
    gameCompleted           = models.BooleanField(default = False)

    #model inputs
    team1TotalOffensiveYardsPerGame     = models.FloatField(default = 0)
    team1TotalYardsPerPoint             = models.FloatField(default = 0)
    team1TotalDefensiveYardsPerGame     = models.FloatField(default = 0)
    team1TotalDefensiveYardsPerPoint    = models.FloatField(default = 0)
    team2TotalOffensiveYardsPerGame     = models.FloatField(default = 0)
    team2TotalYardsPerPoint             = models.FloatField(default = 0)
    team2TotalDefensiveYardsPerGame     = models.FloatField(default = 0)
    team2TotalDefensiveYardsPerPoint    = models.FloatField(default = 0)

    #model outputs
    team1ExpectedYardsPerGame   = models.FloatField(default = 0)
    team1ExpectedYardsPerPoint  = models.FloatField(default = 0)
    team2ExpectedYardsPerGame   = models.FloatField(default = 0)
    team2ExpectedYardsPerPoint  = models.FloatField(default = 0)
    team1CalculatedPoints       = models.FloatField(default = 0)
    team2CalculatedPoints       = models.FloatField(default = 0)
    calculatedSpread            = models.FloatField(default = 0)
    calculatedTotal             = models.FloatField(default = 0)

    #v1 supplementary stats (not produced by v2)
    homeTeamExplosiveRush           = models.SmallIntegerField(null = True, blank = True)
    homeTeamExplosiveRecs           = models.SmallIntegerField(null = True, blank = True)
    awayTeamExplosiveRush           = models.SmallIntegerField(null = True, blank = True)
    awayTeamExplosiveRecs           = models.SmallIntegerField(null = True, blank = True)
    homeTeamExplosiveRushAllowed    = models.SmallIntegerField(null = True, blank = True)
    homeTeamExplosiveRecsAllowed    = models.SmallIntegerField(null = True, blank = True)
    awayTeamExplosiveRushAllowed    = models.SmallIntegerField(null = True, blank = True)
    awayTeamExplosiveRecsAllowed    = models.SmallIntegerField(null = True, blank = True)
    homeTeamTurnoverDiff            = models.SmallIntegerField(null = True, blank = True)
    awayTeamTurnoverDiff            = models.SmallIntegerField(null = True, blank = True)

    #v2 drive stats
    avg_t1_OffenseDrives            = models.FloatField(null = True, blank = True)
    avg_t1_DrivesRedZone            = models.FloatField(null = True, blank = True)
    avg_t1_RedZoneConv              = models.FloatField(null = True, blank = True)
    avg_t1_OpponentDrives           = models.FloatField(null = True, blank = True)
    avg_t1_OpponentDrivesRedZone    = models.FloatField(null = True, blank = True)
    avg_t1_OpponentRedZoneConv      = models.FloatField(null = True, blank = True)
    avg_t2_OffenseDrives            = models.FloatField(null = True, blank = True)
    avg_t2_DrivesRedZone            = models.FloatField(null = True, blank = True)
    avg_t2_RedZoneConv              = models.FloatField(null = True, blank = True)
    avg_t2_OpponentDrives           = models.FloatField(null = True, blank = True)
    avg_t2_OpponentDrivesRedZone    = models.FloatField(null = True, blank = True)
    avg_t2_OpponentRedZoneConv      = models.FloatField(null = True, blank = True)
    expected_t1_OffenseDrives       = models.FloatField(null = True, blank = True)
    expected_t1_DrivesRedZone       = models.FloatField(null = True, blank = True)
    expected_t1_RedZoneConv         = models.FloatField(null = True, blank = True)
    expected_t2_OffenseDrives       = models.FloatField(null = True, blank = True)
    expected_t2_DrivesRedZone       = models.FloatField(null = True, blank = True)
    expected_t2_RedZoneConv         = models.FloatField(null = True, blank = True)
    expected_points_from_drives_t1  = models.FloatField(null = True, blank = True)
    expected_points_from_drives_t2  = models.FloatField(null = True, blank = True)
    actual_t1_OffenseDrives         = models.SmallIntegerField(null = True, blank = True)
    actual_t1_DrivesRedZone         = models.SmallIntegerField(null = True, blank = True)
    actual_t1_RedZoneConv           = models.SmallIntegerField(null = True, blank = True)
    actual_t2_OffenseDrives         = models.SmallIntegerField(null = True, blank = True)
    actual_t2_DrivesRedZone         = models.SmallIntegerField(null = True, blank = True)
    actual_t2_RedZoneConv           = models.SmallIntegerField(null = True, blank = True)

    #actual result
    team1ActualYards    = models.SmallIntegerField(null = True, blank = True)
    team2ActualYards    = models.SmallIntegerField(null = True, blank = True)
    team1ActualPoints   = models.SmallIntegerField(null = True, blank = True)
    team2ActualPoints   = models.SmallIntegerField(null = True, blank = True)
    actualSpread        = models.SmallIntegerField(null = True, blank = True)
    actualTotal         = models.SmallIntegerField(null = True, blank = True)

    #bets
    bookProvidedSpread      = models.DecimalField(max_digits = 5, decimal_places = 1, null = True, blank = True)
    bookProvidedTotal       = models.DecimalField(max_digits = 5, decimal_places = 1, null = True, blank = True)
    overUnderBet            = models.CharField(max_length = 10, default = "")
    overUnderBetIsCorrect   = models.CharField(max_length = 5, default = "None")
    lineBet                 = models.CharField(max_length = 20, default = "")
    lineBetIsCorrect        = models.CharField(max_length = 5, default = "None")

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['nflMatch', 'modelVersion', 'movingAverageWeeks'], name="UniqueModelResultPerMatch")
        ]
        indexes = [
            models.Index(fields=['yearOfSeason', 'weekOfSeason'], name = 'model_result_season_week_idx'),
        ]


class chosenStartingQuarterback(models.Model):
    # The quarterback picked by hand as a team's starter for a game that hasn't
    # been played, so betting model V3 rates the team with him instead of assuming
    # whoever started its last game. Ignored once the game has been played.
    team            = models.ForeignKey(nflTeam, on_delete = models.CASCADE)
    player          = models.ForeignKey(player, on_delete = models.CASCADE)
    yearOfSeason    = models.SmallIntegerField(validators = [MinValueValidator(2002)])
    weekOfSeason    = models.SmallIntegerField(validators = [MinValueValidator(-4), MaxValueValidator(22)])
    updatedAt       = models.DateTimeField(auto_now = True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields = ['team', 'yearOfSeason', 'weekOfSeason'], name = 'unique_chosen_quarterback_per_team_week')
        ]


#-------Background Job Models-------#

class availabilityJob(models.Model):
    # Tracks a player-availability pull that runs in a background thread so the
    # web request can return immediately instead of blocking (and getting killed
    # by the host's web-worker time limit) while ESPN rosters are fetched.
    jobStatuses = (
        ("pending", "Pending"),
        ("running", "Running"),
        ("done", "Done"),
        ("error", "Error"),
    )
    status      = models.CharField(max_length = 10, choices = jobStatuses, default = "pending")
    season      = models.CharField(max_length = 8)
    week        = models.CharField(max_length = 8)
    team        = models.CharField(max_length = 8)
    progress    = models.CharField(max_length = 60, default = "")
    result      = models.TextField(null = True, blank = True)
    error       = models.TextField(null = True, blank = True)
    createdAt   = models.DateTimeField(auto_now_add = True)
    updatedAt   = models.DateTimeField(auto_now = True)
