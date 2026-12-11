from django.urls import path

from planner.views import (
    user_api,
    team_api,
    board_api
)

urlpatterns = [
    path("users/<str:operation>/", user_api),
    path("teams/<str:operation>/", team_api),
    path("boards/<str:operation>/", board_api),
]