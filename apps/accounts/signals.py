"""Signals for automatically provisioning business profiles."""

from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.accounts.models import BusinessProfile


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def ensure_business_profile(sender, instance, created: bool, **kwargs) -> None:
    """Create a default BusinessProfile whenever a new user is created."""
    if created:
        BusinessProfile.objects.get_or_create(
            user=instance,
            defaults={"business_name": f"{instance.username}'s Shop"},
        )
