from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from datetime import datetime
import pytz

# Add UserProfile model at the TOP
class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    
    # Birth details for personalization (optional fields)
    birth_date = models.DateField(null=True, blank=True, help_text="User's birth date")
    birth_time = models.TimeField(null=True, blank=True, help_text="User's birth time")
    birth_place = models.CharField(max_length=100, blank=True, help_text="City of birth")
    birth_latitude = models.FloatField(null=True, blank=True, help_text="Birth location latitude")
    birth_longitude = models.FloatField(null=True, blank=True, help_text="Birth location longitude")
    birth_timezone = models.CharField(max_length=50, default='Asia/Kolkata', help_text="Timezone at birth place")
    
    # Current location preferences
    city = models.CharField(max_length=100, default='Mumbai')
    state = models.CharField(max_length=100, default='Maharashtra', blank=True)
    country = models.CharField(max_length=100, default='India', blank=True)
    latitude = models.FloatField(default=19.0760)
    longitude = models.FloatField(default=72.8777)
    timezone = models.CharField(max_length=50, default='Asia/Kolkata')
    
    # Astro preferences
    calculation_method = models.CharField(max_length=50, default='Lahiri')
    language = models.CharField(max_length=10, default='en')

    # Family roots and calendar habits (see core/utils/prefs.py)
    native_state = models.CharField(max_length=60, blank=True, help_text="State or UT the family comes from")
    food_region = models.CharField(max_length=20, blank=True, help_text="Aahaar region to open first")
    month_system = models.CharField(max_length=12, blank=True, default='purnimanta',
                                    choices=[('purnimanta', 'Purnimanta'), ('amanta', 'Amanta')])
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username}'s Profile"

    @property
    def has_birth_details(self):
        """Check if user has complete birth details for personalization"""
        return all([
            self.birth_date is not None, 
            self.birth_time is not None, 
            self.birth_latitude is not None, 
            self.birth_longitude is not None
        ])

    def to_settings_dict(self):
        """The settings as /settings/ returns them (GET and after a PUT)."""
        return {
            "location": {"city": self.city, "state": self.state, "country": self.country,
                         "lat": self.latitude, "lon": self.longitude, "timezone": self.timezone},
            "preferences": {"language": self.language, "calculation_method": self.calculation_method,
                            "month_system": self.month_system, "native_state": self.native_state,
                            "food_region": self.food_region},
            "birth": {"date": self.birth_date.isoformat() if self.birth_date else None,
                      "time": self.birth_time.isoformat() if self.birth_time else None,
                      "place": self.birth_place, "lat": self.birth_latitude, "lon": self.birth_longitude,
                      "timezone": self.birth_timezone},
        }

    def save(self, *args, **kwargs):
        # Ensure we have default values
        if not self.city:
            self.city = 'Mumbai'
        if not self.latitude:
            self.latitude = 19.0760
        if not self.longitude:
            self.longitude = 72.8777
        if not self.timezone:
            self.timezone = 'Asia/Kolkata'
        if not self.birth_timezone:
            self.birth_timezone = 'Asia/Kolkata'
            
        super().save(*args, **kwargs)


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.create(user=instance)


@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    if hasattr(instance, 'profile'):
        instance.profile.save()

