"""Shared helpers and view mixins for Inventra apps."""

from django.contrib.auth.mixins import LoginRequiredMixin


class OwnerScopedMixin(LoginRequiredMixin):
    """Enforce authentication and restrict querysets to the logged-in owner."""

    owner_field = "owner"

    def get_queryset(self):
        queryset = super().get_queryset()
        return queryset.filter(**{self.owner_field: self.request.user})
