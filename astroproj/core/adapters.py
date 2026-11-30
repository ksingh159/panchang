from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from django.contrib.auth.models import User
from .models import UserProfile

class CustomSocialAccountAdapter(DefaultSocialAccountAdapter):
    def pre_social_login(self, request, sociallogin):
        # Handle profile creation for social logins
        user = sociallogin.user
        if user.id:
            # User already exists, ensure profile exists (Varanasi, the site's default city)
            from .utils import user_city
            lat, lon, tz, name = user_city.default_place()
            UserProfile.objects.get_or_create(
                user=user, defaults={'city': name, 'latitude': lat, 'longitude': lon, 'timezone': tz})

    def save_user(self, request, sociallogin, form=None):
        user = super().save_user(request, sociallogin, form)
        # A new social sign-up never picks a city on a form, so the profile (created by the post_save signal with
        # the model's Mumbai default) gets the city this visitor last chose on the site, else Varanasi
        # (the one city rule, utils/user_city.py).
        from .utils import user_city
        lat, lon, tz, name = user_city.saved(request) or user_city.default_place()
        profile, _ = UserProfile.objects.get_or_create(user=user)
        profile.city, profile.latitude, profile.longitude, profile.timezone = name[:100], lat, lon, tz
        profile.save()
        return user

import logging

from allauth.account.adapter import DefaultAccountAdapter


class SafeMailAccountAdapter(DefaultAccountAdapter):
    """Sign-up verification and password-reset mails: if the mail service fails, log it instead of showing the
    visitor a server error (the account is created either way; verification is optional)."""

    def send_mail(self, template_prefix, email, context):
        try:
            super().send_mail(template_prefix, email, context)
        except Exception:
            logging.getLogger(__name__).exception("Could not send %s mail", template_prefix)