class Eclipse(models.Model):
    ECLIPSE_TYPES = [
        ('solar', 'Solar'),
        ('lunar', 'Lunar'),
    ]
    
    eclipse_type = models.CharField(max_length=10, choices=ECLIPSE_TYPES, default='solar')
    jd_max = models.FloatField(default=0.0)  # Julian Day of maximum eclipse
    date_max = models.DateTimeField(null=True, blank=True)
    date_start = models.DateTimeField(null=True, blank=True)
    date_end = models.DateTimeField(null=True, blank=True)
    magnitude = models.FloatField(default=0.0)
    subtype = models.CharField(max_length=20, default='', blank=True)  # Now can store 'partial', 'total', etc.
    umbral_magnitude = models.FloatField(null=True, blank=True)
    penumbral_magnitude = models.FloatField(null=True, blank=True)
    gamma = models.FloatField(null=True, blank=True)
    central_lat = models.FloatField(null=True, blank=True)
    central_lon = models.FloatField(null=True, blank=True)
    path_geojson = models.JSONField(null=True, blank=True)
    sutak_start = models.DateTimeField(null=True, blank=True)
    sutak_end = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['date_max']
    
    def __str__(self):
        date_str = self.date_max.strftime('%Y-%m-%d') if self.date_max else 'Unknown Date'
        return f"{self.get_eclipse_type_display()} Eclipse - {date_str}"
    
    def save(self, *args, **kwargs):
        # Ensure all datetime fields are timezone-aware
        for field in ['date_max', 'date_start', 'date_end', 'sutak_start', 'sutak_end']:
            value = getattr(self, field)
            if value and timezone.is_naive(value):
                setattr(self, field, timezone.make_aware(value))
        
        super().save(*args, **kwargs)
    
    def has_path(self):
        """Determine if eclipse has a visible path"""
        if self.eclipse_type == 'lunar':
            return False  # Lunar eclipses typically don't have geographic paths
        return bool(self.path_geojson) and self.central_lat is not None and self.central_lon is not None
    
    def get_central_coords(self):
        """Get formatted central coordinates"""
        if self.central_lat is not None and self.central_lon is not None:
            return f"{self.central_lat:.6f}, {self.central_lon:.6f}"
        return "N/A"
    
    def is_solar_eclipse(self):
        """Check if this is a solar eclipse"""
        return self.eclipse_type == 'solar'
    
    def is_lunar_eclipse(self):
        """Check if this is a lunar eclipse"""
        return self.eclipse_type == 'lunar'
    
    def get_eclipse_details(self):
        """Get comprehensive eclipse details as dictionary"""
        return {
            'id': self.id,
            'type': self.eclipse_type,
            'date_max': self.date_max.isoformat() if self.date_max else None,
            'date_start': self.date_start.isoformat() if self.date_start else None,
            'date_end': self.date_end.isoformat() if self.date_end else None,
            'magnitude': self.magnitude,
            'subtype': self.subtype,
            'central_coords': self.get_central_coords(),
            'has_path': self.has_path(),
            'sutak_start': self.sutak_start.isoformat() if self.sutak_start else None,
            'sutak_end': self.sutak_end.isoformat() if self.sutak_end else None,
        }
    

