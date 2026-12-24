from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import STUDIO_PALETTE, StudioProfile


@receiver(post_save, sender=User)
def ensure_studio_profile(sender, instance, created, **kwargs):
    """Automatically create a StudioProfile when a new User registers."""
    if created:
        color = STUDIO_PALETTE[instance.id % len(STUDIO_PALETTE)]
        StudioProfile.objects.create(
            user=instance,
            display_name=instance.get_full_name() or instance.username,
            avatar_color=color,
        )
    else:
        StudioProfile.objects.get_or_create(user=instance)
