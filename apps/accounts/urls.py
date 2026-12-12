"""URL routes for accounts app."""

from django.urls import path

from apps.accounts.views import (
    BusinessProfileUpdateView,
    UserLoginView,
    UserLogoutView,
    UserRegisterView,
)

app_name = "accounts"

urlpatterns = [
    path("login/", UserLoginView.as_view(), name="login"),
    path("logout/", UserLogoutView.as_view(), name="logout"),
    path("register/", UserRegisterView.as_view(), name="register"),
    path("settings/", BusinessProfileUpdateView.as_view(), name="settings"),
]
