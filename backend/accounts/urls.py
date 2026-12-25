from django.urls import path

from . import views

urlpatterns = [
    path("health", views.health),
    path("config", views.config),
    path("auth/firebase", views.login_firebase),
    path("auth/test", views.login_test),
    path("auth/logout", views.logout),
    path("me", views.me),
]
