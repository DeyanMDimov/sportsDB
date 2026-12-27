from django.urls import path
from django.conf.urls import include
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('getGames/', views.getData, name='getgames'),
    path('loadModel/', views.loadModel, {'target': 'showModel'}, name="showModel"),
    path('loadModelSummary/', views.loadModel, {'target': 'showSummary'}, name="modelSummary"),
    path('fullTeamStats/', views.fullTeamStats, name="fullTeamStats"),
    path('teamCharts/', views.teamCharts, name="teamCharts"),
    path('loadYearlySummary/', views.loadModelYear, name="loadModelYear"),
    path('setStartingQuarterback/', views.setStartingQuarterback, name="setStartingQuarterback"),
    path('individualStat/', views.viewIndividualStat, name="individualStat"),
    path('players/', views.getPlayers, name="getPlayers"),
    path('plays/', views.getPlays, name="getPlays"),
    path('touchdowns/', views.getTouchdowns, name="getTouchdowns"),
    path('touchdowns-mp/', views.predictTouchdowns, name="predictTouchdowns"),
    path('touchdowns-week/', views.getTouchdownsByWeek, name="getTouchdownsByWeek"),
    path('matchup/', views.getMatchup, name="getMatchup"),
    path('props/', views.getProps, name="getProps"),
    path('ajax/playerSignificance/', views.playerSignificance, name="playerSignificance"),
    path('ajax/getInjuryStatus/', views.getInjuryStatus, name="getInjuryStatus"),
    path('ajax/availabilityPullStep/', views.availabilityPullStep, name="availabilityPullStep"),
    path('ajax/rosterPullStep/', views.rosterPullStep, name="rosterPullStep"),
    path('ajax/gamePullWeek/', views.gamePullWeek, name="gamePullWeek"),
    path('ajax/gamePullStep/', views.gamePullStep, name="gamePullStep"),
    path('ajax/propPullGames/', views.propPullGames, name="propPullGames"),
    path('ajax/propPullStep/', views.propPullStep, name="propPullStep"),
    path('ajax/performancePlayerOptions/', views.performancePlayerOptions, name="performancePlayerOptions")
]