class Kundali(models.Model):
    BRIDE_OR_GROOM = [
        ('bride', 'Bride'),
        ('groom', 'Groom')
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    name = models.CharField(max_length=100)
    birth_date = models.DateTimeField()
    birth_place = models.CharField(max_length=100)
    birth_lat = models.FloatField()
    birth_lon = models.FloatField()
    birth_timezone = models.CharField(max_length=50, default='Asia/Kolkata')
    created_at = models.DateTimeField(auto_now_add=True)
    
    # Indicate if this Kundali is for bride or groom
    kundali_type = models.CharField(max_length=10, choices=BRIDE_OR_GROOM, default='groom')

    # Optional profile (engine upgrade phase 2). It only chooses which question branch and wording the reading
    # uses; it never changes a calculation. Blank or "prefer not to say" = the age-based default.
    MARITAL_CHOICES = [('single', _('Single, never married')),
                       ('arranging', _('Looking for a match / marriage being arranged')),
                       ('engaged', _('Engaged')), ('married', _('Married')), ('remarried', _('Remarried')),
                       ('separated', _('Separated')), ('divorced', _('Divorced')), ('widowed', _('Widowed')),
                       ('prefer_not', _('Prefer not to say'))]
    # Not yet married: the form hides the children question and "no" is stored (owner, 1 Dec 2026).
    UNMARRIED = ('single', 'arranging', 'engaged')
    CHILDREN_CHOICES = [('yes', _('Yes')), ('no', _('No')), ('prefer_not', _('Prefer not to say'))]
    OCCUPATION_CHOICES = [('student', _('Student')), ('exam_prep', _('Preparing for government exams')),
                          ('government_job', _('Government job')), ('private_job', _('Private job')),
                          ('business', _('Business or self-employed')), ('farming', _('Farming or agriculture')),
                          ('homemaker', _('Homemaker')), ('looking', _('Looking for work')),
                          ('retired', _('Retired')), ('other', _('Other')), ('prefer_not', _('Prefer not to say'))]
    RESIDENCE_CHOICES = [('metro', _('Metro city')), ('town', _('Town or smaller city')), ('village', _('Village')),
                         ('abroad', _('Outside India')), ('prefer_not', _('Prefer not to say'))]
    # What the customer most wants answered; up to MAX_CONCERNS lead the Top 10 and the report's first chapter.
    CONCERN_CHOICES = [('marriage', _('Marriage: when, delay')), ('married_life', _('Married life and relationship')),
                       ('children', _('Children')), ('career', _('Career growth and promotion')),
                       ('job_change', _('Job change or a new job')), ('govt_job', _('Government job and exams')),
                       ('business', _('Business')), ('money', _('Money and savings')),
                       ('property', _('House, land or property')), ('health', _('Health')),
                       ('abroad', _('Going or settling abroad')), ('education', _('Studies')),
                       ('disputes', _('Court cases, disputes and rivals')), ('family', _('Family and parents'))]
    # Asked only when "Court cases, disputes and rivals" is ticked (owner review 1 Dec 2026)
    DISPUTE_CHOICES = [('property', _('Property, land or inheritance')), ('family', _('Family, marriage or divorce')),
                       ('money', _('Money, business or a partner')), ('job', _('Job or a government matter')),
                       ('other', _('Something else'))]
    MAX_CONCERNS = 3
    QUESTION_MAX = 200
    marital_status = models.CharField(max_length=12, choices=MARITAL_CHOICES, blank=True, default='')
    has_children = models.CharField(max_length=12, choices=CHILDREN_CHOICES, blank=True, default='')
    occupation = models.CharField(max_length=16, choices=OCCUPATION_CHOICES, blank=True, default='')
    residence = models.CharField(max_length=10, choices=RESIDENCE_CHOICES, blank=True, default='')
    dispute_type = models.CharField(max_length=10, choices=DISPUTE_CHOICES, blank=True, default='')
    concerns = models.CharField(max_length=80, blank=True, default='')        # comma-separated CONCERN_CHOICES keys
    question = models.CharField(max_length=200, blank=True, default='')       # the customer's own question

    PROFILE_FIELDS = ('marital_status', 'has_children', 'occupation', 'residence', 'dispute_type')
    SAVE_FIELDS = PROFILE_FIELDS + ('concerns', 'question')

    def profile(self):
        """{field: value} with blanks and 'prefer not to say' removed: what the reading may rely on."""
        out = {f: getattr(self, f) for f in self.PROFILE_FIELDS if getattr(self, f) not in ('', 'prefer_not')}
        if out.get('dispute_type') and self.question:
            from .interpret.concerns import asks_close
            if asks_close(self.question):
                out['dispute_close'] = True       # "kab khatam hoga?": the timing answer speaks of an end
        return out

    def concern_list(self):
        return [c for c in (self.concerns or '').split(',') if c in dict(self.CONCERN_CHOICES)][:self.MAX_CONCERNS]

    @classmethod
    def profile_form_context(cls, values=None):
        """Context for templates/kundali/_profile_fields.html. ``values`` is a dict or a QueryDict."""
        values = values or {}
        getlist = getattr(values, "getlist", None)
        concerns = getlist("concerns") if getlist else values.get("concerns", "")
        if isinstance(concerns, str):
            concerns = [c for c in concerns.split(",") if c]
        return {"profile_choices": {"marital_status": cls.MARITAL_CHOICES, "has_children": cls.CHILDREN_CHOICES,
                                    "occupation": cls.OCCUPATION_CHOICES, "residence": cls.RESIDENCE_CHOICES,
                                    "dispute_type": cls.DISPUTE_CHOICES, "concerns": cls.CONCERN_CHOICES},
                "profile_values": {**{f: values.get(f, "") or "" for f in cls.PROFILE_FIELDS},
                                   "concerns": list(concerns), "question": values.get("question", "") or ""},
                "profile_unmarried": cls.UNMARRIED, "profile_max_concerns": cls.MAX_CONCERNS,
                "profile_question_max": cls.QUESTION_MAX}

    def set_profile(self, data):
        """Take the optional answers from a form; unknown values are ignored (left blank). Not yet married means
        no children (the form does not ask). Up to MAX_CONCERNS known concerns; the question is trimmed."""
        import re
        allowed = {'marital_status': self.MARITAL_CHOICES, 'has_children': self.CHILDREN_CHOICES,
                   'occupation': self.OCCUPATION_CHOICES, 'residence': self.RESIDENCE_CHOICES,
                   'dispute_type': self.DISPUTE_CHOICES}
        for field, choices in allowed.items():
            value = (data.get(field) or '').strip()
            setattr(self, field, value if value in dict(choices) else '')
        if self.marital_status in self.UNMARRIED:
            self.has_children = 'no'
        getlist = getattr(data, "getlist", None)
        raw = getlist("concerns") if getlist else data.get("concerns") or []
        if isinstance(raw, str):
            raw = raw.split(",")
        known = dict(self.CONCERN_CHOICES)
        picked = list(dict.fromkeys(c.strip() for c in raw if c.strip() in known))[:self.MAX_CONCERNS]
        self.concerns = ",".join(picked)
        q = re.sub(r"[\x00-\x1f\x7f]", " ", (data.get("question") or ""))
        self.question = re.sub(r"\s+", " ", q).strip()[:self.QUESTION_MAX]
        if not self.dispute_type and self.question:   # a question about a case: answer it as one
            from .interpret.concerns import dispute_kind, match
            if match(self.question, picked) == "disputes":
                self.dispute_type = dispute_kind(self.question)
        if "disputes" in picked and not self.dispute_type:
            self.dispute_type = "other"           # the case questions are asked; the kind was not given

    # -------------------- Calculated fields --------------------
    planetary_positions = models.JSONField(default=dict)   # D1 planetary positions
    divisional_charts = models.JSONField(default=dict)     # D2, D3, D4, D5, D7, D9, D12
    houses = models.JSONField(default=dict)                # Sidereal/ Tropical houses
    ascendant = models.JSONField(default=dict)             # Ascendant details
    dashas = models.JSONField(default=dict)                # Vimshottari Dashas

    # -------------------- Gun Milan / Matchmaking --------------------
    gunmilan = models.JSONField(default=dict)
    # Example structure:
    # gunmilan = {
    #     "ashtkoot": {
    #         "varna": "Brahmin",
    #         "gan": "Deva",
    #         "nadi": "Madhya",
    #         "yoni": "Horse",
    #         ...
    #     },
    #     "birth_tithi": {
    #         "tithi": "Chaturthi",
    #         "paksha": "Shukla",
    #         "rashi": "Cancer",
    #         "nakshatra": "Rohini",
    #         "nakshatra_lord": "Moon",
    #         ...
    #     },
    #     "doshas": {
    #         "mangal_dosha": True,
    #         "grahan_dosha": False,
    #         "shani_dosha": True,
    #         "rahu_ketu_dosha": False,
    #         "other_doshas": {}
    #     }
    # }

    notes = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.name} ({self.birth_date.date()}) - {self.kundali_type}"

