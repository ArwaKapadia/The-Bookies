from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from .models import Profile

@receiver(post_save, sender=User)
def create_or_update_user_profile(sender, instance, created, **kwargs):
    # If a new user is created
    if created:
        if instance.is_superuser:
            Profile.objects.create(user=instance, user_type="ADMIN")
        else:
            Profile.objects.create(user=instance)
    else:
        # Update profile if superuser status changes
        if instance.is_superuser and instance.profile.user_type != "ADMIN":
            instance.profile.user_type = "ADMIN"
            instance.profile.save()
        elif not instance.is_superuser and instance.profile.user_type == "ADMIN":
            instance.profile.user_type = "CUSTOMER"
            instance.profile.save()
