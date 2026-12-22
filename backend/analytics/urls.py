from django.urls import path

from .views import SummaryView

urlpatterns = [path("analytics/", SummaryView.as_view(), name="analytics-summary")]