class DashaPeriod(models.Model):
    kundali = models.ForeignKey(Kundali, on_delete=models.CASCADE)
    dasha_type = models.CharField(max_length=20)
    planet = models.CharField(max_length=20)
    start_date = models.DateTimeField()
    end_date = models.DateTimeField()
    duration_years = models.FloatField(null=True, blank=True)  # 👈 add this
    description = models.TextField(blank=True)

    # NEW FIELD to link antardasha → mahadasha
    mahadasha = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.CASCADE,
        related_name="antardashas"
    )
    
    class Meta:
        ordering = ['start_date']


class AuspiciousYoga(models.Model):
    YOGA_TYPES = [
        ('SARVARTH_SIDDHI', 'Sarvarth Siddhi Yoga'),
        ('AMRIT_SIDDHI', 'Amrit Siddhi Yoga'),
        ('DWIPUSHKAR', 'Dwipushkar Yoga'),
        ('TRIPUSHKAR', 'Tripushkar Yoga'),
        ('RAVI', 'Ravi Yoga'),
    ]
    
    # Basic yoga information
    yoga_type = models.CharField(max_length=20, choices=YOGA_TYPES)
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    duration_hours = models.FloatField()
    
    # Combination elements - store ALL relevant data
    weekday = models.CharField(max_length=20, blank=True, null=True)
    nakshatra = models.CharField(max_length=50, blank=True, null=True)
    tithi = models.CharField(max_length=50, blank=True, null=True)  # Now used for Sarvarth Siddhi too
    sun_nakshatra = models.CharField(max_length=50, blank=True, null=True)
    moon_nakshatra = models.CharField(max_length=50, blank=True, null=True)
    nakshatra_difference = models.IntegerField(blank=True, null=True)
    yoga_subtype = models.CharField(max_length=50, blank=True, null=True)
    
    # Store the exact combination that created this yoga
    combination_description = models.TextField(blank=True, null=True)
    combination_rules = models.JSONField(default=dict, blank=True)  # Store the specific rules
    
    class Meta:
        db_table = 'auspicious_yogas'
        indexes = [
            models.Index(fields=['yoga_type', 'start_time']),
            models.Index(fields=['start_time', 'end_time']),
            models.Index(fields=['weekday', 'nakshatra']),  # For combination queries
            models.Index(fields=['yoga_type', 'weekday']),  # For yoga type + weekday queries
            models.Index(fields=['nakshatra', 'tithi']),    # For nakshatra + tithi queries
        ]
        ordering = ['start_time']
    
    def __str__(self):
        return f"{self.get_yoga_type_display()} - {self.start_time.strftime('%Y-%m-%d %H:%M')}"
    
    def get_standardized_combination(self):
        """Return standardized combination format for each yoga type"""
        if self.yoga_type == 'SARVARTH_SIDDHI':
            return f"{self.weekday} · {self.nakshatra} · {self.tithi}"
        
        elif self.yoga_type == 'AMRIT_SIDDHI':
            return f"{self.weekday} · {self.nakshatra}"
        
        elif self.yoga_type == 'RAVI':
            return f"Sun-Moon Nakshatra Diff: {self.nakshatra_difference}"
        
        elif self.yoga_type == 'DWIPUSHKAR':
            return f"{self.weekday} · {self.nakshatra} · {self.tithi}"
        
        elif self.yoga_type == 'TRIPUSHKAR':
            return f"{self.weekday} · {self.nakshatra} · {self.tithi}"
        
        else:
            return self.combination_description or "Combination details"

    def get_combination_icon(self):
        """Return icon for each yoga type"""
        icons = {
            'SARVARTH_SIDDHI': '✓',
            'AMRIT_SIDDHI': '★',
            'RAVI': '☀',
            'DWIPUSHKAR': '②',
            'TRIPUSHKAR': '③',
        }
        return icons.get(self.yoga_type, '●')
    
    def get_clean_combination(self):
        """Ultra-clean standardized format"""
        formats = {
            'SARVARTH_SIDDHI': f"Weekday: {self.weekday} | Nakshatra: {self.nakshatra} | Tithi: {self.tithi}",
            'AMRIT_SIDDHI': f"Weekday: {self.weekday} | Nakshatra: {self.nakshatra}",
            'RAVI': f"Sun : {self.sun_nakshatra} | Moon : {self.moon_nakshatra}",
            'DWIPUSHKAR': f"Weekday: {self.weekday} | Nakshatra: {self.nakshatra} | Tithi: {self.tithi}",
            'TRIPUSHKAR': f"Weekday: {self.weekday} | Nakshatra: {self.nakshatra} | Tithi: {self.tithi}",
        }
        return formats.get(self.yoga_type, "Combination details")
    
    def save(self, *args, **kwargs):
        # Auto-generate combination description if not provided
        if not self.combination_description:
            self.combination_description = self.get_combination_display()
        super().save(*args, **kwargs)


