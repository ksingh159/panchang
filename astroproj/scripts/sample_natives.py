"""
The sample natives used to judge the kundali engine upgrade (docs/engine-upgrade-plan.md).

FAMOUS: public birth data of four well-known people (Rodden-rated times), all over 60 on the report date.
YOUNG:  made-up birth data, NOT real people, chosen so that on the report date (28 Nov 2026) they are 17, 25, 33
        and 45, with the profile a customer would give at checkout. They test that the life-stage gate keeps the
        windows that matter at those ages, not only that it removes the ones that do not.

Each native: key, name, local birth time, latitude, longitude, kundali_type, profile (marital_status,
has_children, occupation; "" = not given).
"""
REPORT_DATE = "2026-11-28"

FAMOUS = [
    ("diana", "Princess Diana", "1961-07-01 19:45", 52.8290, 0.5150, "bride", {}),
    ("obama", "Barack Obama", "1961-08-04 19:24", 21.3069, -157.8583, "groom", {}),
    ("jobs", "Steve Jobs", "1955-02-24 19:15", 37.7749, -122.4194, "groom", {}),
    ("amitabh", "Amitabh Bachchan", "1942-10-11 16:00", 25.4358, 81.8463, "groom", {}),
]

YOUNG = [   # made-up people
    ("young17", "Test Native 17", "2009-04-14 07:20", 25.3176, 82.9739, "groom",
     {"marital_status": "single", "has_children": "no", "occupation": "student"}),
    ("young25", "Test Native 25", "2001-08-22 13:05", 26.8467, 80.9462, "bride",
     {"marital_status": "single", "has_children": "no", "occupation": "private_job"}),
    ("young33", "Test Native 33", "1993-02-03 05:50", 26.9124, 75.7873, "groom",
     {"marital_status": "married", "has_children": "no", "occupation": "private_job"}),
    ("young45", "Test Native 45", "1981-06-30 21:40", 18.5204, 73.8567, "bride",
     {"marital_status": "divorced", "has_children": "", "occupation": "business"}),
]

ALL = FAMOUS + YOUNG

# Place of birth as printed in the report (the tuples above carry only coordinates).
PLACES = {"diana": "Sandringham, United Kingdom", "obama": "Honolulu, United States",
          "jobs": "San Francisco, United States", "amitabh": "Prayagraj (Allahabad), India",
          "young17": "Varanasi, India", "young25": "Lucknow, India", "young33": "Jaipur, India", "young45": "Pune, India"}
