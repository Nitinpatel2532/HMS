from django.urls import path

from . import views

urlpatterns = [
    path("demo/", views.DemoInfoView.as_view(), name="demo-info"),
    path("demo/login/", views.DemoLoginView.as_view(), name="demo-login"),
]