# Run migrations after creating this
# python manage.py makemigrations
# python manage.py migrate

class PanchangYear(models.Model):
    """Marks a Gregorian year whose PanchangEvent rows are fully computed."""
    year = models.IntegerField(unique=True)
    engine_version = models.IntegerField(default=1)
    computed_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Panchang {self.year} (v{self.engine_version})"


class PanchangEvent(models.Model):
    """
    One location-independent panchang interval (a tithi, nakshatra, yoga,
    karana, paksha, lunar month, Moon sign or Sun sign).  Times are UTC.
    Computed once per year and shared by every user - see utils/panchang_store.py
    """
    KINDS = [
        ('tithi', 'Tithi'),
        ('nakshatra', 'Nakshatra'),
        ('yoga', 'Yoga'),
        ('karana', 'Karana'),
        ('paksha', 'Paksha'),
        ('amanta_masa', 'Lunar month (Amanta)'),
        ('moon_sign', 'Moon sign'),
        ('sun_sign', 'Sun sign / Sankranti'),
        ('sun_nakshatra', 'Sun nakshatra'),
    ]

    kind = models.CharField(max_length=16, choices=KINDS)
    number = models.SmallIntegerField()
    name = models.CharField(max_length=40)
    start_utc = models.DateTimeField()
    end_utc = models.DateTimeField()
    start_jd = models.FloatField()
    end_jd = models.FloatField()
    year = models.IntegerField()
    extra = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = 'panchang_events'
        ordering = ['start_jd']
        constraints = [
            models.UniqueConstraint(fields=['kind', 'start_jd'], name='uniq_panchang_event'),
        ]
        indexes = [
            models.Index(fields=['kind', 'name', 'start_utc']),
            models.Index(fields=['kind', 'number', 'start_utc']),
            models.Index(fields=['kind', 'start_utc', 'end_utc']),
            models.Index(fields=['year', 'kind']),
        ]

    def __str__(self):
        return f"{self.kind}:{self.name} {self.start_utc:%Y-%m-%d %H:%M}"


