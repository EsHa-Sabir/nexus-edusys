import os

from django.contrib.auth import get_user_model
from django.db.models.signals import post_delete, pre_save
from django.dispatch import receiver

# Retrieve the active User model dynamically based on project settings
User = get_user_model()


# ==============================================================================
# 1. USER PROFILE IMAGE DISK CLEANUP SIGNALS
# ==============================================================================

@receiver(post_delete, sender=User)
def auto_delete_file_on_delete(sender, instance, **kwargs):
    """
    Deletes the physical profile image file from storage disk 
    when the associated User model instance is permanently deleted.
    """
    # Check if the deleted user instance contains a profile image
    if instance.profile_image:
        # Verify if the file actually exists on the filesystem path before attempting removal
        if os.path.isfile(instance.profile_image.path):
            os.remove(instance.profile_image.path)


@receiver(pre_save, sender=User)
def auto_delete_file_on_change(sender, instance, **kwargs):
    """
    Deletes the outdated physical profile image file from storage disk 
    whenever a user updates or replaces their profile image.
    """
    # Skip execution if the instance lacks a primary key (i.e., during initial object creation)
    if not instance.pk:
        return False

    try:
        # Fetch the pre-existing database state of the user record to compare files
        old_file = sender.objects.get(pk=instance.pk).profile_image
    except sender.DoesNotExist:
        return False

    # Reference the newly incoming profile image file
    new_file = instance.profile_image
    
    # Check if an old file existed and if it differs from the newly uploaded file
    if old_file and old_file != new_file:
        # Verify that the old file exists on the filesystem before deleting it
        if os.path.isfile(old_file.path):
            os.remove(old_file.path)