from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User

from .models import Customer


@receiver(post_save, sender=User)
def create_customer_profile(sender, instance, created, **kwargs):
    
    if not created:
        return

    
    if Customer.objects.filter(user=instance).exists():
        return


    safe_email = (instance.email or "").strip()
    if not safe_email:
        safe_email = f"{instance.username}_{instance.id}@example.com"

    Customer.objects.create(
        user=instance,
        name=instance.username,
        email=safe_email,
        phone="",
      
    )