class FestivalDate(models.Model):
    """Festival observance dates computed per Kashi (Varanasi) rules, cached per year."""
    slug = models.SlugField(max_length=80)
    name = models.CharField(max_length=120)
    year = models.IntegerField()
    date = models.DateField()
    category = models.CharField(max_length=40, blank=True)
    importance = models.CharField(max_length=10, default='normal')
    rule = models.CharField(max_length=200, blank=True)
    note = models.TextField(blank=True)
    details = models.JSONField(default=dict, blank=True)
    engine_version = models.IntegerField(default=1)

    class Meta:
        db_table = 'festival_dates'
        ordering = ['date', 'name']
        indexes = [
            models.Index(fields=['year', 'date']),
            models.Index(fields=['slug', 'year']),
            models.Index(fields=['date']),
        ]

    def __str__(self):
        return f"{self.name} {self.date}"


class City(models.Model):
    """Offline gazetteer (GeoNames cities1000) used for birth-place / location search."""
    geoname_id = models.IntegerField(unique=True)
    name = models.CharField(max_length=120)
    ascii_name = models.CharField(max_length=120, db_index=True)
    search_name = models.CharField(max_length=120, db_index=True)  # lower-case ascii, for prefix search
    state = models.CharField(max_length=120, blank=True)
    country = models.CharField(max_length=80, blank=True)
    country_code = models.CharField(max_length=2, db_index=True)
    latitude = models.FloatField()
    longitude = models.FloatField()
    timezone = models.CharField(max_length=40)
    population = models.IntegerField(default=0)
    slug = models.SlugField(max_length=150, db_index=True)
    aliases = models.TextField(blank=True, default='')  # "|banaras|benares|kashi|" for larger places

    class Meta:
        db_table = 'cities'
        ordering = ['-population']
        indexes = [
            models.Index(fields=['search_name', '-population']),
        ]

    @property
    def display_name(self):
        parts = [self.name]
        if self.state and self.state != self.name:
            parts.append(self.state)
        if self.country:
            parts.append(self.country)
        return ", ".join(parts)

    def __str__(self):
        return self.display_name


