"""Shared helpers and view mixins for Inventra apps."""

from datetime import date

from django.contrib.auth.mixins import LoginRequiredMixin


def parse_iso_date(raw: str | None) -> date | None:
    """Parse an optional YYYY-MM-DD string, returning None if blank or malformed."""
    if not raw:
        return None
    try:
        return date.fromisoformat(raw.strip())
    except ValueError:
        return None


def normalize_date_range(
    date_from: date | None,
    date_to: date | None,
) -> tuple[date | None, date | None]:
    """Ensure date_from <= date_to when both bounds are provided."""
    if date_from and date_to and date_from > date_to:
        return date_to, date_from
    return date_from, date_to


class OwnerScopedMixin(LoginRequiredMixin):
    """Enforce authentication and restrict querysets to the logged-in owner."""

    owner_field = "owner"

    def get_queryset(self):
        queryset = super().get_queryset()
        return queryset.filter(**{self.owner_field: self.request.user})
