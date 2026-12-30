# core/user_settings.py
import pytz
import logging

logger = logging.getLogger(__name__)

class UserSettingsManager:
    """Manager for user astrological settings"""
    
    @staticmethod
    def get_user_settings(user):
        """Get or create user settings"""
        from .models import UserProfile
        
        profile, created = UserProfile.objects.get_or_create(user=user)
        return profile
    
    @staticmethod
    def update_location(user, city_name=None, lat=None, lon=None, address=None):
        """Update user's current location"""
        profile = UserSettingsManager.get_user_settings(user)
        
        if city_name:
            # Geocode city to get coordinates
            coords = UserSettingsManager.geocode_location(city_name)
            if coords:
                lat, lon, timezone = coords
                profile.city = city_name
                profile.latitude = lat
                profile.longitude = lon
                profile.timezone = timezone
        elif lat is not None and lon is not None:
            # Use provided coordinates (the current_* fields became city/latitude/longitude/timezone, migration 0010)
            timezone = UserSettingsManager.get_timezone(lat, lon)
            profile.latitude = lat
            profile.longitude = lon
            profile.timezone = timezone
            profile.city = address or f"{lat:.4f}, {lon:.4f}"
        
        profile.save()
        return profile
    
    @staticmethod
    def geocode_location(location_name):
        """Geocode location name to coordinates and timezone"""
        try:
            from geopy.geocoders import Nominatim
            from timezonefinderL import TimezoneFinder
            geolocator = Nominatim(user_agent="vedic_astro_app")
            location = geolocator.geocode(location_name)
            if location:
                tf = TimezoneFinder()
                timezone_name = tf.timezone_at(lat=location.latitude, lng=location.longitude)
                return (location.latitude, location.longitude, timezone_name or 'UTC')
        except Exception as e:
            logger.error(f"Geocoding error: {e}")
        return None
    
    @staticmethod
    def get_timezone(lat, lon):
        """Get timezone from coordinates"""
        from timezonefinderL import TimezoneFinder
        try:
            tf = TimezoneFinder()
            return tf.timezone_at(lat=lat, lng=lon) or 'UTC'
        except:
            return 'UTC'
    
    @staticmethod
    def update_preferences(user, preferences_dict):
        """Update user preferences. Only fields UserProfile has: the notification, date-format and kundali-style
        fields this used to write no longer exist on the model (reading them raised AttributeError)."""
        profile = UserSettingsManager.get_user_settings(user)
        display = preferences_dict.get('display', {})
        for field in ('language', 'calculation_method', 'month_system'):
            value = preferences_dict.get(field, display.get(field))
            if value:
                setattr(profile, field, value)
        profile.save()
        return profile
    