def _secret_token():
    import secrets
    return secrets.token_urlsafe(24)


def _order_ref():
    import secrets
    return "VA" + secrets.token_hex(6).upper()


class Purchase(models.Model):
    """A paid PDF. The secret ``token`` is in the download link; ``ref`` is the order number shown to the buyer."""
    PRODUCTS = [("kundali_pdf", "Kundali Report PDF"), ("aahaar_pdf", "Aahaar Guide PDF")]
    GATEWAYS = [("razorpay", "Razorpay"), ("phonepe", "PhonePe"), ("dev", "Test payment (DEBUG only)"),
                ("comp", "Complimentary copy (staff)")]
    STATUS = [("created", "Created"), ("paid", "Paid"), ("failed", "Failed"), ("refunded", "Refunded")]

    ref = models.CharField(max_length=20, unique=True, default=_order_ref)
    token = models.CharField(max_length=40, unique=True, default=_secret_token)
    product = models.CharField(max_length=20, choices=PRODUCTS)
    user = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="purchases")
    session_key = models.CharField(max_length=40, blank=True, db_index=True)
    kundali = models.ForeignKey(Kundali, null=True, blank=True, on_delete=models.SET_NULL, related_name="purchases")
    params = models.JSONField(default=dict, blank=True)          # e.g. aahaar city and date
    language = models.CharField(max_length=5, default="en")

    currency = models.CharField(max_length=3, default="INR")     # INR or USD
    amount = models.PositiveIntegerField()                      # minor units: paise or cents
    gateway = models.CharField(max_length=10, choices=GATEWAYS)
    gateway_order_id = models.CharField(max_length=80, blank=True, db_index=True)
    gateway_payment_id = models.CharField(max_length=80, blank=True)
    status = models.CharField(max_length=10, choices=STATUS, default="created", db_index=True)

    buyer_name = models.CharField(max_length=100)
    buyer_email = models.EmailField()
    buyer_phone = models.CharField(max_length=20, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    download_count = models.PositiveIntegerField(default=0)
    last_download_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.ref} {self.product} {self.status}"

    @property
    def is_paid(self):
        return self.status == "paid"

    @property
    def display_amount(self):
        symbol = "₹" if self.currency == "INR" else "$"
        value = self.amount / 100
        return f"{symbol}{value:,.0f}" if value == int(value) else f"{symbol}{value:,.2f}"


