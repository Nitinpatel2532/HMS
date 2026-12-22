from django.urls import path

from .views import PublicStatsView, SummaryView

urlpatterns = [
    path("analytics/", SummaryView.as_view(), name="analytics-summary"),
    path("public-stats/", PublicStatsView.as_view(), name="public-stats"),
]
