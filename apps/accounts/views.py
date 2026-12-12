"""Views for user authentication and business settings."""

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView, UpdateView

from apps.accounts.forms import BusinessProfileForm, LoginForm, RegisterForm
from apps.accounts.models import BusinessProfile


class UserLoginView(LoginView):
    """Log in an existing user."""

    template_name = "accounts/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True


class UserLogoutView(LogoutView):
    """Log out the current user via POST."""

    next_page = reverse_lazy("accounts:login")


class UserRegisterView(CreateView):
    """Register a new business owner account and log them in."""

    template_name = "accounts/register.html"
    form_class = RegisterForm
    success_url = reverse_lazy("dashboard:index")

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("dashboard:index")
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        user = form.save()
        login(self.request, user)
        messages.success(self.request, "Welcome to Inventra! Your shop workspace is ready.")
        return redirect(self.success_url)


class BusinessProfileUpdateView(LoginRequiredMixin, UpdateView):
    """Allow the logged-in owner to configure shop name and currency."""

    model = BusinessProfile
    form_class = BusinessProfileForm
    template_name = "accounts/settings.html"
    success_url = reverse_lazy("accounts:settings")

    def get_object(self, queryset=None):
        profile, _ = BusinessProfile.objects.get_or_create(user=self.request.user)
        return profile

    def form_valid(self, form):
        messages.success(self.request, "Business settings updated.")
        return super().form_valid(form)