class ContactMessage(models.Model):
    """A message from the contact and feedback form. Read and answered from the admin."""
    KINDS = [("feedback", _("Feedback or suggestion")), ("date", _("A date differs from my panchang")),
             ("order", _("Payment or PDF order")), ("bug", _("Something is broken")), ("other", _("Other"))]

    kind = models.CharField(_("About"), max_length=10, choices=KINDS, default="feedback")
    name = models.CharField(_("Name"), max_length=100)
    email = models.EmailField(_("Email"))
    order_ref = models.CharField(max_length=20, blank=True)
    page = models.CharField(max_length=200, blank=True)          # the page they came from
    message = models.TextField(max_length=4000)
    user = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)
    handled = models.BooleanField(default=False, db_index=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.get_kind_display()} from {self.name} ({self.created_at:%d %b %Y})"


class Article(models.Model):
    """A blog article. Drafts made by ``manage.py draft_articles`` stay hidden until the owner reviews and publishes."""
    TOPICS = [("festival", _("Festivals and vrats")), ("panchang", _("Panchang basics")), ("muhurat", _("Muhurat")),
              ("grahan", _("Grahan")), ("aahaar", _("Aahaar and Ayurveda")), ("guide", _("How-to guides"))]
    STATUS = [("draft", "Draft"), ("published", "Published")]

    title = models.CharField(max_length=160)
    slug = models.SlugField(max_length=160, unique=True)
    topic = models.CharField(max_length=10, choices=TOPICS, default="festival")
    summary = models.CharField(max_length=300, help_text="One or two sentences; also the search snippet.")
    body = models.TextField(help_text="Plain text. Blank line = new paragraph; '## ' starts a heading; '- ' a bullet.")
    status = models.CharField(max_length=10, choices=STATUS, default="draft", db_index=True)
    auto_source = models.CharField(max_length=120, blank=True, help_text="What drafted it, e.g. festival:diwali:2026")
    related_url = models.CharField(max_length=200, blank=True)
    author = models.CharField(max_length=120, blank=True, help_text="Shown as 'By ...' on the article; blank = no byline.")
    # Articles written as Markdown files in articles/ (loaded by `manage.py import_articles` on every deploy)
    body_format = models.CharField(max_length=10, choices=[("plain", "Plain text"), ("markdown", "Markdown")], default="plain")
    source_file = models.CharField(max_length=200, blank=True, help_text="articles/<file>.md this was loaded from; "
                                   "edit the file, not this record - the next deploy overwrites it.")
    seo_title = models.CharField(max_length=160, blank=True, help_text="<title> in search results; blank = title.")
    keywords = models.CharField(max_length=400, blank=True, help_text="Target searches, for our own reference only.")
    faq = models.JSONField(default=list, blank=True, help_text="[[question, answer], ...] marked up as FAQPage.")
    muhurat_purposes = models.JSONField(default=list, blank=True,
                                        help_text="Muhurat pages the body links to; those pages link back here.")
    published_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-published_at", "-updated_at"]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if self.status == "published" and not self.published_at:
            self.published_at = timezone.now()
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        from django.urls import reverse
        return reverse("article", args=[self.slug])


class PushSubscription(models.Model):
    """A browser that asked for the morning panchang notification (Web Push). No name or email: only the browser's
    push address and keys, the language and the city. Deleted when the push service says the browser has gone."""
    endpoint = models.URLField(max_length=1000, unique=True)
    p256dh = models.CharField(max_length=200)
    auth = models.CharField(max_length=100)
    lang = models.CharField(max_length=2, default="en")           # "en" or "hi"
    city = models.CharField(max_length=30, default="varanasi")    # a key of core/utils/cities.py
    created_at = models.DateTimeField(auto_now_add=True)
    last_sent_at = models.DateTimeField(null=True, blank=True)
    failures = models.PositiveSmallIntegerField(default=0)

    def __str__(self):
        return f"{self.lang}/{self.city} since {self.created_at:%d %b %Y}"
